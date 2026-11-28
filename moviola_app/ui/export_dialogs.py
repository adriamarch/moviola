"""Diàlegs d'exportació: opcions i progrés."""
from __future__ import annotations

import logging
import shutil
import time
from pathlib import Path

from PySide6.QtCore import QProcess, QSettings, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton,
    QVBoxLayout,
)

from ..core.clip_model import short_t
from ..core.config import FF, LOG_FILE
from ..core.export_formats import CODECS, FPS, PRESETS, QUAL, RES
from .theme import C


class ExportOptions(QDialog):
    """Opcions d'exportació amb valors predefinits i un resum del resultat."""

    def __init__(self, parent, fps: int, res: str, total: float, settings: QSettings, rng_len: float | None = None):
        super().__init__(parent)
        self.setWindowTitle("Exporta")
        self.setMinimumWidth(440)
        self.total, self.rng_len = total, rng_len
        form = QFormLayout()
        form.setHorizontalSpacing(16); form.setVerticalSpacing(10)
        self.preset = QComboBox(); self.preset.addItems(list(PRESETS))
        self.cb = {}
        for label, values, current in (("Resolució", RES, res), ("Fotogrames/s", FPS, str(fps)),
                                       ("Còdec", CODECS, settings.value("export/codec", "H.264 (MP4)")),
                                       ("Qualitat", QUAL, settings.value("export/quality", "Alta"))):
            box = QComboBox(); box.addItems(list(values))
            if current in values:
                box.setCurrentText(current)
            box.currentTextChanged.connect(self._custom)
            self.cb[label] = box
        self.loud = QCheckBox("Normalitza el volum (−14 LUFS)")
        self.loud.setChecked(settings.value("export/loud", False, type=bool))
        self.loud.toggled.connect(self._custom)
        self.use_rng = QCheckBox("Exporta només el rang marcat (I – O)")
        self.use_rng.setChecked(bool(rng_len)); self.use_rng.setEnabled(bool(rng_len)); self.use_rng.toggled.connect(self._update)
        self.summary = QLabel(); self.summary.setObjectName("muted"); self.summary.setWordWrap(True)
        form.addRow("Valors predefinits", self.preset)
        for label, box in self.cb.items():
            form.addRow(label, box)
        form.addRow("", self.loud)
        form.addRow("", self.use_rng)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        ok = buttons.addButton("Exporta…", QDialogButtonBox.ButtonRole.AcceptRole); ok.setObjectName("primary"); ok.setDefault(True)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(12)
        lay.addLayout(form); lay.addWidget(self.summary); lay.addWidget(buttons)
        self.preset.currentTextChanged.connect(self._apply_preset)
        for box in self.cb.values():
            box.currentTextChanged.connect(self._update)
        self._update()

    def _apply_preset(self, name: str) -> None:
        p = PRESETS.get(name)
        if not p:
            return
        res, codec, qual, loud = p
        for box, val in ((self.cb["Resolució"], res), (self.cb["Còdec"], codec), (self.cb["Qualitat"], qual)):
            box.blockSignals(True); box.setCurrentText(val); box.blockSignals(False)
        self.loud.blockSignals(True); self.loud.setChecked(loud); self.loud.blockSignals(False)
        self._update()

    def _custom(self, *_) -> None:
        if self.preset.currentText() != "Personalitzat" and not self.signalsBlocked():
            self.preset.blockSignals(True); self.preset.setCurrentText("Personalitzat"); self.preset.blockSignals(False)

    def _update(self, *_) -> None:
        codec = self.cb["Còdec"].currentText()
        audio_only = CODECS[codec][0] is None
        for key in ("Resolució", "Fotogrames/s", "Qualitat"):
            self.cb[key].setEnabled(not audio_only and not (key == "Qualitat" and "ProRes" in codec))
        w, h = RES[self.cb["Resolució"].currentText()]
        what = "Només àudio" if audio_only else f"{w}×{h} · {self.cb['Fotogrames/s'].currentText()} fps"
        length = self.rng_len if (self.rng_len and self.use_rng.isChecked()) else self.total
        self.summary.setText(f"Durada {short_t(length)} · {what} · {codec}")

    def values(self) -> dict:
        return dict(res=self.cb["Resolució"].currentText(), fps=int(self.cb["Fotogrames/s"].currentText()),
                    codec=self.cb["Còdec"].currentText(), quality=self.cb["Qualitat"].currentText(), loud=self.loud.isChecked(),
                    use_range=self.use_rng.isEnabled() and self.use_rng.isChecked())

    def remember(self, settings: QSettings) -> None:
        v = self.values()
        settings.setValue("export/codec", v["codec"]); settings.setValue("export/quality", v["quality"]); settings.setValue("export/loud", v["loud"])


