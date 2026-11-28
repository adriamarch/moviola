"""Finestra principal: importar mitjans, llista de mitjans i afegir clips / títols."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtCore import QPointF, QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QFileDialog, QListWidgetItem, QMenu

from ..core.clip_model import end, new_clip, short_t
from ..core.config import MEDIA_EXT, NV, TH, TRACKS
from ..core.media_tools import probe
from ..core.presets import TEXT_STYLES
from ..core.text_tools import title_card
from ..ui.media_pool import MediaJob


class MediaImportMixin:
    """Finestra principal: importar mitjans, llista de mitjans i afegir clips / títols."""

    def register_card(self) -> str | None:
        """Dóna d'alta (sense mostrar-lo a la llista de mitjans) el suport dels clips de text."""
        card = title_card()
        if card is None:
            return None
        if not self.media.get(card, {}).get("ready"):
            info = probe(card)
            if info["dur"] <= 0:
                return None
            info.update(ready=True, thumb=None, thumb_s=None, peaks=None)
            self.media[card] = info
        return card

    def add_title(self, tx: float = 0.0, ty: float = 0.0, style: str | None = None) -> None:
        """Clip de text nou al cap de lectura, a la pista de vídeo més alta que tingui el forat lliure."""
        card = self.register_card()
        if card is None:
            self.say("No s'ha pogut preparar el suport dels textos (revisa que FFmpeg funcioni)."); return
        t, length = self.t, 4.0
        free = [i for i in range(NV) if not self.tstate[i]["lock"]]
        if not free:
            self.say("Totes les pistes de vídeo estan bloquejades."); return
        tr = next((i for i in free if not any(c["tr"] == i and c["s"] < t + length and end(c) > t for c in self.clips)), free[0])
        self.push_undo()
        kw = dict(name="Text", text="Text", tsize=90, tpos="center", tx=tx, ty=ty, ttl=True, au=False, o=length)
        if style in TEXT_STYLES:                                      # text nou ja amb un dels estils; si s'ha fet clic al visor, es respecta la posició
            kw.update(TEXT_STYLES[style])
            if tx or ty:
                kw.update(tx=tx, ty=ty)
        c = new_clip(card, self.media[card], tr, t, **kw)
        self.clips.append(c); self.sel = [c]
        self.after_edit()
        self.tx.setFocus(); self.tx.selectAll()
        self.say("Text afegit: escriu-lo a l'inspector i arrossega'l pel visor.")

    def apply_filter(self, *_) -> None:
        q = self.filter.text().strip().lower()
        for p, it in self.items.items():
            it.setHidden(bool(q) and q not in Path(p).name.lower())

    def imp(self) -> None:
        files = QFileDialog.getOpenFileNames(self, "Importa mitjans", self.last_dir(), f"Mitjans ({MEDIA_EXT});;Tots els fitxers (*)")[0]
        if files:
            self.remember_dir(files[0])
        self.import_files(files)

    def import_files(self, files: list) -> None:
        for p in files:
            p = str(Path(p))
            if p in self.media or not os.path.isfile(p):
                continue
            self.media[p] = {"ready": False}
            it = QListWidgetItem(Path(p).name + "\nCarregant…")
            it.setData(Qt.ItemDataRole.UserRole, p); it.setToolTip(p)
            self.pool.addItem(it); self.items[p] = it
            self.jobs_total += 1
            self.threads.start(MediaJob(p, self.sig))
        self.apply_filter(); self.prog_update(); self.refresh_status()

    def prog_update(self) -> None:
        if self.jobs_done >= self.jobs_total:
            self.sprog.hide(); self.jobs_total = self.jobs_done = 0
        else:
            self.sprog.setRange(0, self.jobs_total); self.sprog.setValue(self.jobs_done)
            self.sprog.setFormat(f"Important {self.jobs_done}/{self.jobs_total}…"); self.sprog.show()

    def media_ready(self, p: str, info: dict) -> None:
        self.jobs_done += 1
        it = self.items.get(p)
        if p not in self.media or it is None:
            self.prog_update(); return
        if info.get("dur", 0) <= 0:
            self.pool.takeItem(self.pool.row(it)); self.items.pop(p); self.media.pop(p)
            self.say(f"No s'ha pogut llegir «{Path(p).name}».")
            logging.warning("Fitxer il·legible: %s %s", p, info.get("error", ""))
        else:
            info["ready"] = True
            pm = QPixmap()
            if info.get("thumb"):
                pm.loadFromData(info["thumb"])
            if pm.isNull():                                   # àudio: icona de color en lloc de miniatura
                pm = QPixmap(260, 148); pm.fill(QColor("#1f6f54"))
                q = QPainter(pm); q.setRenderHint(QPainter.RenderHint.Antialiasing); q.setPen(QPen(QColor("#a7f3d0"), 3))
                for i in range(-9, 10):
                    h = 8 + 38 * abs(((i * 7919) % 17) / 17)
                    q.drawLine(QPointF(130 + i * 9, 74 - h), QPointF(130 + i * 9, 74 + h))
                q.end(); info["thumb_s"] = None
            else:
                info["thumb_s"] = pm.scaledToHeight(TH - 10, Qt.TransformationMode.SmoothTransformation) if info["video"] else None
            self.media[p] = info
            it.setIcon(QIcon(pm)); it.setText(f"{Path(p).name}\n{'Foto' if info.get('image') else short_t(info['dur'])}")
        self.prog_update(); self.tlw.refresh()

    def pool_menu(self, pos) -> None:
        it = self.pool.itemAt(pos)
        if not it:
            return
        p = it.data(Qt.ItemDataRole.UserRole)
        m = QMenu(self)
        a1 = m.addAction("Afegeix a la línia de temps")
        a2 = m.addAction("Elimina dels mitjans"); a2.setEnabled(not any(c["path"] == p for c in self.clips))
        a3 = m.addAction("Mostra a la carpeta")
        r = m.exec(self.pool.mapToGlobal(pos))
        if r is a1:
            self.add_clip(p)
        elif r is a2:
            self.pool.takeItem(self.pool.row(it)); self.items.pop(p, None); self.media.pop(p, None); self.refresh_status()
        elif r is a3:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(p).parent)))

    def add_clip(self, p: str, t: float | None = None, tr: int | None = None) -> None:
        info = self.media.get(p)
        if not info or not info.get("ready"):
            self.say("El fitxer encara s'està carregant…"); return
        default = 2 if info["video"] else NV
        if tr is None:
            tr = default
        else:
            tr = max(0, min(len(TRACKS) - 1, tr))
            if tr < NV and not info["video"]:
                tr = NV
            elif tr >= NV and not info["audio"]:
                tr = default
        if self.tstate[tr]["lock"]:
            self.say(f"La pista {TRACKS[tr]} està bloquejada."); return
        if t is None:
            t = max([end(c) for c in self.clips if c["tr"] == tr] or [0.0])
        self.push_undo()
        c = new_clip(p, info, tr, t)
        self.clips.append(c); self.sel = [c]
        self.after_edit()
