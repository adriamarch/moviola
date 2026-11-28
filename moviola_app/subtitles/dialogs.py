"""Diàlegs de subtítols: generar, importar i exportar."""
from __future__ import annotations

import time

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLabel, QLineEdit, QMessageBox,
    QProgressBar, QSpinBox, QVBoxLayout, QWidget,
)

from ..core.clip_model import short_t
from ..core.config import APP
from ..core.presets import TEXT_STYLES
from .workers import SUB_LANGS, SUB_LINES, SUB_MODELS, SUB_STYLE_DEFAULT, SubtitleWorker, _SUB_THREADS


class SubtitleDialog(QDialog):
    """Opcions dels subtítols automàtics i, un cop iniciat, el progrés de la transcripció."""

    def __init__(self, parent, jobs: list, settings: QSettings, has_existing: bool = False):
        super().__init__(parent)
        self.setWindowTitle("Subtítols automàtics")
        self.setMinimumWidth(460)
        self.jobs, self.settings, self.worker = jobs, settings, None
        self.subs: list = []
        self.t0, self.base = None, ""
        total = sum(j["span"] / j["speed"] for j in jobs)
        self.info = QLabel(f"<b>{len(jobs)} clip(s) amb àudio</b> · {short_t(total)} de contingut")
        self.lang, self.model, self.style = QComboBox(), QComboBox(), QComboBox()
        self.lang.addItems(list(SUB_LANGS)); self.model.addItems(list(SUB_MODELS)); self.style.addItems(list(TEXT_STYLES))
        for box, key, default, values in ((self.lang, "subs/lang", "Detecta l'idioma", SUB_LANGS), (self.model, "subs/model", "Precís (small · 480 MB)", SUB_MODELS),
                                          (self.style, "subs/style", SUB_STYLE_DEFAULT, TEXT_STYLES)):
            cur = str(settings.value(key, default))
            box.setCurrentText(cur if cur in values else default)
        self.lines = QComboBox(); self.lines.addItems(list(SUB_LINES))
        cur = str(settings.value("subs/lines", "2 línies")); self.lines.setCurrentText(cur if cur in SUB_LINES else "2 línies")
        self.chars = QSpinBox(); self.chars.setRange(16, 80); self.chars.setSuffix(" caràcters")
        self.chars.setValue(int(settings.value("subs/chars", 38, type=int)))
        self.prompt = QLineEdit(); self.prompt.setPlaceholderText("Noms propis o termes difícils, separats per comes (opcional)")
        self.enhance = QCheckBox("Millora l'àudio abans de transcriure (filtra greus i uniformitza el volum)")
        self.enhance.setChecked(settings.value("subs/enhance", True, type=bool))
        self.translate = QCheckBox("Tradueix els subtítols a l'anglès")
        self.replace_old = QCheckBox("Substitueix els subtítols que ja hi ha en aquests clips")
        self.replace_old.setChecked(True); self.replace_old.setVisible(has_existing)
        note = QLabel("La transcripció es fa al teu ordinador: l'àudio no surt de l'equip. La primera vegada que triïs un model "
                      "es descarrega (cal internet). Un model més gran és més precís però més lent. Si ja has transcrit aquests clips, "
                      "canviar l'estil o la llargada de línia és immediat.")
        note.setObjectName("muted"); note.setWordWrap(True)
        form = QFormLayout(); form.setHorizontalSpacing(16); form.setVerticalSpacing(10)
        form.addRow("Idioma de la parla", self.lang); form.addRow("Precisió", self.model)
        form.addRow("Estil del text", self.style); form.addRow("Línies per subtítol", self.lines); form.addRow("Màxim per línia", self.chars); form.addRow("Vocabulari", self.prompt)
        form.addRow("", self.enhance); form.addRow("", self.translate); form.addRow("", self.replace_old)
        self.form_box = QWidget(); fl = QVBoxLayout(self.form_box); fl.setContentsMargins(0, 0, 0, 0); fl.setSpacing(12)
        fl.addLayout(form); fl.addWidget(note)
        self.status = QLabel(""); self.status.setWordWrap(True)
        self.bar = QProgressBar(); self.bar.setRange(0, 0); self.bar.setTextVisible(False)
        self.prog_box = QWidget(); pl = QVBoxLayout(self.prog_box); pl.setContentsMargins(0, 0, 0, 0); pl.setSpacing(10)
        pl.addWidget(self.status); pl.addWidget(self.bar); self.prog_box.hide()
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.go = self.buttons.addButton("Genera els subtítols", QDialogButtonBox.ButtonRole.AcceptRole)
        self.go.setObjectName("primary"); self.go.setDefault(True)
        self.go.clicked.connect(self.start); self.buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(12)
        lay.addWidget(self.info); lay.addWidget(self.form_box); lay.addWidget(self.prog_box); lay.addWidget(self.buttons)

    @property
    def style_name(self) -> str:
        return self.style.currentText()

    def start(self) -> None:
        for key, box in (("subs/lang", self.lang), ("subs/model", self.model), ("subs/style", self.style)):
            self.settings.setValue(key, box.currentText())
        self.settings.setValue("subs/chars", self.chars.value()); self.settings.setValue("subs/lines", self.lines.currentText()); self.settings.setValue("subs/enhance", self.enhance.isChecked())
        self.form_box.hide(); self.prog_box.show(); self.go.setEnabled(False)
        self.status.setText("Preparant…"); self.adjustSize()
        w = SubtitleWorker(self.jobs, SUB_LANGS[self.lang.currentText()], SUB_MODELS[self.model.currentText()], self.chars.value(),
                           self.enhance.isChecked(), self.translate.isChecked(), self.prompt.text(), SUB_LINES[self.lines.currentText()])
        self.worker = w
        w.status.connect(self.set_status); w.progress.connect(self.on_progress)
        w.ok.connect(self.on_ok); w.failed.connect(self.on_fail)
        w.finished.connect(lambda: _SUB_THREADS.remove(w) if w in _SUB_THREADS else None)
        _SUB_THREADS.append(w)
        w.start()

    def set_status(self, text: str) -> None:
        self.base = text; self.status.setText(text)

    def on_progress(self, f: float) -> None:
        self.bar.setRange(0, 1000); self.bar.setValue(int(f * 1000))
        now = time.monotonic()
        if self.t0 is None:
            self.t0 = now
        if f >= 0.03:                                                 # temps restant estimat segons el ritme dut fins ara
            self.status.setText(f"{self.base}  ·  {int(f * 100)} %  ·  queden uns {short_t((now - self.t0) * (1 - f) / f)}")

    def on_ok(self, subs: list) -> None:
        self.subs = subs; self.worker = None; self.accept()

    def on_fail(self, msg: str) -> None:
        self.worker = None
        QMessageBox.critical(self, APP, f"No s'han pogut generar els subtítols:\n{msg}")
        self.reject()

    def reject(self) -> None:
        w = self.worker
        if w is not None:                                             # el fil pot estar descarregant el model: se'l deixa acabar sol
            w.cancelled = True
            for sig in (w.status, w.progress, w.ok, w.failed):
                try:
                    sig.disconnect()
                except (RuntimeError, TypeError):
                    pass
            self.worker = None
        super().reject()


