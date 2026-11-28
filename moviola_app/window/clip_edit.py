"""Finestra principal: edició de clips (dividir, eliminar, copiar, fades, silencis, marca d'aigua)."""
from __future__ import annotations

import copy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QHBoxLayout, QInputDialog, QLineEdit, QMenu, QPushButton,
)

from ..core.clip_model import WM_POS, dur, end, is_video, new_id
from ..core.config import NV, TRACKS
from ..core.media_tools import find_silences


class ClipEditMixin:
    """Finestra principal: edició de clips (dividir, eliminar, copiar, fades, silencis, marca d'aigua)."""

    def split(self) -> None:
        t, e = self.t, 1 / self.fps
        cands = [c for c in (self.sel or self.clips)
                 if c["s"] + e < t < end(c) - e and not self.tstate[c["tr"]]["lock"] and not self.tstate[c["tr"]]["off"]]
        if not cands:
            self.say("Col·loca el cap de lectura dins d'un clip."); return
        self.push_undo()
        new = []
        for c in cands:
            n = dict(c)
            n["id"] = new_id()
            cut = c["i"] + (t - c["s"]) * c["speed"]
            n["i"], n["s"], n["fi"] = cut, t, 0.0
            c["o"], c["fo"] = cut, 0.0
            self.clips.append(n); new.append(n)
        self.sel = new
        self.after_edit()

    def rem(self) -> None:
        gone = self.unlocked_sel()
        if not gone:
            return
        self.push_undo()
        self.clips = [c for c in self.clips if not any(c is o for o in gone)]
        self.sel = []
        self.after_edit()

    def ripple_rem(self) -> None:
        gone = self.unlocked_sel()
        if not gone:
            return
        self.push_undo()
        spans = [(c["tr"], c["s"], end(c)) for c in gone]
        self.clips = [c for c in self.clips if not any(c is o for o in gone)]
        for c in self.clips:
            c["s"] = max(0.0, c["s"] - sum(b - a for tr, a, b in spans if tr == c["tr"] and b <= c["s"] + 1e-6))
        self.sel = []
        self.after_edit()

    def copy(self) -> None:
        self.clipboard = copy.deepcopy(self.sel)
        if self.sel:
            self.say(f"{len(self.sel)} clip(s) copiat(s)")

    def cut(self) -> None:
        self.copy(); self.rem()

    def paste(self) -> None:
        if not self.clipboard:
            return
        base = min(c["s"] for c in self.clipboard)
        self.push_undo()
        new = []
        for c in self.clipboard:
            n = copy.deepcopy(c)
            n["id"], n["s"] = new_id(), self.t + (c["s"] - base)
            if not self.tstate[n["tr"]]["lock"]:
                self.clips.append(n); new.append(n)
        self.sel = new
        self.after_edit()

    def duplicate(self) -> None:
        if not self.sel:
            return
        off = max(end(c) for c in self.sel) - min(c["s"] for c in self.sel)
        self.push_undo()
        new = []
        for c in self.unlocked_sel():
            n = copy.deepcopy(c)
            n["id"], n["s"] = new_id(), c["s"] + off
            self.clips.append(n); new.append(n)
        self.sel = new
        self.after_edit()

    def detach_audio(self) -> None:
        vids = [c for c in self.unlocked_sel() if is_video(c) and c["au"] and self.media.get(c["path"], {}).get("audio", True)]
        if not vids:
            self.say("Selecciona un clip de vídeo amb àudio."); return
        self.push_undo()
        new = []
        for c in vids:
            n = dict(c)
            n["id"], n["text"] = new_id(), ""
            n["tr"] = next((t for t in range(NV, len(TRACKS)) if not any(o["tr"] == t and o["s"] < end(c) and end(o) > c["s"] for o in self.clips)), NV)
            c["au"] = False
            self.clips.append(n); new.append(n)
        self.sel = new
        self.after_edit(); self.say("Àudio separat a la pista d'àudio.")

    def quick_fades(self) -> None:
        targets = self.unlocked_sel()
        if not targets:
            self.say("Selecciona clips."); return
        self.push_undo()
        for c in targets:
            c["fi"] = c["fo"] = min(0.5, dur(c) / 3)
        self.after_edit(); self.say(f"Fades afegits a {len(targets)} clip(s).")

    def crossfade(self) -> None:
        """Superposa cada clip seleccionat amb el següent de la mateixa pista (fusió) i el fa entrar amb un fade."""
        base = sorted(self.unlocked_sel(), key=lambda c: (c["tr"], c["s"]))
        if not base:
            self.say("Selecciona un clip que tingui un altre just a continuació."); return
        d, ok = QInputDialog.getDouble(self, "Fusió entre clips", "Durada (s)", 0.5, 0.1, 5.0, 1)
        if not ok:
            return
        pairs = []
        for a in base:
            nxt = [b for b in self.clips if b["tr"] == a["tr"] and b is not a and abs(b["s"] - end(a)) < 0.05]
            if nxt:
                pairs.append((a, nxt[0]))
        if not pairs:
            self.say("No hi ha cap clip enganxat just a continuació."); return
        self.push_undo()
        for a, b in pairs:
            dd = min(d, dur(a) * .9, dur(b) * .9)
            old = b["s"]
            for o in self.clips:                                      # b i tot el que el segueix a la pista s'avança dd
                if o["tr"] == b["tr"] and o["s"] >= old - 1e-6:
                    o["s"] = max(0.0, o["s"] - dd)
            b["fi"] = dd
            if not is_video(a):
                a["fo"] = dd                                          # àudio: fusió creuada; vídeo: b entra sobre a
        self.after_edit(); self.say(f"{len(pairs)} fusió(ns) creada(es).")

    def watermark_dlg(self) -> None:
        d = QDialog(self); d.setWindowTitle("Marca d'aigua"); w = dict(self.wm)
        form = QFormLayout(d); form.setContentsMargins(20, 18, 20, 16); form.setVerticalSpacing(10)
        on = QCheckBox("Activa la marca d'aigua a l'exportació"); on.setChecked(bool(w["on"]))
        path = QLineEdit(w["path"]); path.setPlaceholderText("Imatge PNG / JPG (millor amb fons transparent)")
        pick = QPushButton("Tria…")
        pick.clicked.connect(lambda: path.setText(QFileDialog.getOpenFileName(d, "Tria la imatge", self.last_dir(), "Imatges (*.png *.jpg *.jpeg *.webp)")[0] or path.text()))
        row = QHBoxLayout(); row.addWidget(path, 1); row.addWidget(pick)
        pos = QComboBox(); pos.addItems(list(WM_POS)); pos.setCurrentText(next((k for k, v in WM_POS.items() if v == w["pos"]), "Baix dreta"))
        size, op = QDoubleSpinBox(), QDoubleSpinBox()
        size.setRange(3, 60); size.setValue(w["size"]); size.setSuffix(" % de l'ample"); size.setDecimals(0)
        op.setRange(.1, 1); op.setSingleStep(.1); op.setValue(w["op"])
        form.addRow(on); form.addRow("Imatge", row); form.addRow("Posició", pos); form.addRow("Mida", size); form.addRow("Opacitat", op)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); form.addRow(bb)
        if d.exec():
            self.wm = dict(on=on.isChecked() and bool(path.text().strip()), path=path.text().strip(), pos=WM_POS[pos.currentText()],
                           size=size.value(), op=op.value())
            self.mark(); self.set_t(self.t, True); self.say("Marca d'aigua " + ("activada." if self.wm["on"] else "desactivada."))

    def close_gaps(self) -> None:
        """Arrossega cap a l'esquerra els clips de cada pista per tancar els buits entre ells."""
        tracks = sorted({c["tr"] for c in (self.sel or self.clips) if not self.tstate[c["tr"]]["lock"]})
        moves = []
        for tr in tracks:
            row = sorted((c for c in self.clips if c["tr"] == tr), key=lambda c: c["s"])
            pos = row[0]["s"] if row else 0.0
            for c in row:
                if c["s"] > pos + 1e-3:
                    moves.append((c, pos))
                    pos += dur(c)
                else:
                    pos = max(pos, end(c))
        if not moves:
            self.say("No hi ha buits per tancar."); return
        self.push_undo()
        for c, s in moves:
            c["s"] = s
        self.after_edit(); self.say(f"{len(moves)} buit(s) tancat(s).")

    def trim_playhead(self, side: str) -> None:
        """Ripple trim: treu el tros del clip fins al cap de lectura (side='in') o des d'ell (side='out') i tanca el buit."""
        t, e = self.t, 1 / self.fps
        cands = [c for c in (self.sel or self.clips)
                 if c["s"] + e < t < end(c) - e and not self.tstate[c["tr"]]["lock"] and not self.tstate[c["tr"]]["off"]]
        if not cands:
            self.say("Col·loca el cap de lectura dins d'un clip."); return
        self.push_undo()
        for c in cands:
            old_end, cut = end(c), c["i"] + (t - c["s"]) * c["speed"]
            if side == "in":
                gap, c["i"], c["fi"] = t - c["s"], cut, 0.0
            else:
                gap, c["o"], c["fo"] = old_end - t, cut, 0.0
            for o in self.clips:
                if o is not c and o["tr"] == c["tr"] and o["s"] >= old_end - 1e-6:
                    o["s"] = max(0.0, o["s"] - gap)
        self.after_edit(); self.say("Clip retallat i buit tancat.")

    def ripple_cut(self, a: float, b: float, tracks: set) -> None:
        """Elimina l'interval [a, b) de la línia de temps a les pistes indicades i desplaça la resta cap a l'esquerra."""
        gap, out, eps = b - a, [], 1e-6
        for c in self.clips:
            s, e = c["s"], end(c)
            if c["tr"] not in tracks or e <= a + eps:
                out.append(c)
            elif s >= b - eps:
                c["s"] = s - gap; out.append(c)
            elif s >= a - eps and e <= b + eps:
                continue                                              # queda dins l'interval: desapareix
            elif s < a - eps and e > b + eps:                         # conté l'interval: es parteix en dos
                r = dict(c); r["id"] = new_id()
                r["i"], r["s"], r["fi"] = c["i"] + (b - s) * c["speed"], a, 0.0
                c["o"], c["fo"] = c["i"] + (a - s) * c["speed"], 0.0
                out += [c, r]
            elif s < a - eps:                                         # només la cua cau dins
                c["o"], c["fo"] = c["i"] + (a - s) * c["speed"], 0.0; out.append(c)
            else:                                                     # només el cap cau dins
                c["i"], c["s"], c["fi"] = c["i"] + (b - s) * c["speed"], a, 0.0; out.append(c)
        self.clips = [c for c in out if dur(c) > 0.02]
        self.sel = [c for c in self.sel if any(c is o for o in self.clips)]

    def remove_silences(self) -> None:
        targets = sorted((c for c in self.unlocked_sel() if c["au"] and self.media.get(c["path"], {}).get("audio", True)
                          and c["path"] not in self.offline), key=lambda c: c["s"])
        if not targets:
            self.say("Selecciona clips amb àudio."); return
        d = QDialog(self); d.setWindowTitle("Elimina els silencis")
        form = QFormLayout(d); form.setContentsMargins(20, 18, 20, 16); form.setVerticalSpacing(10)
        thr, mn, pad = QDoubleSpinBox(), QDoubleSpinBox(), QDoubleSpinBox()
        thr.setRange(-70, -10); thr.setValue(-35); thr.setSuffix(" dB")
        mn.setRange(.1, 5); mn.setValue(.5); mn.setSingleStep(.1); mn.setSuffix(" s")
        pad.setRange(0, .5); pad.setValue(.1); pad.setSingleStep(.05); pad.setSuffix(" s")
        sync = QCheckBox("Talla també la resta de pistes (manté la sincronia)"); sync.setChecked(True)
        form.addRow("Llindar de silenci", thr); form.addRow("Silenci mínim", mn); form.addRow("Marge que es conserva", pad); form.addRow("", sync)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); form.addRow(bb)
        if not d.exec():
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            sil = {}
            for c in targets:                                         # silencis de cada clip en temps de la línia de temps
                m = max(0.0, pad.value())
                sil[c["id"]] = [(c["s"] + (a + m) / c["speed"], c["s"] + (b - m) / c["speed"])
                                for a, b in find_silences(c, thr.value(), mn.value()) if (b - a - 2 * m) / c["speed"] >= .05]
        finally:
            QApplication.restoreOverrideCursor()
        # un instant és "silenci" només si TOTS els clips seleccionats que hi sonen estan en silenci
        cuts = sorted({p for c in targets for p in (c["s"], end(c)) + tuple(v for r in sil[c["id"]] for v in r)})
        ranges = []
        for p, q in zip(cuts, cuts[1:]):
            cover = [c for c in targets if c["s"] <= p + 1e-6 and end(c) >= q - 1e-6]
            if cover and all(any(a <= p + 1e-6 and q <= b + 1e-6 for a, b in sil[c["id"]]) for c in cover):
                if ranges and abs(ranges[-1][1] - p) < 1e-6:
                    ranges[-1][1] = q
                else:
                    ranges.append([p, q])
        if not ranges:
            self.say("No s'ha trobat cap silenci amb aquests paràmetres."); return
        tracks = {c["tr"] for c in self.clips if not self.tstate[c["tr"]]["lock"]} if sync.isChecked() else {c["tr"] for c in targets}
        self.push_undo()
        for a, b in reversed(ranges):
            self.ripple_cut(a, b, tracks)
        self.after_edit(); self.tlw.zoom_fit()
        self.say(f"{len(ranges)} silenci(s) eliminat(s): {sum(b - a for a, b in ranges):.1f} s menys.")

    def context_menu(self, gpos) -> None:
        m = QMenu(self)
        has = bool(self.sel)
        for txt, fn, enabled in (("Divideix al cap de lectura", self.split, True), ("Separa l'àudio", self.detach_audio, has),
                                 ("Elimina els silencis…", self.remove_silences, has),
                                 ("Retalla l'inici fins al cap de lectura", lambda: self.trim_playhead("in"), has),
                                 ("Retalla el final des del cap de lectura", lambda: self.trim_playhead("out"), has), (None, None, None),
                                 ("Copia", self.copy, has), ("Retalla", self.cut, has), ("Enganxa", self.paste, bool(self.clipboard)),
                                 ("Duplica", self.duplicate, has), (None, None, None), ("Restableix les propietats", self.reset_props, has),
                                 (None, None, None), ("Elimina", self.rem, has), ("Elimina i tanca el buit", self.ripple_rem, has)):
            if txt is None:
                m.addSeparator()
            else:
                a = m.addAction(txt); a.setEnabled(enabled); a.triggered.connect(lambda _=False, fn=fn: fn())
        m.exec(gpos)
