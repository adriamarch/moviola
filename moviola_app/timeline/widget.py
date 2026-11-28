"""Línia de temps: coordenades, ratolí, arrossegament i drops."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtWidgets import QWidget

from ..core.clip_model import dur, end
from ..core.config import HDR, MIN_CLIP, NV, RH, TH, TRACKS
from .drawing import TimelineDrawMixin

if TYPE_CHECKING:
    from ..window.main_window import Main


class Timeline(TimelineDrawMixin, QWidget):
    viewChanged = Signal()

    EDGE = 8                                                  # px sensibles per retallar a cada vora d'un clip

    def __init__(self, app: "Main"):
        super().__init__()
        self.A = app
        self.pps, self.sc = 70.0, 0.0                         # píxels per segon, desplaçament (s)
        self.drag = self.cache = self.guide = None
        self.setMinimumHeight(RH + len(TRACKS) * TH + 6)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)

    # ---- coordenades ----
    def px(self, t: float) -> float: return HDR + (t - self.sc) * self.pps

    def tm(self, x: float) -> float: return max(0.0, (x - HDR) / self.pps + self.sc)

    def quant(self, t: float) -> float: return max(0.0, round(t * self.A.fps) / self.A.fps)

    def rect(self, c: dict) -> QRectF: return QRectF(self.px(c["s"]), RH + c["tr"] * TH + 4, max(3.0, dur(c) * self.pps), TH - 8)

    def btn(self, i: int, k: int) -> QRectF: return QRectF(HDR - 54 + k * 26, RH + i * TH + (TH - 22) / 2, 24, 22)

    def visible_secs(self) -> float: return max(1.0, (self.width() - HDR) / self.pps)

    def hit(self, x: float, y: float):
        for c in reversed(self.A.clips):
            if self.rect(c).contains(QPointF(x, y)):
                return c
        return None

    def refresh(self) -> None:
        self.cache = None
        self.update()

    def resizeEvent(self, e) -> None:
        self.cache = None
        self.viewChanged.emit()

    def zoom_fit(self) -> None:
        total = max(self.A.total(), 5.0)
        self.pps = max(4.0, min(800.0, (self.width() - HDR - 30) / total))
        self.sc = 0.0
        self.refresh()
        self.viewChanged.emit()

    # ---- edició amb el ratolí ----
    def snap(self, t: float, c: dict, endoff: float = 0.0) -> float:
        """Imanta `t` (o `t + endoff`, la vora dreta) a vores de clips, al cap de lectura o a 0; si no, quantitza als fotogrames."""
        self.guide = None
        if not self.A.snapping:
            return self.quant(t)
        th = 8 / self.pps
        selected = {id(o) for o in self.A.sel}
        cands = [0.0, self.A.t] + list(self.A.markers) + [v for v in self.A.rng if v is not None] \
            + [v for o in self.A.clips if id(o) not in selected for v in (o["s"], end(o))]
        for v in cands:
            if abs(t - v) < th:
                self.guide = v
                return v
            if endoff and abs(t + endoff - v) < th:
                self.guide = v
                return v - endoff
        return self.quant(t)

    def mousePressEvent(self, e) -> None:
        A = self.A
        x, y = e.position().x(), e.position().y()
        self.setFocus()
        if e.button() == Qt.MouseButton.RightButton:
            if y >= RH and x >= HDR:
                c = self.hit(x, y)
                if c and not A.is_sel(c):
                    A.select_only(c)
                A.context_menu(e.globalPosition().toPoint())
            elif y < RH and x >= HDR:
                A.ruler_menu(e.globalPosition().toPoint(), self.quant(self.tm(x)))
            return
        if y >= RH and x < HDR:                                                       # capçalera de pista
            i = int((y - RH) // TH)
            if 0 <= i < len(TRACKS):
                for k, key in ((0, "off"), (1, "lock")):
                    if self.btn(i, k).contains(QPointF(x, y)):
                        A.push_undo()
                        A.tstate[i][key] = not A.tstate[i][key]
                        self.refresh(); A.set_t(A.t, True)
                        return
            return
        if y >= RH:
            c = self.hit(x, y)
            if c:
                if e.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
                    A.toggle_sel(c)
                    return
                if not A.is_sel(c):
                    A.select_only(c)
                if A.tstate[c["tr"]]["lock"]:
                    return
                r = self.rect(c)
                mode = "L" if x - r.left() < self.EDGE else "R" if r.right() - x < self.EDGE else "M"
                if len(A.sel) > 1 and mode != "M":
                    mode = "M"
                self.drag = dict(k=mode, c=c, off=self.tm(x) - c["s"], x0=x, y0=y, moved=False,
                                 orig={o["id"]: (o["s"], o["i"], o["o"], o["tr"]) for o in A.sel})
                return
            A.select_none()
        self.drag = dict(k="S")                                                       # arrossegar el cap de lectura
        A.scrubbing = True                                                            # la reproducció s'atura mentre el ratolí és premut
        A.set_t(self.quant(self.tm(x)) if x >= HDR else 0, True)

    def mouseMoveEvent(self, e) -> None:
        A, d = self.A, self.drag
        x, y = e.position().x(), e.position().y()
        if not d:
            c = self.hit(x, y) if y >= RH and x >= HDR else None
            self.setToolTip(self.clip_tip(c) if c else "")
            if c and not A.tstate[c["tr"]]["lock"]:
                r = self.rect(c)
                edge = (x - r.left() < self.EDGE or r.right() - x < self.EDGE) and len(A.sel) <= 1
                self.setCursor(Qt.CursorShape.SizeHorCursor if edge else Qt.CursorShape.OpenHandCursor)
            else:
                self.unsetCursor()
            return
        if d["k"] == "S":
            A.set_t(self.quant(self.tm(x)), True)
            return
        if not d["moved"]:
            if abs(x - d["x0"]) < 3 and abs(y - d["y0"]) < 3:
                return
            A.push_undo()
            d["moved"] = True
        c, k = d["c"], d["k"]
        o0 = d["orig"][c["id"]]
        if k == "M":
            ns = self.snap(self.tm(x) - d["off"], c, dur(c))
            ds = max(ns - o0[0], -min(v[0] for v in d["orig"].values()))
            dt = int((y - RH) // TH) - o0[3]
            for v in d["orig"].values():                      # no es pot creuar de vídeo a àudio
                lo, hi = (0, NV - 1) if v[3] < NV else (NV, len(TRACKS) - 1)
                dt = max(lo - v[3], min(hi - v[3], dt))
            for o in A.sel:
                v = d["orig"].get(o["id"])
                if v is None:
                    continue
                o["s"] = v[0] + ds
                nt = v[3] + dt
                if not A.tstate[nt]["lock"] and not A.tstate[v[3]]["lock"]:
                    o["tr"] = nt
        elif k == "L":
            ns = self.snap(self.tm(x), c)
            ni = min(max(0.0, o0[1] - o0[0] * c["speed"], o0[1] + (ns - o0[0]) * c["speed"]), o0[2] - MIN_CLIP * c["speed"])
            c["i"] = ni
            c["s"] = max(0.0, o0[0] + (ni - o0[1]) / c["speed"])
        else:
            ns = self.snap(self.tm(x), c)
            c["o"] = min(max(o0[1] + MIN_CLIP * c["speed"], o0[1] + (ns - o0[0]) * c["speed"]), c["dur"])
        self.refresh()

    def mouseReleaseEvent(self, e) -> None:
        d, self.drag, self.guide = self.drag, None, None
        if d and d["k"] != "S" and d["moved"]:
            self.A.changed()
        elif d and d["k"] == "S":
            self.A.end_scrub()
        self.update()

    def wheelEvent(self, e) -> None:
        d = e.angleDelta().y() or e.angleDelta().x()
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            tt = self.tm(e.position().x())
            self.pps = min(800.0, max(4.0, self.pps * (1.15 if d > 0 else 1 / 1.15)))
            self.sc = max(0.0, tt - (e.position().x() - HDR) / self.pps)
        else:
            self.sc = max(0.0, self.sc - d / 120 * 90 / self.pps)
        self.refresh()
        self.viewChanged.emit()

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasText() or e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dragMoveEvent(self, e) -> None: e.acceptProposedAction()

    def dropEvent(self, e) -> None:
        m = e.mimeData()
        x, y = e.position().x(), e.position().y()
        if m.hasUrls():
            self.A.import_files([u.toLocalFile() for u in m.urls() if u.isLocalFile()])
            return
        path = m.text()
        if path in self.A.media:
            self.A.add_clip(path, self.tm(x), int((y - RH) // TH))
