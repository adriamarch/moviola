"""Visor: ratolí, tiradors, arrossegament, teclat i menú contextual."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPolygonF
from PySide6.QtWidgets import QMenu

from ..core.clip_model import crop_box


class PreviewInteractionMixin:
    """Visor: ratolí, tiradors, arrossegament, teclat i menú contextual."""

    # ---- interacció ----
    def wheelEvent(self, e) -> None:
        dy = e.angleDelta().y()
        if dy:
            self.zoomed.emit(1.06 ** (dy / 120), bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier))
        e.accept()

    def primary(self):
        """(clip, fotograma) del clip seleccionat que es veu ara, o None."""
        for tr in sorted(self.vids):
            c = self.vids[tr]
            if c["id"] in self.sel_ids and tr in self.frames:
                return c, self.frames[tr]
        return None

    def base_size(self, c: dict, img) -> tuple:
        """Mida (px del giny) del clip a zoom 1 i sense estirament."""
        r = self.canvas_rect()
        _x, _y, fw, fh = crop_box(c)
        w, h = max(2.0, img.width() * fw), max(2.0, img.height() * fh)
        s = min(r.width() / w, r.height() / h)
        return w * s, h * s

    def handle_geom(self):
        """(clip, centre, 4 cantonades en píxels del giny) del clip seleccionat que es veu ara, o None."""
        p = self.primary()
        if p is None or p[0].get("ttl"):                                  # els clips de text no tenen tiradors de transformació
            return None
        c, img = p
        r = self.canvas_rect()
        bw, bh = self.base_size(c, img)
        hw, hh = bw * c["zoom"] * c["sx"] / 2, bh * c["zoom"] * c["sy"] / 2
        ctr = QPointF(r.center().x() + c["px"] * r.width() / 100, r.center().y() + c["py"] * r.height() / 100)
        a = math.radians(c["rot"]); ca, sa = math.cos(a), math.sin(a)
        pts = [ctr + QPointF(x * ca - y * sa, x * sa + y * ca) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        return c, ctr, pts

    def handles(self, g) -> list:
        """Tiradors: 0-3 cantonades, 4-7 vores (dalt, dreta, baix, esquerra; None si el costat és massa curt), 8 rotació."""
        _c, ctr, pts = g
        out = list(pts)
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            long_enough = math.hypot(pts[b].x() - pts[a].x(), pts[b].y() - pts[a].y()) >= self.MIN_EDGE
            out.append((pts[a] + pts[b]) / 2 if long_enough else None)
        top = (pts[0] + pts[1]) / 2
        v = top - ctr
        n = math.hypot(v.x(), v.y()) or 1.0
        out.append(top + QPointF(v.x() / n, v.y() / n) * self.ROT_OFF)
        return out

    def clip_poly(self, c: dict, img) -> list:
        """Els 4 vèrtexs (píxels del giny) que ocupa un clip de vídeo a la previsualització."""
        r = self.canvas_rect()
        bw, bh = self.base_size(c, img) if img is not None else (r.width(), r.height())
        hw, hh = bw * c["zoom"] * c["sx"] / 2, bh * c["zoom"] * c["sy"] / 2
        ctr = QPointF(r.center().x() + c["px"] * r.width() / 100, r.center().y() + c["py"] * r.height() / 100)
        a = math.radians(c["rot"]); ca, sa = math.cos(a), math.sin(a)
        return [ctr + QPointF(x * ca - y * sa, x * sa + y * ca) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]

    def clip_at(self, pos):
        """El clip visible més per sobre (V3 a dalt de tot) que hi ha sota el punt, o None. El text compta com a part del clip."""
        for tr in sorted(self.vids):                                      # pista 0 (V3) és la de dalt
            c = self.vids[tr]
            if c["op"] <= 0.01:
                continue
            if c["text"].strip() and self.text_rect(c).adjusted(-8, -6, 8, 6).contains(pos):
                return c
            if c.get("ttl"):
                continue
            if QPolygonF(self.clip_poly(c, self.frames.get(tr))).containsPoint(pos, Qt.FillRule.OddEvenFill):
                return c
        return None

    def hit(self, pos):
        g = None if self.bypass else self.handle_geom()
        if g is not None:
            hs = self.handles(g)
            for i in (8, 0, 1, 2, 3, 4, 5, 6, 7):                         # prioritat: rotació, cantonades, vores
                q = hs[i]
                if q is not None and math.hypot(q.x() - pos.x(), q.y() - pos.y()) <= (self.HANDLE_R if i < 4 else 10):
                    return ("corner" if i < 4 else "edge" if i < 8 else "rot"), i, g
        if self.bypass:
            return None, None, g
        pr = self.primary()
        top = self.clip_at(pos)
        if top is not None and (pr is None or top["id"] != pr[0]["id"]):
            return "pick", top["id"], g                                   # el clip de més amunt no és el seleccionat: se selecciona
        if top is None:
            return ("blank" if self.vids else None), None, g              # clic en buit: es deselecciona
        if pr is not None and pr[0]["text"].strip() and self.text_rect(pr[0]).adjusted(-8, -6, 8, 6).contains(pos):
            return "text", None, g                                       # el text es pot arrossegar pel seu compte
        if g is not None and QPolygonF(g[2]).containsPoint(pos, Qt.FillRule.OddEvenFill):
            return "move", None, g
        return None, None, g

    def mousePressEvent(self, e) -> None:
        if e.button() != Qt.MouseButton.LeftButton:
            return
        pos = e.position()
        kind, i, g = self.hit(pos)
        add = bool(e.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier))
        if kind == "blank":
            if self.sel_ids and not add:
                self.picked.emit(None, False)
            return
        if kind == "pick":
            self.picked.emit(i, add)                                      # Main actualitza la selecció (i sel_ids) de manera síncrona
            if add:
                return
            kind, i, g = self.hit(pos)                                    # i ja es pot arrossegar el clip acabat de seleccionar
            if kind not in ("text", "move"):
                return
        if kind is None:
            return
        if kind == "text":
            c = self.primary()[0]
            self._mode = dict(kind="text", pos0=pos, tx0=c["tx"], ty0=c["ty"], cid=c["id"])
            self._last_pos = pos
            self.grabKeyboard(); self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.xform.emit(c["id"], self.props_of(c), "begin")
            self.update(); return
        c, ctr, _pts = g
        img = self.primary()[1]
        bw, bh = self.base_size(c, img)
        a = math.radians(c["rot"])
        st = dict(kind=kind, i=i, pos0=pos, ctr0=ctr, u=QPointF(math.cos(a), math.sin(a)), v=QPointF(-math.sin(a), math.cos(a)),
                  z0=c["zoom"], sx0=c["sx"], sy0=c["sy"], px0=c["px"], py0=c["py"], rot0=c["rot"], cid=c["id"],
                  W0=bw * c["zoom"] * c["sx"], H0=bh * c["zoom"] * c["sy"], ang0=math.atan2(pos.y() - ctr.y(), pos.x() - ctr.x()))
        if kind == "corner":
            st["sgn"] = ((-1, -1), (1, -1), (1, 1), (-1, 1))[i]
        elif kind == "edge":
            st["sgn"] = ((0, -1), (1, 0), (0, 1), (-1, 0))[i - 4]
        self._mode, self._last_pos = st, pos
        self.grabKeyboard()                                               # per rebre Maj / Alt / Ctrl durant l'arrossegament
        self.grab_i = i if kind != "move" else None
        if kind == "move":
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self.xform.emit(c["id"], self.props_of(c), "begin")
        self.update()

    @staticmethod
    def props_of(c: dict) -> dict:
        return {k: c[k] for k in ("zoom", "sx", "sy", "px", "py", "rot", "tx", "ty")}

    def snap_axis(self, fn, k: float, lo: float, hi: float):
        """Imant d'un sol paràmetre k: fn(k) → vores (esq, dalt, dreta, baix) de la caixa del clip, lineals en k.
        Frena k quan una vora toca una vora del llenç. Retorna (k, línies a ressaltar)."""
        r = self.canvas_rect()
        b1, b2 = fn(1.0), fn(2.0)
        lines_of = ((r.left(), r.right()), (r.top(), r.bottom()), (r.left(), r.right()), (r.top(), r.bottom()))
        cands = []
        for e in range(4):
            slope = b2[e] - b1[e]
            if abs(slope) < 1e-6:
                continue
            for line in lines_of[e]:
                kc = (line - (b1[e] - slope)) / slope
                if lo <= kc <= hi:
                    cands.append(("v" if e in (0, 2) else "h", line, kc, abs(slope)))
        near = [(abs(k - kc) * sl, kc) for _a, _l, kc, sl in cands if abs(k - kc) * sl <= self.SNAP_PX]
        if not near:
            return k, []
        k = min(near)[1]
        return k, [(a, l) for a, l, kc, sl in cands if abs(k - kc) * sl < 1.0]

    def snap_move(self, cx: float, cy: float, g):
        """Frena el desplaçament quan el centre o les vores del clip coincideixen amb les del llenç."""
        r = self.canvas_rect()
        xs, ys = [p.x() for p in g[2]], [p.y() for p in g[2]]
        hw, hh = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
        lines = []
        for axis, c0, half, lo, mid, hi in (("v", cx, hw, r.left(), r.center().x(), r.right()), ("h", cy, hh, r.top(), r.center().y(), r.bottom())):
            opts = [(abs(c0 - mid), mid, mid), (abs(c0 - half - lo), lo + half, lo), (abs(c0 + half - hi), hi - half, hi)]
            d, val, line = min(opts)
            if d <= self.SNAP_PX:
                c0 = val; lines.append((axis, line))
            if axis == "v": cx = c0
            else: cy = c0
        return cx, cy, lines

    def drag_resize(self, pos, mods) -> None:
        st = self._mode
        sgx, sgy = st["sgn"]
        alt, shift = bool(mods & Qt.KeyboardModifier.AltModifier), bool(mods & Qt.KeyboardModifier.ShiftModifier)
        nosnap = bool(mods & Qt.KeyboardModifier.ControlModifier)
        u, v, c0, W0, H0 = st["u"], st["v"], st["ctr0"], st["W0"], st["H0"]
        P = c0 if alt else c0 - u * (sgx * W0 / 2) - v * (sgy * H0 / 2)    # pivot: el centre (Alt) o la vora / cantonada oposada
        f = .5 if alt else 1.0
        d0x, d0y = W0 * f, H0 * f
        d = pos - P
        mx = (d.x() * u.x() + d.y() * u.y()) * sgx
        my = (d.x() * v.x() + d.y() * v.y()) * sgy
        uniform = st["kind"] == "corner" and not shift
        if uniform:                                                       # projecció sobre la diagonal: proporcional
            k = (mx * d0x + my * d0y) / (d0x ** 2 + d0y ** 2)
            lo, hi = self.Z_MIN / st["z0"], self.Z_MAX / st["z0"]
            kx = ky = min(hi, max(lo, k))
        else:
            kx = mx / d0x if sgx else 1.0
            ky = my / d0y if sgy else 1.0
            kx = min(self.Z_MAX / st["sx0"], max(self.Z_MIN / st["sx0"], kx))
            ky = min(self.Z_MAX / st["sy0"], max(self.Z_MIN / st["sy0"], ky))

        def geom(a, b):
            Wn, Hn = W0 * a, H0 * b
            return (c0 if alt else P + u * (sgx * Wn / 2) + v * (sgy * Hn / 2)), Wn / 2, Hn / 2

        def bbox(a, b):
            ctr, hw, hh = geom(a, b)
            ca, sa = abs(u.x()), abs(u.y())
            ex, ey = hw * ca + hh * sa, hw * sa + hh * ca
            return ctr.x() - ex, ctr.y() - ey, ctr.x() + ex, ctr.y() + ey

        lines = []
        if not nosnap:
            if uniform:
                kx, lines = self.snap_axis(lambda t: bbox(t, t), kx, self.Z_MIN / st["z0"], self.Z_MAX / st["z0"]); ky = kx
            else:
                if sgx:
                    kx, l1 = self.snap_axis(lambda t: bbox(t, ky), kx, self.Z_MIN / st["sx0"], self.Z_MAX / st["sx0"]); lines += l1
                if sgy:
                    ky, l2 = self.snap_axis(lambda t: bbox(kx, t), ky, self.Z_MIN / st["sy0"], self.Z_MAX / st["sy0"]); lines += l2
        self.snap_lines = lines
        ctr, _hw, _hh = geom(kx, ky)
        r = self.canvas_rect()
        z = st["z0"] * kx if uniform else st["z0"]
        sx, sy = (st["sx0"], st["sy0"]) if uniform else (st["sx0"] * kx, st["sy0"] * ky)
        props = dict(zoom=z, sx=sx, sy=sy, px=(ctr.x() - r.center().x()) * 100 / r.width(), py=(ctr.y() - r.center().y()) * 100 / r.height(), rot=st["rot0"])
        txt = f"{z:.2f}×  (Maj: estira)" if uniform else f"↔ {z * sx:.2f}×  ↕ {z * sy:.2f}×"
        self.badge = (txt, pos)
        self.xform.emit(st["cid"], props, "drag")

    def drag_rotate(self, pos, mods) -> None:
        st = self._mode
        ctr = st["ctr0"]
        ang = math.atan2(pos.y() - ctr.y(), pos.x() - ctr.x())
        rot = st["rot0"] + math.degrees(ang - st["ang0"])
        rot = (rot + 180) % 360 - 180
        if mods & Qt.KeyboardModifier.ShiftModifier:
            rot = round(rot / 15) * 15
        elif not mods & Qt.KeyboardModifier.ControlModifier:              # imant a múltiples de 45°
            for t in range(-180, 181, 45):
                if abs(rot - t) < 3:
                    rot = float(t)
        rot = (rot + 180) % 360 - 180
        props = dict(zoom=st["z0"], sx=st["sx0"], sy=st["sy0"], px=st["px0"], py=st["py0"], rot=rot)
        self.badge = (f"{rot:.0f}°", pos)
        self.xform.emit(st["cid"], props, "drag")

    def drag_move(self, pos, mods, g) -> None:
        st = self._mode
        d = pos - st["pos0"]
        dx, dy = d.x(), d.y()
        if mods & Qt.KeyboardModifier.ShiftModifier:                      # un sol eix
            if abs(dx) >= abs(dy): dy = 0.0
            else: dx = 0.0
        cx, cy = st["ctr0"].x() + dx, st["ctr0"].y() + dy
        if mods & Qt.KeyboardModifier.ControlModifier:
            self.snap_lines = []
        else:
            cx, cy, self.snap_lines = self.snap_move(cx, cy, g)
        r = self.canvas_rect()
        px, py = (cx - r.center().x()) * 100 / r.width(), (cy - r.center().y()) * 100 / r.height()
        props = dict(zoom=st["z0"], sx=st["sx0"], sy=st["sy0"], px=px, py=py, rot=st["rot0"])
        self.badge = (f"X {px:+.1f} %   Y {py:+.1f} %", pos)
        self.xform.emit(st["cid"], props, "drag")

    def mouseMoveEvent(self, e) -> None:
        pos = e.position()
        if self._mode is None:
            kind, i, g = self.hit(pos)
            hot = i if kind in ("corner", "edge", "rot") else None
            if hot != self.hot:
                self.hot = hot; self.update()
            cur = Qt.CursorShape.ArrowCursor
            if kind in ("corner", "edge"):
                q = self.handles(g)[i]
                ang = math.degrees(math.atan2(q.y() - g[1].y(), q.x() - g[1].x())) % 180
                cur = (Qt.CursorShape.SizeHorCursor, Qt.CursorShape.SizeFDiagCursor, Qt.CursorShape.SizeVerCursor,
                       Qt.CursorShape.SizeBDiagCursor)[int(round(ang / 45)) % 4]
            elif kind == "rot":
                cur = Qt.CursorShape.CrossCursor
            elif kind == "move":
                cur = Qt.CursorShape.OpenHandCursor
            elif kind == "text":
                cur = Qt.CursorShape.SizeAllCursor
            elif kind == "pick":
                cur = Qt.CursorShape.PointingHandCursor
            self.setCursor(cur)
            return
        self._last_pos = pos
        self.drag_to(pos, e.modifiers())

    def drag_text(self, pos, mods) -> None:
        st = self._mode
        r = self.canvas_rect()
        d = pos - st["pos0"]
        dx, dy = d.x(), d.y()
        if mods & Qt.KeyboardModifier.ShiftModifier:                      # un sol eix
            if abs(dx) >= abs(dy): dy = 0.0
            else: dx = 0.0
        tx = min(100.0, max(-100.0, st["tx0"] + dx * 100 / r.width()))
        ty = min(100.0, max(-100.0, st["ty0"] + dy * 100 / r.height()))
        lines = []
        pr = self.primary()
        if pr is not None and not mods & Qt.KeyboardModifier.ControlModifier:   # imant al centre del llenç
            rc = self.text_rect({**pr[0], "tx": tx, "ty": ty})
            ox, oy = rc.center().x() - r.center().x(), rc.center().y() - r.center().y()
            if abs(ox) <= self.SNAP_PX:
                tx -= ox * 100 / r.width(); lines.append(("v", r.center().x()))
            if abs(oy) <= self.SNAP_PX:
                ty -= oy * 100 / r.height(); lines.append(("h", r.center().y()))
        self.snap_lines = lines
        self.badge = (f"X {tx:+.1f} %   Y {ty:+.1f} %", pos)
        self.xform.emit(st["cid"], dict(tx=tx, ty=ty), "drag")

    def drag_to(self, pos, mods) -> None:
        if self._mode is None:
            return
        k = self._mode["kind"]
        if k == "text":
            self.drag_text(pos, mods); self.update(); return
        g = self.handle_geom()
        if g is None:
            return
        if k in ("corner", "edge"): self.drag_resize(pos, mods)
        elif k == "rot": self.drag_rotate(pos, mods)
        else: self.drag_move(pos, mods, g)
        self.update()

    def keyPressEvent(self, e) -> None:
        """Mentre s'arrossega, Maj / Alt / Ctrl s'apliquen a l'instant, sense haver de moure el ratolí."""
        if self._mode is not None and e.key() in (Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Control):
            self.drag_to(self._last_pos, e.modifiers())
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e) -> None:
        if self._mode is not None and e.key() in (Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Control):
            self.drag_to(self._last_pos, e.modifiers())
        else:
            super().keyReleaseEvent(e)

    def mouseReleaseEvent(self, _e) -> None:
        st = self._mode
        self._mode = None; self.grab_i = None; self.snap_lines = []; self.badge = None
        if st:
            self.releaseKeyboard()
            self.xform.emit(st["cid"], {}, "end")
            self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def leaveEvent(self, _e) -> None:
        if self.hot is not None:
            self.hot = None; self.update()

    def mouseDoubleClickEvent(self, _e) -> None:
        self.reset_view.emit()

    # ---- menú contextual ----
    def command(self, name: str) -> None:
        """Ordres ràpides sobre el clip marcat (menú del botó dret)."""
        p = self.primary()
        if p is None:
            return
        c, img = p
        r = self.canvas_rect()
        bw, bh = self.base_size(c, img)
        wrap = lambda a: (a + 180) % 360 - 180
        props = {
            "fit": dict(zoom=1.0, sx=1.0, sy=1.0, px=0.0, py=0.0, rot=0.0),
            "fill": dict(zoom=min(self.Z_MAX, max(r.width() / bw, r.height() / bh)), sx=1.0, sy=1.0, px=0.0, py=0.0, rot=0.0),
            "stretch": dict(zoom=1.0, sx=min(self.Z_MAX, r.width() / bw), sy=min(self.Z_MAX, r.height() / bh), px=0.0, py=0.0, rot=0.0),
            "center": dict(px=0.0, py=0.0),
            "unstretch": dict(sx=1.0, sy=1.0),
            "norot": dict(rot=0.0),
            "rot_l": dict(rot=wrap(c["rot"] - 90)), "rot_r": dict(rot=wrap(c["rot"] + 90)),
            "flip_h": dict(fh=not c["fh"]), "flip_v": dict(fv=not c["fv"]),
            "reset": dict(zoom=1.0, sx=1.0, sy=1.0, px=0.0, py=0.0, rot=0.0),
        }.get(name)
        if props:
            self.xform.emit(c["id"], props, "set")

    def contextMenuEvent(self, e) -> None:
        has = not self.bypass and self.primary() is not None and not self.primary()[0].get("ttl")
        m = QMenu(self)
        acts = {}
        add = m.addAction("Afegeix text aquí")
        crop_a = m.addAction("Retalla el vídeo…"); crop_a.setEnabled(has); m.addSeparator()
        for item in (("fit", "Ajusta al llenç"), ("fill", "Omple el llenç"), ("stretch", "Estira al llenç"), None,
                     ("center", "Centra"), ("unstretch", "Restableix l'estirament"), ("norot", "Restableix la rotació"), None,
                     ("rot_l", "Gira 90° a l'esquerra"), ("rot_r", "Gira 90° a la dreta"),
                     ("flip_h", "Emmiralla horitzontalment"), ("flip_v", "Emmiralla verticalment"), None,
                     ("reset", "Restableix tota la transformació")):
            if item is None:
                m.addSeparator(); continue
            a = m.addAction(item[1]); a.setEnabled(has); acts[a] = item[0]
        ch = m.exec(e.globalPos())
        if ch is add:
            r = self.canvas_rect()
            self.add_text.emit((e.pos().x() - r.center().x()) * 100 / r.width(), (e.pos().y() - r.center().y()) * 100 / r.height())
        elif ch is crop_a:
            self.crop_request.emit()
        elif ch in acts:
            self.command(acts[ch])
