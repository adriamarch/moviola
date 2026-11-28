"""Finestra principal: selecció de clips."""
from __future__ import annotations

from ..core.clip_model import end


class SelectionMixin:
    """Finestra principal: selecció de clips."""

    def select_only(self, c) -> None: self.sel = [c]; self.last_key = None; self.load_insp(); self.tlw.refresh()

    def select_all(self) -> None: self.sel = list(self.clips); self.load_insp(); self.tlw.refresh()

    def select_none(self) -> None:
        if self.sel:
            self.sel = []; self.load_insp(); self.tlw.refresh()

    def toggle_sel(self, c) -> None:
        self.sel = [o for o in self.sel if o is not c] if self.is_sel(c) else self.sel + [c]
        self.load_insp(); self.tlw.refresh()

    def unlocked_sel(self) -> list: return [c for c in self.sel if not self.tstate[c["tr"]]["lock"]]

    def select_from_playhead(self) -> None:
        self.sel = [c for c in self.clips if end(c) > self.t + 1e-6]
        self.load_insp(); self.tlw.refresh()
        self.say(f"{len(self.sel)} clip(s) seleccionat(s) des del cap de lectura.")
