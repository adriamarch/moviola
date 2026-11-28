"""Finestra principal: marcadors, rang In/Out i bucle."""
from __future__ import annotations

from PySide6.QtWidgets import QApplication, QMenu

from ..core.clip_model import short_t, tcode


class MarkersMixin:
    """Finestra principal: marcadors, rang In/Out i bucle."""

    # ---- marcadors i rang In/Out ----
    def range_valid(self) -> bool:
        return self.rng[0] is not None and self.rng[1] is not None and self.rng[1] > self.rng[0]

    def qt(self, t: float | None) -> float:
        return round((self.t if t is None else t) * self.fps) / self.fps

    def add_marker(self, t: float | None = None) -> None:
        t = self.qt(t)
        if any(abs(m - t) < .5 / self.fps for m in self.markers):
            return
        self.push_undo(); self.markers = sorted(self.markers + [t])
        self.tlw.update(); self.say(f"Marcador a {tcode(t, self.fps)}")

    def remove_markers(self, which: list) -> None:
        if not which:
            return
        self.push_undo(); self.markers = [m for m in self.markers if m not in which]
        self.tlw.update(); self.say("Marcador eliminat")

    def toggle_marker(self) -> None:
        near = [m for m in self.markers if abs(m - self.t) < .5 / self.fps]
        self.remove_markers(near) if near else self.add_marker()

    def marker_jump(self, k: int) -> None:
        e = .5 / self.fps
        cands = [m for m in self.markers if m > self.t + e] if k > 0 else [m for m in self.markers if m < self.t - e]
        if cands:
            self.set_t(cands[0] if k > 0 else cands[-1], True, True)

    def clear_markers(self) -> None:
        if self.markers:
            self.push_undo(); self.markers = []; self.tlw.update(); self.say("Marcadors esborrats")

    def after_range(self, msg: str) -> None:
        self.tlw.update(); self.refresh_status(); self.say(msg)

    def set_in(self, t: float | None = None) -> None:
        t = self.qt(t)
        self.push_undo(); self.rng[0] = t
        if self.rng[1] is not None and self.rng[1] <= t:
            self.rng[1] = None
        self.after_range("Entrada a " + tcode(t, self.fps))

    def set_out(self, t: float | None = None) -> None:
        t = self.qt(t)
        if self.rng[0] is not None and t <= self.rng[0]:
            self.say("La sortida ha de ser posterior a l'entrada."); return
        self.push_undo(); self.rng[1] = t
        self.after_range("Sortida a " + tcode(t, self.fps))

    def clear_range(self) -> None:
        if self.rng != [None, None]:
            self.push_undo(); self.rng = [None, None]; self.after_range("Rang esborrat")

    def ruler_menu(self, gpos, t: float) -> None:
        m = QMenu(self)
        near = [v for v in self.markers if abs(v - t) < 8 / self.tlw.pps]
        m.addAction("Afegeix un marcador aquí").triggered.connect(lambda *_: self.add_marker(t))
        d = m.addAction("Elimina el marcador"); d.setEnabled(bool(near)); d.triggered.connect(lambda *_: self.remove_markers(near))
        m.addSeparator()
        m.addAction("Marca l'entrada aquí").triggered.connect(lambda *_: self.set_in(t))
        m.addAction("Marca la sortida aquí").triggered.connect(lambda *_: self.set_out(t))
        m.addAction("Esborra el rang").triggered.connect(lambda *_: self.clear_range())
        m.exec(gpos)

    def mark(self) -> None:
        self.dirty = True
        self.update_title()

    def set_loop(self, v: bool) -> None:
        self.loop = bool(v)
        self.say("Bucle del rang " + ("activat" if v else "desactivat") + (" (marca In/Out amb I i O)." if v and not self.range_valid() else "."))

    def copy_chapters(self) -> None:
        pts = sorted(self.markers)
        if not pts:
            self.say("No hi ha marcadors."); return
        if pts[0] > .5:                                               # YouTube exigeix que el primer capítol sigui 0:00
            pts = [0.0] + pts
        lines = [f"{short_t(p)} {'Inici' if i == 0 and p == 0 else f'Capítol {i + 1}'}" for i, p in enumerate(pts)]
        QApplication.clipboard().setText("\n".join(lines))
        self.say(f"{len(lines)} capítols copiats al porta-retalls (edita els noms al lloc on els enganxis).")
