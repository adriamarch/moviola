"""Finestra principal: inspector de propietats del clip seleccionat."""
from __future__ import annotations

from html import escape as html_escape
from pathlib import Path

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QFileDialog, QHBoxLayout, QPushButton, QWidget

from ..core.clip_model import CLIP_DEF, CROP_MIN, LOOK_KEYS, RESETTABLE, dur, is_video
from ..core.config import TRACKS
from ..core.presets import LOOKS, TEXT_STYLES, TEXT_STYLE_KEYS
from ..core.text_tools import ff_color, qcolor
from ..ui.inspector_spec import SEC_FOR
from ..ui.theme import C


class InspectorMixin:
    """Finestra principal: inspector de propietats del clip seleccionat."""

    def load_insp(self) -> None:
        self.updating = True
        c = self.sel[0] if self.sel else None
        for k, w in self.F.items():
            w.setEnabled(c is not None); w.setValue(c[k] if c else w.minimum())
        for w in (self.tx, self.auchk, self.btn_reset, self.tcol, self.tpos, self.tfont, self.tal, self.look, self.kcol,
                  self.tstyle, self.tcase, self.tin, self.tout, self.btn_ff, self.btn_ffx, self.btn_crop, *self.cbtn_widgets):
            w.setEnabled(c is not None)
        for k, cb in self.CB.items():
            cb.setEnabled(c is not None); cb.setChecked(bool(c and c[k]))
        self.look.setCurrentIndex(0)
        self.kcol.setCurrentIndex(max(0, self.kcol.findData(c["ck"] if c else "")))
        txt = c["text"].replace("\\n", "\n") if c else ""
        if self.tx.toPlainText() != txt:                                  # no es toca si és igual: no es perd el cursor
            self.tx.setPlainText(txt)
        i = self.tcol.findData(c["tcol"] if c else "white")
        self.tcol.setCurrentIndex(i if i >= 0 else self.tcol.findData("custom"))
        self.tstyle.setCurrentIndex(0)
        self.tcase.setCurrentIndex(max(0, self.tcase.findData(c.get("tcase", "") if c else "")))
        self.tin.setCurrentIndex(max(0, self.tin.findData(c.get("tin", "none") if c else "none")))
        self.tout.setCurrentIndex(max(0, self.tout.findData(c.get("tout", "none") if c else "none")))
        own = c.get("tff", "") if c else ""
        self.btn_ff.setText(Path(own).name if own else "Tria un .ttf / .otf…")
        for k, b in self.cbtn.items():
            v = c.get(k, "") if c else ""
            if v:
                q = qcolor(v)
                b.setText(str(v).replace("0x", "#")); b.setStyleSheet(f"background: {q.name()}; color: {'#000' if q.lightness() > 140 else '#fff'};")
            else:
                b.setText("Automàtic"); b.setStyleSheet("")
        self.tpos.setCurrentIndex(max(0, self.tpos.findData(c["tpos"] if c else "bottom")))
        self.tfont.setCurrentIndex(max(0, self.tfont.findData(c["tfont"] if c else "sans")))
        self.tal.setCurrentIndex(max(0, self.tal.findData(c["tal"] if c else "center")))
        self.auchk.setChecked(bool(c and c["au"]))
        mu = f"color:{C['muted']}"
        if not c:
            info = f"<span style='{mu}'>Selecciona un clip a la línia de temps per editar-ne les propietats.</span>"
        elif len(self.sel) == 1:
            kind = "Text" if c.get("ttl") else ("Foto" if c.get("img") else ("Vídeo" if is_video(c) else "Àudio"))
            info = f"<b style='font-size:15px'>{html_escape(c['name'])}</b><br><span style='{mu}'>{kind} · {dur(c):.2f} s · pista {TRACKS[c['tr']]}</span>"
        else:
            info = f"<b style='font-size:15px'>{len(self.sel)} clips seleccionats</b><br><span style='{mu}'>Els canvis s'apliquen a tots.</span>"
        self.clipinfo.setText(info)
        self.update_sections(c)
        self.vw.sel_ids = {x["id"] for x in self.sel}; self.vw.update()
        self.updating = False
        self.refresh_status()
        if self.vw.crop_mode and self.vw.crop_id not in self.vw.sel_ids:  # s'ha seleccionat un altre clip: el retall s'aplica i se'n surt
            self.crop_end(True)

    def update_sections(self, c) -> None:
        """Només es veuen les seccions que tenen sentit per al clip (un text no té color d'imatge ni àudio) i es marquen les que s'han tocat."""
        if c is None:
            allowed = ()
        elif all(x.get("ttl") for x in self.sel):
            allowed = SEC_FOR["text"]
        elif all(not is_video(x) for x in self.sel):
            allowed = SEC_FOR["audio"]
        else:
            allowed = None
        for title, sec in self.sections.items():
            sec.setVisible(allowed is None or title in allowed)
            sec.set_modified(c is not None and any(c.get(k, CLIP_DEF[k]) != CLIP_DEF[k] for k in self.sec_keys[title]))
        self.btn_reset.setVisible(c is not None)

    def prop(self, key: str, value) -> None:
        if self.updating or not self.sel:
            return
        self.push_undo("p:" + key)
        opp = {"cl": "cr", "cr": "cl", "ctp": "cbt", "cbt": "ctp"}.get(key)
        clamped = False
        for c in self.sel:
            c[key] = value
            if opp and c[key] + c[opp] > 100 - CROP_MIN:                  # retall: sempre en queda una mica de visible
                c[key] = round(100 - CROP_MIN - c[opp], 1); clamped = True
        if clamped:
            self.load_insp()
        self.tlw.refresh(); self.refresh_status(); self.set_t(self.t, True)

    def reset_props(self) -> None:
        if not self.sel:
            return
        self.push_undo()
        for c in self.sel:
            for k in RESETTABLE:
                c[k] = CLIP_DEF[k]
        self.after_edit()
        self.say("Propietats restablertes.")

    # ---- text: editor, colors, estils i subtítols ----
    def text_edited(self) -> None:
        if not self.updating:
            self.prop("text", self.tx.toPlainText())

    def text_color_chosen(self, i: int) -> None:
        val = self.tcol.itemData(i)
        if val == "custom":
            self.pick_color("tcol"); self.load_insp()                     # torna a sincronitzar el desplegable si es cancel·la
        else:
            self.prop("tcol", val)

    def color_row(self, key: str) -> QWidget:
        w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(4)
        btn = QPushButton("Automàtic"); btn.setToolTip("Tria un color"); btn.clicked.connect(lambda _=False, k=key: self.pick_color(k))
        clr = QPushButton("Auto"); clr.setFixedWidth(48); clr.setToolTip("Torna al color automàtic")
        clr.clicked.connect(lambda _=False, k=key: (self.prop(k, ""), self.load_insp()))
        h.addWidget(btn, 1); h.addWidget(clr)
        self.cbtn[key] = btn
        self.cbtn_widgets.extend((btn, clr))
        return w

    def pick_color(self, key: str) -> None:
        if not self.sel:
            return
        col = QColorDialog.getColor(qcolor(self.sel[0].get(key), QColor("white")), self, "Tria un color")
        if col.isValid():
            self.prop(key, ff_color(col)); self.load_insp()

    def pick_font_file(self) -> None:
        if not self.sel:
            return
        f = QFileDialog.getOpenFileName(self, "Tria la tipografia", self.last_dir(), "Tipografies (*.ttf *.otf *.ttc);;Tots els fitxers (*)")[0]
        if f:
            self.remember_dir(f)
            self.prop("tff", str(Path(f))); self.load_insp()

    def apply_text_style(self, idx: int) -> None:
        if idx <= 0 or not self.sel:
            return
        name = self.tstyle.itemText(idx)
        self.push_undo()
        for c in self.sel:
            for k in TEXT_STYLE_KEYS:                                       # un estil inclou la posició; després el pots tornar a arrossegar
                c[k] = CLIP_DEF[k]
            c.update(TEXT_STYLES[name])
        self.after_edit(); self.say(f"Estil de text «{name}» aplicat.")

    def apply_text_style_all(self) -> None:
        if not self.sel:
            self.say("Selecciona el clip de text que té l'estil que vols copiar."); return
        src = self.sel[0]
        targets = [c for c in self.clips if c is not src and c["text"].strip() and not self.tstate[c["tr"]]["lock"]]
        if not targets:
            self.say("No hi ha cap altre text on aplicar l'estil."); return
        self.push_undo()
        for c in targets:
            for k in TEXT_STYLE_KEYS:
                if k not in ("tx", "ty"):                                   # cada text conserva la seva posició
                    c[k] = src[k]
        self.after_edit(); self.say(f"Estil aplicat a {len(targets)} text(os).")

    def apply_look(self, idx: int) -> None:
        if idx <= 0 or not self.sel:
            return
        name = self.look.itemText(idx)
        self.push_undo()
        for c in self.sel:
            for k in LOOK_KEYS:
                c[k] = CLIP_DEF[k]
            c.update(LOOKS[name])
        self.after_edit(); self.say(f"Look «{name}» aplicat.")