class SubImportDialog(QDialog):
    """Opcions en importar un fitxer de subtítols: estil, desplaçament en el temps i què fer amb els solapaments."""

    def __init__(self, parent, cues: list, playhead: float, has_existing: bool, settings: QSettings):
        super().__init__(parent)
        self.setWindowTitle("Importa subtítols")
        self.setMinimumWidth(440)
        self.settings, self.cues, self.playhead = settings, cues, playhead
        info = QLabel(f"<b>{len(cues)} subtítol(s)</b> · de {short_t(min(c[0] for c in cues))} a {short_t(max(c[1] for c in cues))}")
        self.style = QComboBox(); self.style.addItems(list(TEXT_STYLES))
        cur = str(settings.value("subs/istyle", SUB_STYLE_DEFAULT))
        self.style.setCurrentText(cur if cur in TEXT_STYLES else SUB_STYLE_DEFAULT)
        self.offset = QDoubleSpinBox(); self.offset.setRange(-3600, 3600); self.offset.setDecimals(2); self.offset.setSingleStep(.1); self.offset.setSuffix(" s")
        self.at_head = QCheckBox(f"Comença al cap de lectura ({short_t(playhead)})")
        self.at_head.toggled.connect(lambda on: self.offset.setEnabled(not on))
        self.trim = QCheckBox("Retalla els solapaments (cap subtítol tapa el següent)"); self.trim.setChecked(True)
        self.replace_old = QCheckBox("Substitueix els subtítols que ja hi ha en aquest interval")
        self.replace_old.setChecked(True); self.replace_old.setVisible(has_existing)
        form = QFormLayout(); form.setHorizontalSpacing(16); form.setVerticalSpacing(10)
        form.addRow("Estil del text", self.style); form.addRow("Desplaçament", self.offset)
        form.addRow("", self.at_head); form.addRow("", self.trim); form.addRow("", self.replace_old)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        ok = buttons.addButton("Importa", QDialogButtonBox.ButtonRole.AcceptRole); ok.setObjectName("primary"); ok.setDefault(True)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(12)
        lay.addWidget(info); lay.addLayout(form); lay.addWidget(buttons)

    def accept(self) -> None:
        self.settings.setValue("subs/istyle", self.style.currentText())
        super().accept()

    @property
    def shift(self) -> float:
        """Segons que s'han de sumar a tots els subtítols (mai deixen cap inici abans de 0)."""
        first = min(c[0] for c in self.cues)
        d = (self.playhead - first) if self.at_head.isChecked() else self.offset.value()
        return max(d, -first)