class ExportDialog(QDialog):
    """Executa FFmpeg amb barra de progrés, temps restant, cancel·lació i registre d'errors."""

    def __init__(self, parent, args: list, total: float, out: str, tmp: str, warns: list):
        super().__init__(parent)
        self.setWindowTitle("Exportant…")
        self.setMinimumWidth(520)
        self.out, self.total, self.tmp = out, max(total, .01), tmp
        self.cancelled = self.finished_ = False
        self.buf, self.err, self.speed, self.t0 = "", b"", "", time.time()
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(10)
        self.lbl = QLabel(f"Exportant a {Path(out).name}"); self.lbl.setWordWrap(True)
        self.bar = QProgressBar(); self.bar.setRange(0, 1000); self.bar.setTextVisible(False)
        self.info = QLabel("Preparant…"); self.info.setObjectName("muted"); self.info.setWordWrap(True)
        lay.addWidget(self.lbl); lay.addWidget(self.bar); lay.addWidget(self.info)
        if warns:
            w = QLabel("\n".join("Avís: " + x for x in warns)); w.setStyleSheet(f"color:{C['warn']}"); w.setWordWrap(True); lay.addWidget(w)
        row = QHBoxLayout(); row.addStretch()
        self.bc, self.bo, self.bx = QPushButton("Cancel·la"), QPushButton("Mostra a la carpeta"), QPushButton("Tanca")
        self.bo.hide(); self.bx.hide()
        for b in (self.bo, self.bx, self.bc):
            row.addWidget(b)
        lay.addLayout(row)
        self.bc.clicked.connect(self.cancel); self.bx.clicked.connect(self.accept)
        self.bo.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(out).parent))))
        self.pr = QProcess(self)
        self.pr.setWorkingDirectory(tmp)
        self.pr.readyReadStandardOutput.connect(self._read_progress)
        self.pr.readyReadStandardError.connect(self._read_error)
        self.pr.finished.connect(self._finished)
        self.pr.errorOccurred.connect(self._failed)
        logging.info("Exportació → %s", out)
        self.pr.start(FF, args)

    def _read_error(self) -> None:
        self.err = (self.err + bytes(self.pr.readAllStandardError()))[-8000:]

    def _read_progress(self) -> None:
        self.buf += bytes(self.pr.readAllStandardOutput()).decode(errors="ignore")
        *lines, self.buf = self.buf.split("\n")
        sec = None
        for ln in lines:
            if ln.startswith("out_time_us="):
                try: sec = int(ln[12:]) / 1e6
                except ValueError: pass
            elif ln.startswith("speed="):
                self.speed = ln[6:].strip()
        if sec is not None:
            f = max(0.0, min(.999, sec / self.total))
            elapsed = time.time() - self.t0
            self.bar.setValue(int(f * 1000))
            eta = f" · queden ~{short_t(elapsed * (1 - f) / f)}" if f > .02 and elapsed > 2 else ""
            speed = f" · velocitat {self.speed}" if self.speed and self.speed != "N/A" else ""
            self.info.setText(f"{f * 100:.0f}% · {short_t(sec)} / {short_t(self.total)}{speed}{eta}")

    def cancel(self) -> None:
        if self.pr.state() != QProcess.ProcessState.NotRunning:
            self.cancelled = True
            self.pr.kill()
        else:
            self.accept()

    def reject(self) -> None:
        if self.pr.state() != QProcess.ProcessState.NotRunning:
            self.cancel()
        else:
            super().reject()

    def _failed(self, err) -> None:
        if err == QProcess.ProcessError.FailedToStart:
            self.err = b"No s'ha pogut iniciar FFmpeg."
            self._finished(-1, None)

    def _finished(self, code, _status) -> None:
        if self.finished_:
            return
        self.finished_ = True
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.bc.hide(); self.bx.show()
        if self.cancelled:
            self.lbl.setText("Exportació cancel·lada."); self.info.setText(""); self.bar.setValue(0)
        elif code == 0:
            self.setWindowTitle("Exportació completada")
            self.bar.setValue(1000)
            self.lbl.setText(f"Exportació completada:\n{self.out}")
            self.info.setText(f"Temps: {short_t(time.time() - self.t0)}")
            self.bo.show()
            logging.info("Exportació completada en %.0f s", time.time() - self.t0)
            return
        else:
            text = self.err.decode(errors="ignore").strip()
            logging.error("Exportació fallida (codi %s):\n%s", code, text)
            self.lbl.setText("L'exportació ha fallat.")
            self.info.setText((text[-600:] or "Error desconegut.") + f"\n\nDetalls complets: {LOG_FILE}")
        try:
            Path(self.out).unlink()                                   # no deixa fitxers a mig escriure
        except OSError:
            pass
