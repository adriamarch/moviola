"""Línia de temps: tot el dibuix (regle, pistes, clips, superposicions)."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
)

from ..core.clip_model import dur, end, has_fx, is_video, tcode
from ..core.config import HDR, NV, RH, TH, TRACKS
from ..ui.theme import C, TRACK_COLORS, ui_family


class TimelineDrawMixin:
    """Línia de temps: tot el dibuix (regle, pistes, clips, superposicions)."""

    # ---- dibuix ----
    def paintEvent(self, e) -> None:
        dpr = self.devicePixelRatioF()
        if self.cache is None or self.cache.size() != self.size() * dpr:
            pm = QPixmap(self.size() * dpr)
            pm.setDevicePixelRatio(dpr)
            pm.fill(QColor(C["bg0"]))
            q = QPainter(pm)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            self.draw_static(q)
            q.end()
            self.cache = pm
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rounded = QPainterPath(); rounded.addRoundedRect(QRectF(0, 0, self.width(), self.height() + 12), 11, 11)      # cantonades superiors arrodonides
        p.setClipPath(rounded)
        p.drawPixmap(0, 0, self.cache)
        if self.guide is not None and self.drag and self.drag.get("moved"):          # guia de l'imant
            gx = self.px(self.guide)
            if HDR <= gx <= self.width():
                p.setPen(QPen(QColor(C["accent"]), 1, Qt.PenStyle.DashLine))
                p.drawLine(int(gx), RH, int(gx), self.height())
        self.draw_overlays(p)
        x = self.px(self.A.t)
        if HDR - 1 <= x <= self.width():                                              # cap de lectura amb llum suau
            col = QColor(C["playhead"])
            glow = QColor(col); glow.setAlpha(44)
            p.setPen(QPen(glow, 6)); p.drawLine(QPointF(x, RH), QPointF(x, self.height()))
            p.setPen(QPen(col, 1.5)); p.drawLine(QPointF(x, 0), QPointF(x, self.height()))
            p.setBrush(col)
            p.setPen(QPen(col, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolygon(QPolygonF([QPointF(x - 5.5, 3), QPointF(x + 5.5, 3), QPointF(x + 5.5, 8.5), QPointF(x, 14), QPointF(x - 5.5, 8.5)]))
        p.end()

    def draw_overlays(self, p: QPainter) -> None:
        """Rang In/Out i marcadors (es dibuixen sobre la memòria cau, sense invalidar-la)."""
        A, W, H = self.A, self.width(), self.height()
        acc = QColor(C["accent"])
        if A.range_valid():
            xa, xb = max(HDR, self.px(A.rng[0])), min(W, self.px(A.rng[1]))
            if xb > xa:
                p.fillRect(QRectF(xa, 0, xb - xa, RH), QColor(255, 122, 26, 70))
                p.fillRect(QRectF(xa, RH, xb - xa, H - RH), QColor(255, 122, 26, 18))
        for k, v in enumerate(A.rng):
            if v is None:
                continue
            x = self.px(v)
            if HDR <= x <= W:
                p.setPen(QPen(acc, 2))
                p.drawLine(QPointF(x, 0), QPointF(x, H))
                s = 7 if k == 0 else -7
                p.drawLine(QPointF(x, 1), QPointF(x + s, 1)); p.drawLine(QPointF(x, RH - 1), QPointF(x + s, RH - 1))
        warn = QColor(C["warn"])
        for m in A.markers:
            x = self.px(m)
            if HDR <= x <= W:
                p.setPen(QPen(warn, 1, Qt.PenStyle.DotLine))
                p.drawLine(QPointF(x, RH), QPointF(x, H))
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(warn)
                p.drawPolygon(QPolygonF([QPointF(x - 5, RH - 13), QPointF(x + 5, RH - 13), QPointF(x + 5, RH - 5), QPointF(x, RH), QPointF(x - 5, RH - 5)]))

    def clip_tip(self, c: dict) -> str:
        extra = f" · ×{c['speed']:g}" if c["speed"] != 1 else ""
        return f"{c['name']}\n{tcode(c['s'], self.A.fps)} → {tcode(end(c), self.A.fps)}  ({dur(c):.2f} s{extra})\n{c['path']}"

    def draw_toggle(self, p: QPainter, r: QRectF, kind: int, on: bool, video: bool) -> None:
        """Botons de la capçalera de pista: kind 0 = ocult/silenciat, kind 1 = bloquejat."""
        p.save()
        cx, cy = r.center().x(), r.center().y()
        active = QColor(C["err"] if kind == 0 else C["accent"])
        p.setBrush(active.darker(220) if on else QColor(C["bg4"]))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(r, 5, 5)
        ink = QColor("#ffffff") if on else QColor(C["muted"])
        p.setPen(QPen(ink, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if kind == 0 and video:                               # ull
            p.drawEllipse(QRectF(cx - 7, cy - 4, 14, 8)); p.drawEllipse(QPointF(cx, cy), 1.6, 1.6)
        elif kind == 0:                                       # altaveu
            p.setBrush(ink)
            p.drawPolygon(QPolygonF([QPointF(cx - 6, cy - 2.5), QPointF(cx - 2.5, cy - 2.5), QPointF(cx + 2, cy - 6),
                                     QPointF(cx + 2, cy + 6), QPointF(cx - 2.5, cy + 2.5), QPointF(cx - 6, cy + 2.5)]))
        else:                                                 # cadenat
            p.drawRect(QRectF(cx - 5, cy - 1, 10, 7))
            p.drawArc(QRectF(cx - 3.5 + (0 if on else 4), cy - 7, 7, 9), 0, 180 * 16)
        if kind == 0 and on:                                  # barra diagonal: pista desactivada
            p.setPen(QPen(QColor("#fff"), 1.8))
            p.drawLine(QPointF(cx - 8, cy + 7), QPointF(cx + 8, cy - 7))
        p.restore()

    def draw_static(self, p: QPainter) -> None:
        A, W, H = self.A, self.width(), self.height()
        # pistes
        for i, name in enumerate(TRACKS):
            y, off, lock = RH + i * TH, A.tstate[i]["off"], A.tstate[i]["lock"]
            p.fillRect(0, y, W, TH, QColor(C["bg1"] if i % 2 else C["bg2"]))
            hg = QLinearGradient(0, 0, HDR, 0)
            hg.setColorAt(0, QColor(C["bg3"])); hg.setColorAt(1, QColor(C["bg2"]))
            p.fillRect(QRectF(0, y, HDR, TH), QBrush(hg))
            tc = TRACK_COLORS[i] if not off else QColor(C["faint"])
            sg = QLinearGradient(0, y, 0, y + TH)
            sg.setColorAt(0, tc.lighter(118)); sg.setColorAt(1, tc.darker(125))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(sg))
            p.drawRoundedRect(QRectF(0, y + 7, 4, TH - 14), 2, 2)
            p.setPen(QColor(C["text"]) if not off else QColor(C["faint"]))
            p.setFont(QFont(ui_family(), 10, QFont.Weight.DemiBold))
            p.drawText(QRectF(16, y, 40, TH), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, name)
            self.draw_toggle(p, self.btn(i, 0), 0, off, i < NV)
            self.draw_toggle(p, self.btn(i, 1), 1, lock, i < NV)
            p.setPen(QColor(C["line"]))
            p.drawLine(0, y + TH, W, y + TH)
            if i == NV - 1:                                   # separació vídeo / àudio
                p.setPen(QPen(QColor(C["bg4"]), 2)); p.drawLine(0, y + TH, W, y + TH)
            p.setPen(QColor(C["line"])); p.drawLine(HDR - 1, y, HDR - 1, y + TH)
        # regle
        rg = QLinearGradient(0, 0, 0, RH)
        rg.setColorAt(0, QColor(C["bg3"])); rg.setColorAt(1, QColor(C["bg2"]))
        p.fillRect(QRectF(0, 0, W, RH), QBrush(rg))
        p.setPen(QColor(C["line"])); p.drawLine(0, RH - 1, W, RH - 1)
        fps = A.fps
        step = next((v for v in (1 / fps, 2 / fps, 5 / fps, .5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800) if v * self.pps >= 90), 3600)
        t = int(self.sc / step) * step
        minor = QColor(C["faint"]); minor.setAlpha(120)
        p.setFont(QFont(ui_family(), 8))
        while self.px(t) < W:
            x = self.px(t)
            if x >= HDR:
                p.setPen(QColor(C["faint"])); p.drawLine(int(x), RH - 10, int(x), RH)
                p.setPen(QColor(C["muted"])); p.drawText(int(x) + 5, RH - 13, tcode(t, fps)[3:] if step < 1 else tcode(t, fps)[:8])
            for k in range(1, 5):
                xm = self.px(t + step * k / 5)
                if HDR <= xm < W:
                    p.setPen(minor); p.drawLine(int(xm), RH - 5, int(xm), RH)
            t += step
        # clips
        view = QRectF(HDR, RH, W - HDR, H)
        for c in A.clips:
            r = self.rect(c)
            if r.right() < HDR or r.left() > W:
                continue
            p.setClipRect(view)
            self.draw_clip(p, c, r, view)
        p.setClipping(False)
        sh = QLinearGradient(HDR, 0, HDR + 9, 0)                                  # ombra interior sota la capçalera de pistes
        sh.setColorAt(0, QColor(0, 0, 0, 85)); sh.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(HDR, RH, 9, H - RH), QBrush(sh))
        if not A.clips:                                                            # estat buit: zona de deixar anar
            area = QRectF(HDR + 26, RH + 12, W - HDR - 52, NV * TH - 24)
            if area.width() > 160:
                p.setPen(QPen(QColor(C["bg4"]), 1.2, Qt.PenStyle.DashLine)); p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(area, 12, 12)
                cx, cy = area.center().x(), area.center().y() - 16
                p.setPen(QPen(QColor(C["faint"]), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawEllipse(QPointF(cx, cy), 14, 14); p.drawLine(QPointF(cx - 5.5, cy), QPointF(cx + 5.5, cy)); p.drawLine(QPointF(cx, cy - 5.5), QPointF(cx, cy + 5.5))
                p.setPen(QColor(C["muted"])); p.setFont(QFont(ui_family(), 11, QFont.Weight.DemiBold))
                p.drawText(QRectF(area.left(), cy + 22, area.width(), 22), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, "Arrossega aquí vídeos i àudios")
                p.setPen(QColor(C["faint"])); p.setFont(QFont(ui_family(), 9))
                p.drawText(QRectF(area.left(), cy + 44, area.width(), 20), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, "o fes doble clic en un mitjà de la llista")
        p.fillRect(QRectF(0, 0, HDR, RH), QBrush(rg))
        p.setPen(QColor(C["line"])); p.drawLine(0, RH - 1, HDR, RH - 1); p.drawLine(HDR - 1, 0, HDR - 1, RH)
        p.setPen(QColor(C["muted"]))
        p.setFont(QFont(ui_family(), 9))
        p.drawText(QRectF(0, 0, HDR, RH), Qt.AlignmentFlag.AlignCenter, f"{fps} fps")

    def draw_clip(self, p: QPainter, c: dict, r: QRectF, view: QRectF) -> None:
        A = self.A
        col = TRACK_COLORS[c["tr"]]
        sel, off = A.is_sel(c), A.tstate[c["tr"]]["off"]
        offline, locked = c["path"] in A.offline, A.tstate[c["tr"]]["lock"]
        info, video = A.media.get(c["path"], {}), is_video(c)
        base = .38 if off else 1.0
        rad = 6
        p.setOpacity(base)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 80)); p.drawRoundedRect(r.translated(0, 1.5), rad, rad)         # ombra de contacte
        if sel:                                                                                      # halo del clip seleccionat
            halo = QColor(C["accent"]); halo.setAlpha(60)
            p.setPen(QPen(halo, 5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(r, rad, rad)
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0, col.darker(105)); g.setColorAt(1, col.darker(165))
        p.setBrush(g)
        p.setPen(QPen(QColor(C["accent"]) if sel else col.lighter(128), 2 if sel else 1))
        p.drawRoundedRect(r, rad, rad)
        clip_path = QPainterPath(); clip_path.addRoundedRect(r.adjusted(1, 1, -1, -1), rad - 1, rad - 1)
        p.setClipPath(clip_path)
        p.setClipRect(r.intersected(view), Qt.ClipOperation.IntersectClip)
        inner = r.adjusted(1, 1, -1, -1)
        # miniatura (vídeo)
        pm = info.get("thumb_s")
        if video and pm is not None and not pm.isNull():
            w = min(pm.width(), inner.width())
            p.setOpacity(base * .75)
            p.drawPixmap(QRectF(inner.left(), inner.top(), w, inner.height()), pm, QRectF(0, 0, w, pm.height()))
            p.setOpacity(base)
        # ona d'àudio
        peaks = info.get("peaks")
        if c["au"] and peaks:
            y0, y1 = (r.top() + 18, r.bottom() - 5) if not video else (r.top() + r.height() * .62, r.bottom() - 5)
            mid, half = (y0 + y1) / 2, (y1 - y0) / 2
            p.setPen(QPen(QColor(255, 255, 255, 165 if not video else 125), 1))
            xa, xb = max(r.left(), HDR), min(r.right(), self.width())
            k = max(1, int(2 / self.pps * c["speed"] * 100))
            x = xa
            gain = min(1.0, c["vol"]) ** .5
            while x < xb:
                idx = int((c["i"] + (x - r.left()) / self.pps * c["speed"]) * 100)
                if 0 <= idx < len(peaks):
                    a = max(peaks[idx:idx + k] or [0]) * gain
                    hh = max(.5, a * half)
                    p.drawLine(QPointF(x, mid - hh), QPointF(x, mid + hh))
                x += 2
        # llum superior i franja fosca per llegir l'etiqueta
        lg = QLinearGradient(0, r.top(), 0, r.top() + 24)
        lg.setColorAt(0, QColor(0, 0, 0, 115)); lg.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(r.left(), r.top(), r.width(), 24), QBrush(lg))
        p.setPen(QPen(QColor(255, 255, 255, 46), 1)); p.drawLine(QPointF(r.left() + 6, r.top() + 1.5), QPointF(r.right() - 6, r.top() + 1.5))
        # fades
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 55))
        if c["fi"] > 0:
            w = c["fi"] * self.pps
            p.drawPolygon(QPolygonF([QPointF(r.left(), r.bottom()), QPointF(r.left() + w, r.top()), QPointF(r.left(), r.top())]))
        if c["fo"] > 0:
            w = c["fo"] * self.pps
            p.drawPolygon(QPolygonF([QPointF(r.right(), r.bottom()), QPointF(r.right() - w, r.top()), QPointF(r.right(), r.top())]))
        # fitxer no localitzat
        if offline:
            p.setBrush(QBrush(QColor(239, 68, 68, 150), Qt.BrushStyle.BDiagPattern))
            p.drawRect(r)
        elif locked:
            p.setBrush(QBrush(QColor(0, 0, 0, 90), Qt.BrushStyle.BDiagPattern))
            p.drawRect(r)
        # etiquetes
        p.setOpacity(base)
        p.setFont(QFont(ui_family(), 8, QFont.Weight.DemiBold))
        label = ("⚠ " if offline else "") + ("T · " if c["text"].strip() else "") + ("fx · " if has_fx(c) else "") + c["name"]
        if c.get("ttl"):
            label = ("⚠ " if offline else "") + "T · " + (c["text"].replace("\\n", " ").replace("\n", " ").strip() or "Text")
        lab_r = r.adjusted(9, 5, -6, -4)
        label = QFontMetricsF(p.font()).elidedText(label, Qt.TextElideMode.ElideRight, max(0.0, lab_r.width()))
        p.setPen(QColor(0, 0, 0, 130)); p.drawText(lab_r.translated(0, 1), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, label)
        p.setPen(QColor("white")); p.drawText(lab_r, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, label)
        p.setPen(QColor(255, 255, 255, 185))
        p.drawText(r.adjusted(9, 0, -6, -4), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
                   f"{dur(c):.1f}s" + (f"  ×{c['speed']:g}" if c["speed"] != 1 else ""))
        if sel and r.width() > 34:                                                                  # nanses de retall
            p.setClipping(False); p.setClipRect(view)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, 215))
            for gx in (r.left() + 3.5, r.right() - 6.5):
                p.drawRoundedRect(QRectF(gx, r.center().y() - 8, 3, 16), 1.5, 1.5)
        p.setOpacity(1.0)
