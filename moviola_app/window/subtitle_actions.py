"""Finestra principal: importar, generar i exportar subtítols."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox, QProgressDialog

from ..core.clip_model import end, is_video, new_clip
from ..core.config import APP, NV
from ..core.presets import TEXT_STYLES, TITLE_DUR
from ..core.subtitle_files import cues_to_text, fit_cues, parse_srt, srt_text
from ..core.text_tools import text_transform
from ..subtitles.dialogs import SubExportDialog, SubImportDialog, SubtitleDialog
from ..subtitles.workers import PipWorker, SUB_STYLE_DEFAULT, whisper_available


class SubtitleActionsMixin:
    """Finestra principal: importar, generar i exportar subtítols."""

    def import_srt(self) -> None:
        f = QFileDialog.getOpenFileName(self, "Importa subtítols", self.last_dir(), "Subtítols (*.srt *.vtt);;Tots els fitxers (*)")[0]
        if not f:
            return
        self.remember_dir(f)
        try:
            raw = Path(f).read_bytes()
        except OSError as ex:
            QMessageBox.critical(self, APP, f"No s'ha pogut llegir el fitxer:\n{ex}"); return
        encs = (("utf-16",) if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ()) + ("utf-8-sig", "cp1252", "latin-1")
        text = ""
        for enc in encs:
            try:
                text = raw.decode(enc); break
            except UnicodeDecodeError:
                continue
        subs = parse_srt(text)
        if not subs:
            self.say("No s'ha trobat cap subtítol vàlid en aquest fitxer."); return
        dlg = SubImportDialog(self, subs, self.t, any(c.get("sub") for c in self.clips), self.settings)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        d = dlg.shift
        self.place_subs([(a + d, z + d, txt) for a, z, txt in subs], dlg.style.currentText(), "importat(s)", replace=dlg.replace_old.isChecked(), trim=dlg.trim.isChecked())

    def place_subs(self, subs: list, style: str = SUB_STYLE_DEFAULT, verb: str = "importat(s)", replace: bool = False, trim: bool = False) -> None:
        """Crea un clip de text (etiquetat com a subtítol) per cada (inici, final, text) a la pista de vídeo més alta amb el forat lliure.
        replace: abans treu els subtítols anteriors de l'interval · trim: retalla els solapaments perquè hi càpiguen a una sola pista."""
        card = self.register_card()
        if card is None:
            self.say("No s'ha pogut preparar el suport dels textos (revisa que FFmpeg funcioni)."); return
        free = [i for i in range(NV) if not self.tstate[i]["lock"]]
        if not free:
            self.say("Totes les pistes de vídeo estan bloquejades."); return
        subs = fit_cues(subs) if trim else sorted(subs, key=lambda x: x[0])
        old_ids = set()
        if replace and subs:
            a0, z1 = min(x[0] for x in subs), max(x[1] for x in subs)
            old_ids = {c["id"] for c in self.clips if c.get("sub") and c["tr"] in free and c["s"] < z1 and end(c) > a0}
        occupied = [c for c in self.clips if c["id"] not in old_ids]
        self.push_undo()
        new, skipped = [], 0
        st = TEXT_STYLES.get(style, TEXT_STYLES[SUB_STYLE_DEFAULT])
        for a, z, txt in subs:
            a = max(0.0, a); z = min(z, a + TITLE_DUR)
            if z - a < 0.05:
                skipped += 1; continue
            tr = next((i for i in free if not any(c["tr"] == i and c["s"] < z - 1e-3 and end(c) > a + 1e-3 for c in occupied)), None)
            if tr is None:                                                  # subtítols que se solapen més del que caben a les pistes lliures
                skipped += 1; continue
            c = new_clip(card, self.media[card], tr, a, name="Text", text=txt, ttl=True, au=False, sub=True, o=z - a, **st)
            occupied.append(c); new.append(c)
        if not new:
            self.undo.pop(); self.say("Cap subtítol cabia a les pistes de vídeo lliures."); return
        self.clips = [c for c in self.clips if c["id"] not in old_ids] + new
        self.sel = new
        self.after_edit()
        self.say(f"{len(new)} subtítol(s) {verb}" + (f" · {len(old_ids)} substituït(s)" if old_ids else "")
                 + (f" · {skipped} descartat(s) per solapament." if skipped else "."))

    def delete_subs(self) -> None:
        """Treu tots els subtítols generats o importats (els textos escrits a mà no es toquen)."""
        gone = [c for c in self.clips if c.get("sub") and not self.tstate[c["tr"]]["lock"]]
        if not gone:
            self.say("No hi ha subtítols generats ni importats."); return
        self.push_undo()
        ids = {c["id"] for c in gone}
        self.clips = [c for c in self.clips if c["id"] not in ids]
        self.sel = [c for c in self.sel if c["id"] not in ids]
        self.after_edit()
        self.say(f"{len(gone)} subtítol(s) eliminat(s).")

    def auto_subtitles(self) -> None:
        """Transcriu l'àudio dels clips seleccionats (o de tots) i en fa clips de text sincronitzats."""
        pool = self.sel or self.clips
        cands = sorted((c for c in pool if not c.get("ttl") and not c.get("img") and c["au"]
                        and self.media.get(c["path"], {}).get("audio", True)), key=lambda c: (c["s"], c["tr"]))
        if not cands:
            self.say("No hi ha cap clip amb àudio per transcriure" + (" a la selecció." if self.sel else ".")); return
        if self.register_card() is None:
            self.say("No s'ha pogut preparar el suport dels textos (revisa que FFmpeg funcioni)."); return
        if not any(not self.tstate[i]["lock"] for i in range(NV)):
            self.say("Totes les pistes de vídeo estan bloquejades."); return
        if not whisper_available():
            self.install_whisper(self.auto_subtitles); return
        jobs = [dict(path=c["path"], name=c["name"], i=c["i"], span=c["o"] - c["i"], s=c["s"], speed=c["speed"]) for c in cands]
        spans = [(c["s"], end(c)) for c in cands]
        existing = any(c.get("sub") and any(c["s"] < z and end(c) > a for a, z in spans) for c in self.clips)
        dlg = SubtitleDialog(self, jobs, self.settings, existing)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        if not dlg.subs:
            self.say("No s'ha detectat parla a l'àudio."); return
        self.place_subs(dlg.subs, dlg.style_name, "generat(s)", replace=dlg.replace_old.isChecked(), trim=True)

    def install_whisper(self, then) -> None:
        """Instal·la faster-whisper (pip) amb permís de l'usuari i continua amb `then` si ha anat bé."""
        cmd = "pip install faster-whisper"
        if getattr(sys, "frozen", False):
            QMessageBox.information(self, APP, f"Aquesta versió empaquetada no pot instal·lar paquets.\nInstal·la «faster-whisper» a Python amb:\n\n{cmd}"); return
        ask = QMessageBox.question(self, APP, "Els subtítols automàtics necessiten el paquet «faster-whisper» (reconeixement de veu que "
                                              "s'executa al teu ordinador).\n\nVols instal·lar-lo ara? Cal connexió a internet.")
        if ask != QMessageBox.StandardButton.Yes:
            return
        dlg = QProgressDialog("Instal·lant faster-whisper…", "", 0, 0, self)
        dlg.setWindowTitle(APP); dlg.setCancelButton(None); dlg.setMinimumDuration(0); dlg.setWindowModality(Qt.WindowModality.WindowModal)
        w = PipWorker(self)

        def done(ok: bool, log: str) -> None:
            dlg.close(); importlib.invalidate_caches()
            if ok and whisper_available():
                then()
            else:
                QMessageBox.critical(self, APP, f"No s'ha pogut instal·lar. Prova-ho a mà amb:\n\n{cmd}\n\n{log}")
        w.done.connect(done); w.finished.connect(w.deleteLater)
        self._pip = w
        w.start(); dlg.show()

    def sub_cues(self, scope: str, use_range: bool, apply_case: bool, trim: bool) -> list:
        """(inici, final, text) dels clips de text segons l'abast triat; opcionalment només el rang I–O (començant a 0)."""
        items = [c for c in self.clips if is_video(c) and c["text"].strip() and not self.tstate[c["tr"]]["off"]]
        if scope == "subs":
            items = [c for c in items if c.get("sub")]
        elif scope == "sel":
            ids = {c["id"] for c in self.sel}
            items = [c for c in items if c["id"] in ids]
        r0, r1 = (self.rng[0], self.rng[1]) if use_range and self.range_valid() else (None, None)
        cues = []
        for c in items:
            a, z = c["s"], end(c)
            if r0 is not None:
                a, z = max(a, r0) - r0, min(z, r1) - r0
                if z - a < 0.05:
                    continue
            txt = srt_text(c)
            cues.append((a, z, text_transform(txt, c.get("tcase", "")) if apply_case else txt))
        return fit_cues(cues) if trim else sorted(cues, key=lambda x: x[0])

    def export_srt(self) -> None:
        vis = [c for c in self.clips if is_video(c) and c["text"].strip() and not self.tstate[c["tr"]]["off"]]
        if not vis:
            self.say("No hi ha cap clip amb text per exportar."); return
        sel_ids = {c["id"] for c in self.sel}
        counts = dict(all=len(vis), subs=sum(1 for c in vis if c.get("sub")), sel=sum(1 for c in vis if c["id"] in sel_ids))
        dlg = SubExportDialog(self, counts, self.range_valid(), self.settings)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        fmt = dlg.fmt.currentData()
        cues = self.sub_cues(dlg.scope.currentData(), dlg.use_rng.isChecked(), dlg.case.isChecked(), dlg.trim.isChecked())
        if not cues:
            self.say("No hi ha cap subtítol dins d'aquest abast."); return
        base = Path(self.path).with_suffix("." + fmt) if self.path else Path(self.last_dir()) / f"Subtitols.{fmt}"
        filt = "SubRip (*.srt)" if fmt == "srt" else "WebVTT (*.vtt)"
        out = QFileDialog.getSaveFileName(self, "Desa els subtítols", str(base), filt)[0]
        if not out:
            return
        if not out.lower().endswith("." + fmt):
            out += "." + fmt
        try:
            Path(out).write_text(cues_to_text(cues, fmt), encoding="utf-8-sig" if dlg.bom.isChecked() else "utf-8")
        except OSError as ex:
            QMessageBox.critical(self, APP, f"No s'ha pogut desar el fitxer:\n{ex}"); return
        self.remember_dir(out); self.say(f"{len(cues)} subtítol(s) exportat(s) a {Path(out).name}.")
