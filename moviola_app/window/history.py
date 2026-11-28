"""Finestra principal: desfés / refés."""
from __future__ import annotations

import copy
import time

from ..core.config import UNDO_LEVELS


class HistoryMixin:
    """Finestra principal: desfés / refés."""

    def push_undo(self, key: str | None = None) -> None:
        """Guarda un punt d'undo. Amb `key` s'agrupen edicions seguides del mateix camp."""
        now = time.monotonic()
        self.mark()
        if key and key == self.last_key and now - self.last_key_t < 1.2:
            self.last_key_t = now
            return
        self.last_key, self.last_key_t = key, now
        self.undo.append(self.snapshot())
        self.undo = self.undo[-UNDO_LEVELS:]
        self.redo.clear()

    def snapshot(self) -> dict:
        """Estat editable complet: clips, estat de les pistes, marcadors i rang."""
        return dict(clips=copy.deepcopy(self.clips), tstate=copy.deepcopy(self.tstate), markers=list(self.markers), rng=list(self.rng))

    def restore(self, snap: dict) -> None:
        self.clips, self.tstate = snap["clips"], snap["tstate"]
        self.markers, self.rng = list(snap["markers"]), list(snap["rng"])

    def history(self, source: list, target: list) -> None:
        if not source:
            return
        if self.vw.crop_mode:                                             # el retall en curs s'aplica abans de desfer / refer
            self.crop_end(True)
        ids = {c["id"] for c in self.sel}
        target.append(self.snapshot())
        self.restore(source.pop())
        self.sel = [c for c in self.clips if c["id"] in ids]
        self.last_key = None
        self.mark(); self.after_edit()

    def after_edit(self) -> None:
        self.load_insp(); self.tlw.refresh(); self.sync_scroll()
        self.set_t(min(self.t, max(self.total(), 0)) if self.playing else self.t, True)

    def changed(self) -> None:
        self.mark(); self.after_edit()
