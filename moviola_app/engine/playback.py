"""Motor de reproducció: reproductors de vídeo / àudio sincronitzats amb el cap de lectura."""
from __future__ import annotations

import logging

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QImageReader
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink

from ..core.config import MAX_AUDIO, NV


class Slot:
    """Un reproductor. El clip es carrega una sola vegada i després només es resincronitza."""

    DRIFT_MS = 350                                            # desviació tolerada abans de tornar a buscar la posició

    def __init__(self, sink=None):
        self.pl = QMediaPlayer()
        self.ao = QAudioOutput()
        self.pl.setAudioOutput(self.ao)
        self.sink = sink                                      # els fotogrames van al visor, que els compon amb els efectes
        if sink is not None:
            self.pl.setVideoSink(sink)
        self.cid = self.path = self.pending = None
        self.rate, self.want = 1.0, False
        self.pl.mediaStatusChanged.connect(self._status)
        self.pl.errorOccurred.connect(lambda _err, msg: logging.warning("Reproductor (%s): %s", self.path, msg))

    def _status(self, st) -> None:
        ready = (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia)
        if st in ready and self.pending is not None:
            pos, self.pending = self.pending, None
            self.pl.setPosition(pos)
            self.apply()

    def apply(self) -> None:
        state = self.pl.playbackState()
        if self.want and state != QMediaPlayer.PlaybackState.PlayingState:
            self.pl.play()
        elif not self.want and state != QMediaPlayer.PlaybackState.PausedState:
            self.pl.pause()

    def sync(self, c: dict, t: float, vol: float, playing: bool, force: bool) -> None:
        pos = int((c["i"] + (t - c["s"]) * c["speed"]) * 1000)
        self.want, self.cid = playing, c["id"]
        self.ao.setVolume(max(0.0, min(1.0, vol)))
        if self.path != c["path"]:
            self.path, self.pending = c["path"], pos
            self.pl.setSource(QUrl.fromLocalFile(c["path"]))
        elif self.pending is not None:
            self.pending = pos
        elif force or abs(self.pl.position() - pos) > self.DRIFT_MS:
            self.pl.setPosition(pos)
        if self.rate != c["speed"]:
            self.rate = c["speed"]
            self.pl.setPlaybackRate(c["speed"])
        self.apply()

    def release(self) -> None:
        if self.path is not None:
            self.pl.stop()
            self.pl.setSource(QUrl())
            self.cid = self.path = self.pending = None
        self.want = False


class Engine:
    """Un reproductor de vídeo per pista (V1-V3, amb el seu so) + diversos reproductors d'àudio: se senten totes les pistes alhora."""

    def __init__(self, preview, n: int = MAX_AUDIO):
        self.pv = preview
        self.imgs: dict = {}                                  # ruta -> QImage (fotos ja reduïdes per al visor)
        self.shown: dict = {}                                 # pista -> ruta de la foto que es mostra ara
        self.vids = []
        for i in range(NV):
            sink = QVideoSink()
            sink.videoFrameChanged.connect(lambda frame, i=i: preview.feed(i, frame))
            self.vids.append(Slot(sink))
        self.audio = [Slot() for _ in range(n)]
        self.master = 1.0

    def image(self, path: str):
        """Foto per al visor: es llegeix una sola vegada, girada segons l'EXIF i reduïda a 1920 px."""
        im = self.imgs.get(path)
        if im is None:
            rd = QImageReader(path); rd.setAutoTransform(True)
            im = rd.read()
            if im.isNull():
                logging.warning("Foto il·legible: %s", path); return None
            if max(im.width(), im.height()) > 1920:
                im = im.scaled(1920, 1920, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            if len(self.imgs) >= 24:
                self.imgs.pop(next(iter(self.imgs)))
            self.imgs[path] = im
        return im

    def update(self, vids: dict, auds, t, playing, force) -> None:
        for i, slot in enumerate(self.vids):
            c = vids.get(i)
            if c is not None and c.get("img"):                # foto: no cal reproductor, es pinta directament al visor
                if slot.path is not None:
                    slot.release()
                im = self.image(c["path"])
                if im is None:
                    self.shown.pop(i, None); self.pv.drop(i)
                elif self.shown.get(i) != c["path"] or i not in self.pv.frames:
                    self.pv.frames[i] = im; self.shown[i] = c["path"]
                continue
            if self.shown.pop(i, None) is not None:
                self.pv.drop(i)
            if c is None:
                if slot.path is not None:
                    slot.release(); self.pv.drop(i)
                continue
            old = slot.path
            slot.sync(c, t, (c["vol"] if c["au"] else 0.0) * self.master, playing, force)
            if slot.path != old:                              # un altre fitxer: s'esborra el fotograma antic fins que arribi el nou
                self.pv.drop(i)
        # Reutilitza el reproductor que ja té el clip; la resta s'assignen als lliures.
        taken: dict = {}
        for c in auds:
            slot = next((x for x in self.audio if x.cid == c["id"] and x not in taken.values()), None)
            if slot:
                taken[c["id"]] = slot
        for c in auds:
            if c["id"] not in taken:
                slot = next((x for x in self.audio if x not in taken.values()), None)
                if slot:
                    taken[c["id"]] = slot
        for slot in self.audio:
            if slot not in taken.values():
                slot.release()
        for c in auds:
            if c["id"] in taken:
                taken[c["id"]].sync(c, t, c["vol"] * self.master, playing, force)

    def hold(self) -> None:
        for slot in self.vids + self.audio:
            if slot.path:
                slot.want = False
                slot.apply()

    def shutdown(self) -> None:
        for slot in self.vids + self.audio:
            slot.release()
        self.shown.clear(); self.imgs.clear()
        self.pv.clear()


class NullEngine:
    """Substitut sense so ni imatge (mode HEADLESS)."""
    master = 1.0
    def update(self, *a): pass
    def hold(self): pass
    def shutdown(self): pass
