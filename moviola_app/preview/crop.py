"""Visor: mode de retall interactiu (s'arrosseguen les vores i les cantonades directament sobre el vídeo)."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QMenu

from ..core.clip_model import CROP_MIN
from ..ui.theme import C, ui_family


CROP_KEYS = ("cl", "cr", "ctp", "cbt")                                   # marges (%) esquerra, dreta, dalt i baix: els del clip i de l'Inspector › Retall

CROP_BTNS = (("reset", "Treu el retall"), ("cancel", "Cancel·la"), ("ok", "Aplica"))

CROP_RATIOS = (("16:9 (horitzontal)", 16 / 9), ("9:16 (vertical)", 9 / 16), ("1:1 (quadrat)", 1.0), ("4:5 (retrat)", 4 / 5),
               ("4:3", 4 / 3), ("3:4", 3 / 4), ("21:9 (panoràmic)", 21 / 9))

RATIO_NAMES = (("16:9", 16 / 9), ("9:16", 9 / 16), ("1:1", 1.0), ("4:3", 4 / 3), ("3:4", 3 / 4), ("4:5", 4 / 5), ("5:4", 5 / 4), ("21:9", 21 / 9))

CURSORS = dict(tl="SizeFDiagCursor", br="SizeFDiagCursor", tr="SizeBDiagCursor", bl="SizeBDiagCursor",
               l="SizeHorCursor", r="SizeHorCursor", t="SizeVerCursor", b="SizeVerCursor", move="SizeAllCursor")


def crop_for_ratio(ratio: float, w: float, h: float) -> dict:
    """Marges (%) del rectangle més gran amb aquesta proporció (amplada / alçada), centrat a una imatge de w × h."""
    if ratio < w / h:                                                     # més vertical que la font: es retallen els costats
        mx, my = (1 - ratio * h / w) * 50, 0.0
    else:                                                                 # més apaïsat: es retallen dalt i baix
        mx, my = 0.0, (1 - w / (ratio * h)) * 50
    cap = (100 - CROP_MIN) / 2
    mx, my = min(cap, mx), min(cap, my)
    return dict(cl=round(mx, 2), cr=round(mx, 2), ctp=round(my, 2), cbt=round(my, 2))


class PreviewCropMixin:
    """Visor: mentre el mode de retall és actiu es veu el fotograma sencer del clip i un rectangle que es pot canviar de mida i moure.
    Retorn / «Aplica» el deixa, Esc / «Cancel·la» el descarta. Els valors es guarden al clip a través del senyal `crop_edit`."""

    HANDLE_R, EDGE_TOL = 13, 9                                            # radi d'agafada de les cantonades · franja sensible de les vores (px)

    # ---- entrada i sortida del mode ----
    def crop_enter(self, cid) -> None:
        self.crop_mode, self.crop_id, self._crop, self.crop_hot = True, cid, None, None
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus); self.setFocus()  # per rebre Retorn / Esc
        self.setCursor(Qt.CursorShape.ArrowCursor); self.update()

    def crop_leave(self) -> None:
        if self._crop is not None:
            self.releaseKeyboard()
        self.crop_mode, self.crop_id, self._crop, self.crop_hot = False, None, None, None
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.ArrowCursor); self.update()

    def crop_target(self):
        """(clip, fotograma) del clip que s'està retallant, o None si ja no es veu al visor."""
        for tr, c in self.vids.items():
            if c["id"] == self.crop_id and tr in self.frames:
                return c, self.frames[tr]
        return None

    def set_state(self, t, vids, size, wm) -> None:
        super().set_state(t, vids, size, wm)
        if self.crop_mode and self.crop_target() is None:                 # el cap de lectura ha sortit del clip (o s'ha esborrat): es dóna per acabat
            self.crop_exit.emit(True)

    # ---- geometria ----
    def crop_area(self) -> QRectF:
        """Zona del giny on es mostra el fotograma sencer (deixa lloc als botons de dalt i a la informació de baix)."""
        return QRectF(self.rect()).adjusted(16, 52, -16, -40)

    def crop_img_rect(self, img) -> QRectF:
        a = self.crop_area()
        s = max(0.001, min(a.width() / img.width(), a.height() / img.height()))
        w, h = img.width() * s, img.height() * s
        return QRectF(a.center().x() - w / 2, a.center().y() - h / 2, w, h)

    @staticmethod
    def crop_window(c: dict, ir: QRectF) -> QRectF:
        """Rectangle que es queda (coordenades del giny) segons els marges del clip."""
        return QRectF(ir.left() + ir.width() * c["cl"] / 100, ir.top() + ir.height() * c["ctp"] / 100,
                      ir.width() * (1 - (c["cl"] + c["cr"]) / 100), ir.height() * (1 - (c["ctp"] + c["cbt"]) / 100))

    def crop_buttons(self) -> dict:
        fm = QFontMetrics(QFont(ui_family(), 9, QFont.Weight.DemiBold))
        widths = [fm.horizontalAdvance(t) + 28 for _k, t in CROP_BTNS]
        x = (self.width() - sum(widths) - 8 * (len(widths) - 1)) / 2
        out = {}
        for (k, _t), w in zip(CROP_BTNS, widths):
            out[k] = QRectF(x, 12, w, 28); x += w + 8
        return out

    def crop_hit(self, pos, w: QRectF):
        """Què hi ha sota el punter: ('btn', nom) · ('grab', cantonada / vora / 'move') · (None, None)."""
        for name, r in self.crop_buttons().items():
            if r.contains(pos):
                return "btn", name
        L, R, T, B = w.left(), w.right(), w.top(), w.bottom()
        for name, (x, y) in dict(tl=(L, T), tr=(R, T), bl=(L, B), br=(R, B)).items():
            if math.hypot(pos.x() - x, pos.y() - y) <= self.HANDLE_R:
                return "grab", name
        tol = self.EDGE_TOL
        cands = []
        if T - tol <= pos.y() <= B + tol:
            cands += [(abs(pos.x() - L), "l"), (abs(pos.x() - R), "r")]
        if L - tol <= pos.x() <= R + tol:
            cands += [(abs(pos.y() - T), "t"), (abs(pos.y() - B), "b")]
        cands = [x for x in cands if x[0] <= tol]
        if cands:
            return "grab", min(cands)[1]
        if w.contains(pos):
            return "grab", "move"
        return None, None

    # ---- càlcul dels marges durant l'arrossegament ----
    def crop_values(self, st: dict, pos, mods) -> dict:
        """Marges nous (%) per a l'arrossegament `st` amb el punter a `pos`. Maj: manté la proporció (cantonades) · Alt: marges simètrics."""
        which, ir, v0 = st["which"], st["ir"], st["v0"]
        dx, dy = (pos.x() - st["pos0"].x()) * 100 / ir.width(), (pos.y() - st["pos0"].y()) * 100 / ir.height()
        cl, cr, ct, cb = (v0[k] for k in CROP_KEYS)
        V = CROP_MIN                                                      # % mínim que sempre ha de quedar visible
        if which == "move":                                               # es mou tot el rectangle sense canviar-ne la mida
            mx, my = min(cr, max(-cl, dx)), min(cb, max(-ct, dy))
            return {k: round(v, 1) for k, v in zip(CROP_KEYS, (cl + mx, cr - mx, ct + my, cb - my))}
        alt = bool(mods & Qt.KeyboardModifier.AltModifier)
        shift = bool(mods & Qt.KeyboardModifier.ShiftModifier)
        h = "l" if "l" in which else "r" if "r" in which else None
        v = "t" if "t" in which else "b" if "b" in which else None
        opp_h = (cr if h == "l" else cl) if h else 0.0                    # marge del costat oposat (queda fix si no hi ha Alt)
        opp_v = (cb if v == "t" else ct) if v else 0.0
        cap_h = (100 - V) / 2 if alt else 100 - V - opp_h                 # màxim d'aquest marge: sempre en queda una mica visible
        cap_v = (100 - V) / 2 if alt else 100 - V - opp_v
        nh = min(cap_h, max(0.0, (cl if h == "l" else cr) + (dx if h == "l" else -dx))) if h else None
        nv = min(cap_v, max(0.0, (ct if v == "t" else cb) + (dy if v == "t" else -dy))) if v else None
        if shift and h and v:                                             # cantonada amb Maj: l'amplada i l'alçada es multipliquen pel mateix factor
            fw0, fh0 = 1 - (cl + cr) / 100, 1 - (ct + cb) / 100
            fw = 1 - (2 * nh if alt else nh + opp_h) / 100
            fh = 1 - (2 * nv if alt else nv + opp_v) / 100
            kw, kh = fw / fw0, fh / fh0
            k = kw if abs(kw - 1) >= abs(kh - 1) else kh
            lo_h, hi_h = V / (100 * fw0), (1 / fw0 if alt else (100 - opp_h) / (100 * fw0))
            lo_v, hi_v = V / (100 * fh0), (1 / fh0 if alt else (100 - opp_v) / (100 * fh0))
            k = min(min(hi_h, hi_v), max(max(lo_h, lo_v), k))
            nh = min(cap_h, max(0.0, (1 - fw0 * k) * 50 if alt else (1 - fw0 * k) * 100 - opp_h))
            nv = min(cap_v, max(0.0, (1 - fh0 * k) * 50 if alt else (1 - fh0 * k) * 100 - opp_v))
        out = dict(cl=cl, cr=cr, ctp=ct, cbt=cb)
        if h:
            out["cl"], out["cr"] = (nh, nh) if alt else ((nh, cr) if h == "l" else (cl, nh))
        if v:
            out["ctp"], out["cbt"] = (nv, nv) if alt else ((nv, cb) if v == "t" else (ct, nv))
        return {k: round(val, 1) for k, val in out.items()}

    def crop_drag(self, pos, mods) -> None:
        st = self._crop
        if st is None:
            return
        self.crop_edit.emit(st["cid"], self.crop_values(st, pos, mods), "drag")
        self.update()

    # ---- ratolí ----
    def crop_hover(self, pos) -> None:
        tgt = self.crop_target()
        if tgt is None:
            return
        c, img = tgt
        kind, name = self.crop_hit(pos, self.crop_window(c, self.crop_img_rect(img)))
        hot = name if kind == "grab" else None
        if hot != self.crop_hot:
            self.crop_hot = hot; self.update()
        shape = "PointingHandCursor" if kind == "btn" else CURSORS.get(name, "ArrowCursor") if kind == "grab" else "ArrowCursor"
        self.setCursor(getattr(Qt.CursorShape, shape))

    def crop_button(self, name: str) -> None:
        if name == "reset":
            self.crop_edit.emit(self.crop_id, dict.fromkeys(CROP_KEYS, 0.0), "set"); self.update()
        else:
            self.crop_exit.emit(name == "ok")

    def mousePressEvent(self, e) -> None:
        if not self.crop_mode:
            super().mousePressEvent(e); return
        tgt = self.crop_target()
        if e.button() != Qt.MouseButton.LeftButton or tgt is None:
            return
        c, img = tgt
        ir = self.crop_img_rect(img)
        kind, name = self.crop_hit(e.position(), self.crop_window(c, ir))
        if kind == "btn":
            self.crop_button(name); return
        if kind is None:
            return
        self._crop = dict(which=name, pos0=e.position(), ir=ir, v0={k: c[k] for k in CROP_KEYS}, cid=c["id"])
        self._last_pos = e.position()
        self.grabKeyboard()                                               # per rebre Maj / Alt durant l'arrossegament
        self.crop_edit.emit(c["id"], {}, "begin"); self.update()

    def mouseMoveEvent(self, e) -> None:
        if not self.crop_mode:
            super().mouseMoveEvent(e); return
        if self._crop is None:
            self.crop_hover(e.position()); return
        self._last_pos = e.position()
        self.crop_drag(e.position(), e.modifiers())

    def mouseReleaseEvent(self, e) -> None:
        if not self.crop_mode:
            super().mouseReleaseEvent(e); return
        st, self._crop = self._crop, None
        if st:
            self.releaseKeyboard()
            self.crop_edit.emit(st["cid"], {}, "end")
        self.crop_hover(e.position()); self.update()

    def mouseDoubleClickEvent(self, e) -> None:
        if not self.crop_mode:
            super().mouseDoubleClickEvent(e); return
        tgt = self.crop_target()
        if tgt is not None and self.crop_hit(e.position(), self.crop_window(tgt[0], self.crop_img_rect(tgt[1])))[1] == "move":
            self.crop_exit.emit(True)                                     # doble clic a dins del rectangle: aplica

    def leaveEvent(self, e) -> None:
        if self.crop_mode and self.crop_hot is not None:
            self.crop_hot = None; self.update()
        super().leaveEvent(e)

    def wheelEvent(self, e) -> None:
        if self.crop_mode:
            e.accept(); return                                            # la roda no ha de canviar el zoom del clip mentre es retalla
        super().wheelEvent(e)

    # ---- teclat ----
    def keyPressEvent(self, e) -> None:
        if self.crop_mode:
            if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self.crop_exit.emit(True); return
            if e.key() == Qt.Key.Key_Escape:
                self.crop_exit.emit(False); return
            if self._crop is not None and e.key() in (Qt.Key.Key_Shift, Qt.Key.Key_Alt):
                self.crop_drag(self._last_pos, e.modifiers()); return
        super().keyPressEvent(e)

    def keyReleaseEvent(self, e) -> None:
        if self.crop_mode and self._crop is not None and e.key() in (Qt.Key.Key_Shift, Qt.Key.Key_Alt):
            self.crop_drag(self._last_pos, e.modifiers()); return
        super().keyReleaseEvent(e)

    # ---- menú del botó dret ----
    def contextMenuEvent(self, e) -> None:
        tgt = self.crop_target() if self.crop_mode else None
        if tgt is None:
            super().contextMenuEvent(e); return
        c, img = tgt
        m = QMenu(self)
        acts = {m.addAction("Proporció " + lab): ratio for lab, ratio in CROP_RATIOS}
        m.addSeparator()
        a_reset, a_ok, a_cancel = m.addAction("Treu el retall"), m.addAction("Aplica (Retorn)"), m.addAction("Cancel·la (Esc)")
        ch = m.exec(e.globalPos())
        if ch in acts:
            self.crop_edit.emit(c["id"], crop_for_ratio(acts[ch], img.width(), img.height()), "set"); self.update()
        elif ch is a_reset:
            self.crop_button("reset")
        elif ch in (a_ok, a_cancel):
            self.crop_exit.emit(ch is a_ok)

    # ---- dibuix ----
    @staticmethod
    def ratio_label(a: float) -> str:
        for name, r in RATIO_NAMES:
            if abs(a / r - 1) < .012:
                return name
        return f"{a:.2f}".replace(".", ",") + ":1"

    def paintEvent(self, e) -> None:
        tgt = self.crop_target() if self.crop_mode else None
        if tgt is None:
            super().paintEvent(e); return
        c, img = tgt
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(C["bg0"]))
        ir = self.crop_img_rect(img)
        w = self.crop_window(c, ir)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(ir, img)
        outside = QPainterPath(); outside.addRect(ir)
        hole = QPainterPath(); hole.addRect(w)
        p.fillPath(outside.subtracted(hole), QColor(0, 0, 0, 170))        # el que se'n va, fosc
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(255, 255, 255, 30), 1)); p.drawRect(ir)
        p.setPen(QPen(QColor(255, 255, 255, 70), 1))                      # terços dins del retall
        for i in (1, 2):
            x, y = w.left() + w.width() * i / 3, w.top() + w.height() * i / 3
            p.drawLine(QPointF(x, w.top()), QPointF(x, w.bottom())); p.drawLine(QPointF(w.left(), y), QPointF(w.right(), y))
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        acc, white = QColor(C["accent"]), QColor("white")
        active = self._crop["which"] if self._crop is not None else self.crop_hot
        p.setPen(QPen(acc, 2.2 if self._crop is not None else 1.6)); p.drawRect(w)
        n = max(8.0, min(20.0, w.width() / 3, w.height() / 3))
        for name, (x, y, sx, sy) in dict(tl=(w.left(), w.top(), 1, 1), tr=(w.right(), w.top(), -1, 1),
                                         bl=(w.left(), w.bottom(), 1, -1), br=(w.right(), w.bottom(), -1, -1)).items():
            on = active == name                                           # cantonada: dos traços en L
            p.setPen(QPen(white if on else acc, 5 if on else 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap))
            p.drawLine(QPointF(x, y), QPointF(x + sx * n, y)); p.drawLine(QPointF(x, y), QPointF(x, y + sy * n))
        for name, (x, y, horiz) in dict(t=(w.center().x(), w.top(), True), b=(w.center().x(), w.bottom(), True),
                                        l=(w.left(), w.center().y(), False), r=(w.right(), w.center().y(), False)).items():
            on = active == name                                           # vora: barra curta al mig
            ln = max(8.0, min(26.0, (w.width() if horiz else w.height()) / 4))
            bar = QRectF(x - ln / 2, y - 2.5, ln, 5) if horiz else QRectF(x - 2.5, y - ln / 2, 5, ln)
            p.setPen(QPen(acc if on else QColor(255, 255, 255, 230), 1)); p.setBrush(white if on else acc)
            p.drawRoundedRect(bar, 2.5, 2.5)
        p.setBrush(Qt.BrushStyle.NoBrush)
        font = QFont(ui_family(), 9, QFont.Weight.DemiBold)               # botons de dalt
        p.setFont(font)
        for name, label in CROP_BTNS:
            r = self.crop_buttons()[name]
            main = name == "ok"
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(acc if main else QColor(C["bg3"])); p.drawRoundedRect(r, 7, 7)
            p.setPen(QColor(C["ink"]) if main else QColor(C["text"])); p.drawText(r, Qt.AlignmentFlag.AlignCenter, label)
        fw, fh = 1 - (c["cl"] + c["cr"]) / 100, 1 - (c["ctp"] + c["cbt"]) / 100
        info = f"{fw * 100:.0f} % × {fh * 100:.0f} % de l'original  ·  proporció {self.ratio_label(img.width() * fw / (img.height() * fh))}"
        hint = "Maj: manté la proporció · Alt: simètric · Clic dret: proporcions · Retorn: aplica · Esc: cancel·la"
        fm = QFontMetrics(font)
        avail = self.width() - 24
        p.setPen(QColor(C["text"])); p.drawText(QRectF(12, self.height() - 38, avail, 18), Qt.AlignmentFlag.AlignCenter,
                                               fm.elidedText(info, Qt.TextElideMode.ElideRight, int(avail)))
        p.setPen(QColor(C["muted"])); p.setFont(QFont(ui_family(), 8))
        p.drawText(QRectF(12, self.height() - 20, avail, 16), Qt.AlignmentFlag.AlignCenter,
                   QFontMetrics(p.font()).elidedText(hint, Qt.TextElideMode.ElideRight, int(avail)))
        p.end()
