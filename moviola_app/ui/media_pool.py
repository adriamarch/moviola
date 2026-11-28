"""Importació de mitjans en segon pla i llista de mitjans."""
from __future__ import annotations

import logging

from PySide6.QtCore import QMimeData, QObject, QRunnable, Qt, Signal
from PySide6.QtWidgets import QListWidget

from ..core.media_tools import peaks_of, probe, thumb_png


class Sig(QObject):
    done = Signal(str, object)


class MediaJob(QRunnable):
    def __init__(self, path: str, sig: Sig):
        super().__init__()
        self.path, self.sig = path, sig

    def run(self) -> None:
        try:
            info = probe(self.path)
            if info["dur"] > 0:
                info["thumb"] = thumb_png(self.path, info) if info["video"] else b""
                info["peaks"] = peaks_of(self.path) if info["audio"] else []
        except Exception as ex:                               # un fitxer corrupte no ha de tombar el fil
            logging.exception("Error important %s", self.path)
            info = dict(dur=0.0, error=str(ex))
        self.sig.done.emit(self.path, info)


class Pool(QListWidget):
    def mimeData(self, items):
        m = QMimeData()
        m.setText(items[0].data(Qt.ItemDataRole.UserRole))
        return m
