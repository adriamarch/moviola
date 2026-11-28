"""Finestra principal: menú Text (estils, mida, color, animacions, cerca i substitució)."""
from __future__ import annotations

import json
import re

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QInputDialog, QLineEdit, QPlainTextEdit, QVBoxLayout,
)

from ..core.clip_model import CLIP_DEF, fix_clip
from ..core.presets import (
    TEXT_ALIGN, TEXT_ANIM_IN, TEXT_ANIM_OUT, TEXT_CASE, TEXT_COLORS, TEXT_FONTS, TEXT_POS, TEXT_STYLES,
    TEXT_STYLE_KEYS,
)
from ..ui.inspector_spec import TEXT_SIZES, USER_STYLE_KEYS
from ..ui.widgets import num


class TextMenuMixin:
    """Finestra principal: menú Text (estils, mida, color, animacions, cerca i substitució)."""

    def build_text_menu(self, mt, sync: list) -> None:
        self.act(mt, "Afegeix text", "T", lambda: self.add_title())
        ma = mt.addMenu("Afegeix amb estil")
        for n in TEXT_STYLES:
            if n != "Per defecte":
                ma.addAction(n).triggered.connect(lambda _=False, n=n: self.add_title(style=n))
        self.act(mt, "Edita el text…", "Ctrl+Shift+T", self.edit_text_dlg)
        self.act(mt, "Cerca i substitueix als textos…", "Ctrl+Shift+F", self.find_replace_text)
        mt.addSeparator()

        ms = mt.addMenu("Estil")
        styles = []
        for n in TEXT_STYLES:
            a = ms.addAction(n); a.setCheckable(True)
            a.triggered.connect(lambda _=False, n=n: self.apply_style_dict(TEXT_STYLES[n], n))
            styles.append((a, n))
        ms.addSeparator()
        self.my_styles = ms.addMenu("Els meus estils")
        self.act(ms, "Desa l'estil del clip com a estil propi…", None, self.save_user_style)
        self.act(ms, "Aplica l'estil a tots els textos", None, self.apply_text_style_all)

        def refresh_styles():
            t = self.targets_for("text", True)
            ms.menuAction().setEnabled(bool(t))
            for a, n in styles:
                a.setChecked(bool(t) and all(self.style_matches(c, TEXT_STYLES[n]) for c in t))
            self.rebuild_my_styles()
        sync.append(refresh_styles)

        mf = mt.addMenu("Tipografia")
        self.choice_items(mf, "text", "tfont", list(TEXT_FONTS.items()), sync)
        mf.addSeparator()
        self.act(mf, "Carrega una tipografia pròpia…", None, self.pick_font_file)
        self.act(mf, "Torna a la tipografia del sistema", None, lambda: self.set_props("text", {"tff": ""}, "Tipografia del sistema."))
        sync.append(lambda: mf.menuAction().setEnabled(bool(self.targets_for("text", True))))
        self.param_menu(mt, "text", "tsize", sync, presets=[(f"{v} px", float(v)) for v in TEXT_SIZES])

        mcol = mt.addMenu("Color")
        self.color_menu(mcol, "Color del text", "tcol", TEXT_COLORS, False, sync)
        self.color_menu(mcol, "Color del contorn", "tocol", TEXT_COLORS, True, sync)
        self.color_menu(mcol, "Color del requadre", "tbcol", TEXT_COLORS, True, sync)
        sync.append(lambda: mcol.menuAction().setEnabled(bool(self.targets_for("text", True))))

        mly = mt.addMenu("Disposició")
        self.choice_menu(mly, "text", "Posició vertical", "tpos", list(TEXT_POS.items()), sync)
        self.choice_menu(mly, "text", "Alineació", "tal", list(TEXT_ALIGN.items()), sync)
        for k in ("tx", "ty", "tlh"):
            self.param_menu(mly, "text", k, sync)
        mly.addSeparator()
        self.act(mly, "Centra el text", None, lambda: self.set_props("text", {"tpos": "center", "tx": 0.0, "ty": 0.0}, "Text centrat."))
        sync.append(lambda: mly.menuAction().setEnabled(bool(self.targets_for("text", True))))

        mfm = mt.addMenu("Format")
        self.choice_menu(mfm, "text", "Majúscules i minúscules", "tcase", list(TEXT_CASE.items()), sync)
        mfm.addSeparator()
        for lab, key in (("Negreta", "tbold"), ("Ombra", "tsh"), ("Requadre de fons", "tbox")):
            self.toggle_item(mfm, "text", lab, key, sync)
        mfm.addSeparator()
        for k in ("tpa", "tow", "tshd", "tbop", "tbpad"):
            self.param_menu(mfm, "text", k, sync)
        sync.append(lambda: mfm.menuAction().setEnabled(bool(self.targets_for("text", True))))

        man = mt.addMenu("Animació")
        self.choice_menu(man, "text", "Entrada", "tin", list(TEXT_ANIM_IN.items()), sync)
        self.choice_menu(man, "text", "Sortida", "tout", list(TEXT_ANIM_OUT.items()), sync)
        self.param_menu(man, "text", "tad", sync, presets=[(num(v) + " s", v) for v in (.25, .5, 1.0, 2.0)])
        man.addSeparator()
        self.act(man, "Entrada i sortida amb fosa", None, lambda: self.set_props("text", {"tin": "fade", "tout": "fade"}, "Animació de fosa aplicada."))
        self.act(man, "Treu les animacions", None, lambda: self.set_props("text", {"tin": "none", "tout": "none"}, "Animacions tretes."))
        sync.append(lambda: man.menuAction().setEnabled(bool(self.targets_for("text", True))))

        mt.addSeparator()
        msb = mt.addMenu("Subtítols")
        self.act(msb, "Genera subtítols automàtics…", None, self.auto_subtitles)
        msb.addSeparator()
        self.act(msb, "Importa subtítols (.srt / .vtt)…", None, self.import_srt)
        self.act(msb, "Exporta subtítols (.srt / .vtt)…", None, self.export_srt)
        msb.addSeparator()
        self.act(msb, "Elimina els subtítols generats i importats", None, self.delete_subs)
        mt.addSeparator()
        self.act(mt, "Restableix l'estil del text", None,
                 lambda: self.set_props("text", {k: CLIP_DEF[k] for k in TEXT_STYLE_KEYS}, "Estil del text restablert."))

    def style_matches(self, c: dict, d: dict) -> bool:
        exp = {k: CLIP_DEF[k] for k in TEXT_STYLE_KEYS}
        exp.update(d)
        return all(self.same(c.get(k, CLIP_DEF[k]), exp[k]) for k in TEXT_STYLE_KEYS if k not in ("tx", "ty") or k in d)

    def apply_style_dict(self, d: dict, name: str) -> None:
        targets = self.targets_for("text")
        if not targets:
            return
        self.push_undo()
        d = {k: v for k, v in d.items() if k in TEXT_STYLE_KEYS}
        for c in targets:
            for k in TEXT_STYLE_KEYS:                                  # un estil inclou la posició; després el pots tornar a arrossegar
                c[k] = CLIP_DEF[k]
            c.update(d)
            ok = fix_clip(c)                                            # els estils desats poden venir d'una altra versió: es validen
            c.update({k: ok[k] for k in TEXT_STYLE_KEYS})
        self.after_edit(); self.say(f"Estil de text «{name}» aplicat.")

    def user_styles(self) -> dict:
        try:
            data = json.loads(str(self.settings.value("text_styles", "") or "{}"))
            return {str(k): v for k, v in data.items() if isinstance(v, dict)}
        except (ValueError, AttributeError):
            return {}

    def save_user_style(self) -> None:
        targets = self.targets_for("text")
        if not targets:
            return
        name, ok = QInputDialog.getText(self, "Estil propi", "Nom de l'estil:")
        name = name.strip()
        if not ok or not name:
            return
        styles = self.user_styles()
        styles[name] = {k: targets[0][k] for k in USER_STYLE_KEYS}
        self.settings.setValue("text_styles", json.dumps(styles, ensure_ascii=False))
        self.say(f"Estil «{name}» desat. El trobaràs a Text › Estil › Els meus estils.")

    def delete_user_style(self, name: str) -> None:
        styles = self.user_styles()
        if styles.pop(name, None) is not None:
            self.settings.setValue("text_styles", json.dumps(styles, ensure_ascii=False))
            self.say(f"Estil «{name}» eliminat.")

    def rebuild_my_styles(self) -> None:
        m = self.my_styles
        m.clear()
        styles = self.user_styles()
        if not styles:
            m.addAction("(cap estil desat)").setEnabled(False)
        for n, d in styles.items():
            m.addAction(n).triggered.connect(lambda _=False, d=d, n=n: self.apply_style_dict(d, n))
        if styles:
            m.addSeparator()
            dm = m.addMenu("Elimina un estil")
            for n in styles:
                dm.addAction(n).triggered.connect(lambda _=False, n=n: self.delete_user_style(n))

    def edit_text_dlg(self) -> None:
        targets = self.targets_for("text")
        if not targets:
            return
        c = targets[0]
        d = QDialog(self); d.setWindowTitle("Edita el text"); d.resize(480, 260)
        lay = QVBoxLayout(d)
        ed = QPlainTextEdit(); ed.setPlainText(c["text"]); lay.addWidget(ed)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); lay.addWidget(bb)
        if d.exec() == QDialog.DialogCode.Accepted and ed.toPlainText() != c["text"]:
            self.push_undo()
            c["text"] = ed.toPlainText()
            self.after_edit(); self.say("Text actualitzat.")

    def find_replace_text(self) -> None:
        if not any(c["text"].strip() for c in self.clips):
            self.say("No hi ha cap text al projecte."); return
        d = QDialog(self); d.setWindowTitle("Cerca i substitueix als textos")
        form = QFormLayout(d)
        f, r = QLineEdit(), QLineEdit()
        cs, only = QCheckBox("Distingeix majúscules i minúscules"), QCheckBox("Només als clips seleccionats")
        only.setEnabled(bool(self.sel))
        form.addRow("Cerca", f); form.addRow("Substitueix per", r); form.addRow("", cs); form.addRow("", only)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(d.accept); bb.rejected.connect(d.reject); form.addRow(bb)
        if d.exec() != QDialog.DialogCode.Accepted or not f.text():
            return
        pat = re.compile(re.escape(f.text()), 0 if cs.isChecked() else re.IGNORECASE)
        pool = self.sel if only.isChecked() else self.clips
        hits = [c for c in pool if c["text"].strip() and not self.tstate[c["tr"]]["lock"] and pat.search(c["text"])]
        if not hits:
            self.say(f"No s'ha trobat «{f.text()}»."); return
        self.push_undo()
        n, rep_txt = 0, r.text()
        for c in hits:
            c["text"], k = pat.subn(lambda _m: rep_txt, c["text"]); n += k
        self.after_edit(); self.say(f"{n} substitució(ons) a {len(hits)} text(os).")