class SubExportDialog(QDialog):
    """Opcions en exportar subtítols: quins textos, format, rang i petits ajustos."""

    def __init__(self, parent, counts: dict, has_range: bool, settings: QSettings):
        super().__init__(parent)
        self.setWindowTitle("Exporta subtítols")
        self.setMinimumWidth(440)
        self.settings = settings
        self.scope = QComboBox()
        for key, label in (("all", "Tots els textos"), ("subs", "Només subtítols (automàtics i importats)"), ("sel", "Només els clips seleccionats")):
            self.scope.addItem(f"{label} ({counts[key]})", key)
            if counts[key] == 0:
                self.scope.model().item(self.scope.count() - 1).setEnabled(False)
        self.scope.setCurrentIndex(1 if counts["subs"] else 0)
        self.fmt = QComboBox(); self.fmt.addItem("SubRip (.srt)", "srt"); self.fmt.addItem("WebVTT (.vtt)", "vtt")
        self.fmt.setCurrentIndex(0 if settings.value("subs/xfmt", "srt") == "srt" else 1)
        self.use_rng = QCheckBox("Només el rang marcat (I – O); el primer instant passa a 0:00")
        self.use_rng.setEnabled(has_range); self.use_rng.setChecked(False)
        self.case = QCheckBox("Aplica les majúscules / minúscules del clip (tal com es veu)")
        self.case.setChecked(settings.value("subs/xcase", True, type=bool))
        self.trim = QCheckBox("Evita solapaments (retalla el final de cada subtítol)")
        self.trim.setChecked(settings.value("subs/xtrim", False, type=bool))
        self.bom = QCheckBox("UTF-8 amb BOM (per a reproductors antics de Windows)")
        self.bom.setChecked(settings.value("subs/xbom", False, type=bool))
        form = QFormLayout(); form.setHorizontalSpacing(16); form.setVerticalSpacing(10)
        form.addRow("Textos", self.scope); form.addRow("Format", self.fmt)
        for w in (self.use_rng, self.case, self.trim, self.bom):
            form.addRow("", w)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        ok = buttons.addButton("Exporta…", QDialogButtonBox.ButtonRole.AcceptRole); ok.setObjectName("primary"); ok.setDefault(True)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 18, 20, 16); lay.setSpacing(12)
        lay.addLayout(form); lay.addWidget(buttons)

    def accept(self) -> None:
        for k, v in (("subs/xfmt", self.fmt.currentData()), ("subs/xcase", self.case.isChecked()),
                     ("subs/xtrim", self.trim.isChecked()), ("subs/xbom", self.bom.isChecked())):
            self.settings.setValue(k, v)
        super().accept()
