"""Finestra principal: eines comunes dels menús Text i Efectes (aplicar propietats, submenús de valors i colors)."""
from __future__ import annotations

from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import QColorDialog, QInputDialog

from ..core.clip_model import CLIP_DEF, is_video
from ..core.text_tools import ff_color, qcolor
from ..ui.inspector_spec import PARAM
from ..ui.widgets import num


class MenuHelpersMixin:
    """Finestra principal: eines comunes dels menús Text i Efectes (aplicar propietats, submenús de valors i colors)."""

    @staticmethod
    def same(a, b) -> bool:
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return abs(a - b) < 1e-9
        return a == b

    def targets_for(self, scope: str, quiet: bool = False) -> list:
        """Clips sobre els quals actua una ordre dels menús (només pistes no bloquejades)."""
        sel = self.unlocked_sel()
        if scope == "fx":                                              # efectes d'imatge: vídeo i imatges, no clips de text
            t, hint = [c for c in sel if is_video(c) and not c.get("ttl")], "Selecciona un clip de vídeo o d'imatge."
        elif scope in ("text", "vid"):
            t, hint = [c for c in sel if is_video(c)], ("Selecciona un clip de text." if scope == "text" else "Selecciona un clip de vídeo, d'imatge o de text.")
        elif scope == "aud":
            t, hint = [c for c in sel if not c.get("ttl")], "Selecciona un clip amb àudio."
        else:
            t, hint = sel, "Selecciona un o més clips."
        if not t and not quiet:
            self.say(hint)
        return t

    def set_props(self, scope: str, changes: dict, msg: str = "") -> None:
        targets = self.targets_for(scope)
        if not targets:
            return
        self.push_undo()
        for c in targets:
            c.update(changes)
        self.after_edit(); self.say(msg or f"Aplicat a {len(targets)} clip(s).")

    def toggle_prop(self, scope: str, key: str) -> None:
        targets = self.targets_for(scope)
        if targets:
            self.set_props(scope, {key: not all(c.get(key) for c in targets)})

    def step_prop(self, scope: str, key: str, delta: float) -> None:
        targets = self.targets_for(scope)
        if not targets:
            return
        lab, lo, hi, _st, suf, dec = PARAM[key]
        self.push_undo("p:" + key)                                     # diversos clics seguits són un sol pas d'undo
        for c in targets:
            c[key] = round(min(hi, max(lo, c[key] + delta)), max(dec, 2))
        self.after_edit(); self.say(f"{lab}: {num(round(targets[0][key], max(dec, 2)))}{suf}")

    def ask_prop(self, scope: str, key: str) -> None:
        targets = self.targets_for(scope)
        if not targets:
            return
        lab, lo, hi, _st, suf, dec = PARAM[key]
        v, ok = QInputDialog.getDouble(self, lab, f"{lab} ({suf.strip() or 'valor'}, de {num(lo)} a {num(hi)})", float(targets[0][key]), lo, hi, dec)
        if ok:
            self.set_props(scope, {key: round(v, dec)}, f"{lab}: {num(round(v, dec))}{suf}")

    def param_menu(self, parent, scope: str, key: str, sync: list, presets=()):
        """Submenú d'un paràmetre numèric: valors ràpids, puja / baixa, valor exacte i restableix. El títol porta un punt si no és el valor per defecte."""
        lab, lo, hi, st, suf, dec = PARAM[key]
        sx = num(st) + suf
        m = parent.addMenu(lab)
        pacts = []
        for plab, pval in presets:
            a = m.addAction(plab); a.setCheckable(True)
            a.triggered.connect(lambda _=False, v=pval: self.set_props(scope, {key: v}))
            pacts.append((a, pval))
        if presets:
            m.addSeparator()
        m.addAction(f"Augmenta (+{sx})").triggered.connect(lambda _=False: self.step_prop(scope, key, st))
        m.addAction(f"Disminueix (−{sx})").triggered.connect(lambda _=False: self.step_prop(scope, key, -st))
        m.addAction("Valor exacte…").triggered.connect(lambda _=False: self.ask_prop(scope, key))
        m.addAction("Restableix").triggered.connect(lambda _=False: self.set_props(scope, {key: CLIP_DEF[key]}, f"{lab} restablert."))

        def refresh():
            t = self.targets_for(scope, True)
            m.menuAction().setEnabled(bool(t))
            m.setTitle(lab + ("    ●" if any(not self.same(c.get(key, CLIP_DEF[key]), CLIP_DEF[key]) for c in t) else ""))
            for a, val in pacts:
                a.setChecked(bool(t) and all(self.same(c.get(key, CLIP_DEF[key]), val) for c in t))
        sync.append(refresh)
        return m

    def choice_items(self, menu, scope: str, key: str, items, sync: list) -> None:
        """Opcions excloents dins d'un menú; es marca la que tenen tots els clips seleccionats."""
        acts = []
        for lab, val in items:
            a = menu.addAction(lab); a.setCheckable(True)
            a.triggered.connect(lambda _=False, v=val: self.set_props(scope, {key: v}))
            acts.append((a, val))

        def refresh():
            t = self.targets_for(scope, True)
            for a, val in acts:
                a.setEnabled(bool(t))
                a.setChecked(bool(t) and all(self.same(c.get(key, CLIP_DEF[key]), val) for c in t))
        sync.append(refresh)

    def choice_menu(self, parent, scope: str, title: str, key: str, items, sync: list):
        m = parent.addMenu(title)
        self.choice_items(m, scope, key, items, sync)
        sync.append(lambda: m.menuAction().setEnabled(bool(self.targets_for(scope, True))))
        return m

    def toggle_item(self, menu, scope: str, text: str, key: str, sync: list):
        a = QAction(text, self); a.setCheckable(True)
        a.triggered.connect(lambda _=False: self.toggle_prop(scope, key))
        menu.addAction(a)

        def refresh():
            t = self.targets_for(scope, True)
            a.setEnabled(bool(t)); a.setChecked(bool(t) and all(c.get(key) for c in t))
        sync.append(refresh)
        return a

    def color_menu(self, parent, title: str, key: str, table: dict, auto: bool, sync: list):
        m = parent.addMenu(title)
        items = ([("Automàtic", "")] if auto else []) + list(table.items())
        acts = []
        for lab, val in items:
            a = m.addAction(lab); a.setCheckable(True)
            a.triggered.connect(lambda _=False, v=val: self.set_props("text", {key: v}))
            acts.append((a, val))
        m.addSeparator()
        cust = m.addAction("Personalitzat…"); cust.setCheckable(True)
        cust.triggered.connect(lambda _=False: self.pick_color_menu(key))
        known = {val for _l, val in items}

        def refresh():
            t = self.targets_for("text", True)
            m.menuAction().setEnabled(bool(t))
            vals = [c.get(key, CLIP_DEF[key]) for c in t]
            for a, val in acts:
                a.setChecked(bool(t) and all(v == val for v in vals))
            cust.setChecked(bool(t) and all(v not in known for v in vals))
        sync.append(refresh)
        return m

    def pick_color_menu(self, key: str) -> None:
        targets = self.targets_for("text")
        if not targets:
            return
        col = QColorDialog.getColor(qcolor(targets[0].get(key), QColor("white")), self, "Tria un color")
        if col.isValid():
            self.set_props("text", {key: ff_color(col)}, "Color aplicat.")
