"""Finestra principal: preferències, carpetes recents, disposició i configuració del projecte."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QFormLayout, QSpinBox

from ..core.config import MAX_RECENT
from ..core.export_formats import FPS, RES


class SettingsMixin:
    """Finestra principal: preferències, carpetes recents, disposició i configuració del projecte."""

    def restore_layout(self) -> None:
        for key, w in (("geometry", self), ("vsplit", self.vsplit), ("hsplit", self.hsplit)):
            data = self.settings.value("layout/" + key)
            if data:
                (w.restoreGeometry if key == "geometry" else w.restoreState)(data)

    def save_layout(self) -> None:
        self.settings.setValue("layout/geometry", self.saveGeometry())
        self.settings.setValue("layout/vsplit", self.vsplit.saveState())
        self.settings.setValue("layout/hsplit", self.hsplit.saveState())

    def last_dir(self) -> str:
        return str(self.settings.value("last_dir", "") or "")

    def remember_dir(self, f: str) -> None:
        if f:
            self.settings.setValue("last_dir", str(Path(f).parent))

    def recent(self) -> list:
        return [p for p in self.settings.value("recent", [], type=list) if isinstance(p, str)]

    def push_recent(self, f: str) -> None:
        lst = [f] + [p for p in self.recent() if p != f]
        self.settings.setValue("recent", lst[:MAX_RECENT])
        self.rebuild_recent()

    def rebuild_recent(self) -> None:
        m = self.recent_menu
        m.clear()
        files = [p for p in self.recent() if os.path.exists(p)]
        for p in files:
            a = m.addAction(Path(p).name); a.setToolTip(p); a.triggered.connect(lambda _=False, p=p: self.open_project(p))
        if files:
            m.addSeparator()
            m.addAction("Esborra la llista").triggered.connect(lambda: (self.settings.setValue("recent", []), self.rebuild_recent()))
        m.setEnabled(bool(files))

    # ---- preferències ----
    def default_fps(self) -> int:
        v = str(self.settings.value("prefs/fps", "30"))
        return int(v) if v in FPS else 30

    def default_res(self) -> str:
        v = str(self.settings.value("prefs/res", "1080p Full HD"))
        return v if v in RES else "1080p Full HD"

    def prefs_dlg(self) -> None:
        d = QDialog(self); d.setWindowTitle("Preferències"); d.setMinimumWidth(380)
        form = QFormLayout(d); form.setContentsMargins(20, 18, 20, 16); form.setVerticalSpacing(10)
        mins = QSpinBox(); mins.setRange(1, 30); mins.setSuffix(" min"); mins.setValue(self.autosave_timer.interval() // 60000)
        fps = QComboBox(); fps.addItems(FPS); fps.setCurrentText(str(self.default_fps()))
        res = QComboBox(); res.addItems(list(RES)); res.setCurrentText(self.default_res())
        form.addRow("Desa la còpia de recuperació cada", mins)
        form.addRow("Fotogrames/s dels projectes nous", fps); form.addRow("Resolució dels projectes nous", res)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); form.addRow(bb)
        if d.exec():
            self.settings.setValue("prefs/autosave", mins.value()); self.settings.setValue("prefs/fps", fps.currentText())
            self.settings.setValue("prefs/res", res.currentText())
            self.autosave_timer.setInterval(mins.value() * 60000)
            self.say("Preferències desades.")

    # ---- configuració i exportació ----
    def settings_dlg(self) -> None:
        d = QDialog(self); d.setWindowTitle("Configuració del projecte")
        form = QFormLayout(d); form.setContentsMargins(20, 18, 20, 16); form.setVerticalSpacing(10)
        r = QComboBox(); r.addItems(list(RES)); r.setCurrentText(self.res)
        q = QComboBox(); q.addItems(FPS); q.setCurrentText(str(self.fps))
        form.addRow("Resolució", r); form.addRow("Fotogrames/s", q)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); form.addRow(bb)
        if d.exec():
            self.res, self.fps = r.currentText(), int(q.currentText())
            self.mark(); self.tlw.refresh(); self.set_t(self.t, True); self.load_insp()
