"""Finestra principal: menú Efectes (looks, color, transformació, retall, croma)."""
from __future__ import annotations

from ..core.clip_model import CLIP_DEF, FX_KEYS, LOOK_KEYS
from ..core.presets import KEY_COLORS, LOOKS
from ..ui.inspector_spec import COLOR_KEYS, CROP_PRESETS, IMG_KEYS, XF_RESET
from ..ui.widgets import num


class FxMenuMixin:
    """Finestra principal: menú Efectes (looks, color, transformació, retall, croma)."""

    def build_fx_menu(self, mx, sync: list) -> None:
        head = mx.addAction("Cap clip seleccionat"); head.setEnabled(False)
        mx.addSeparator()

        ml = mx.addMenu("Look de color")
        looks = []
        for n in LOOKS:
            a = ml.addAction(n); a.setCheckable(True)
            a.triggered.connect(lambda _=False, n=n: self.look_by_name(n))
            looks.append((a, n))

        def refresh_looks():
            t = self.targets_for("fx", True)
            ml.menuAction().setEnabled(bool(t))
            for a, n in looks:
                a.setChecked(bool(t) and all(self.look_matches(c, n) for c in t))
        sync.append(refresh_looks)

        def group(title: str, scope: str, keys):
            m = mx.addMenu(title)
            for k in keys:
                self.param_menu(m, scope, k, sync)
            sync.append(lambda: m.menuAction().setEnabled(bool(self.targets_for(scope, True))))
            return m

        mc = group("Color", "fx", COLOR_KEYS)
        mc.addSeparator()
        self.act(mc, "Passa a blanc i negre", None, lambda: self.set_props("fx", {"sat": 0.0}, "Blanc i negre."))
        self.toggle_item(mc, "fx", "Negatiu (colors invertits)", "neg", sync)
        self.act(mc, "Restableix el color", None, lambda: self.set_props("fx", {k: CLIP_DEF[k] for k in COLOR_KEYS + ("neg",)}, "Color restablert."))

        mi = group("Imatge", "fx", IMG_KEYS)
        mi.addSeparator()
        self.act(mi, "Restableix la imatge", None, lambda: self.set_props("fx", {k: CLIP_DEF[k] for k in IMG_KEYS}, "Imatge restablerta."))

        mtr = group("Transformació", "vid", ("zoom", "sx", "sy", "px", "py", "rot"))
        mtr.addSeparator()
        self.act(mtr, "Gira 90° a la dreta", None, lambda: self.rotate_by(90))
        self.act(mtr, "Gira 90° a l'esquerra", None, lambda: self.rotate_by(-90))
        self.toggle_item(mtr, "vid", "Emmirallat horitzontal", "fh", sync)
        self.toggle_item(mtr, "vid", "Emmirallat vertical", "fv", sync)
        mtr.addSeparator()
        self.act(mtr, "Centra el clip", None, lambda: self.set_props("vid", {"px": 0.0, "py": 0.0}, "Clip centrat."))
        self.act(mtr, "Restableix la transformació", None, lambda: self.set_props("vid", {k: CLIP_DEF[k] for k in XF_RESET}, "Transformació restablerta."))

        self.act(mx, "Retalla el vídeo sobre el visor…", "C", self.crop_toggle)          # sense «sync»: la drecera ha de funcionar sempre
        mr = group("Retall", "fx", ("cl", "cr", "ctp", "cbt"))
        mr.addSeparator()
        for lab, v in CROP_PRESETS:
            self.act(mr, lab, None, lambda v=v: self.set_props("fx", {"cl": 0.0, "cr": 0.0, "ctp": v, "cbt": v}, "Retall aplicat."))
        self.act(mr, "Treu el retall", None, lambda: self.set_props("fx", {k: 0.0 for k in ("cl", "cr", "ctp", "cbt")}, "Retall tret."))

        mm = mx.addMenu("Moviment (zoom animat)")
        self.choice_items(mm, "fx", "kb", [("Cap", 0.0), ("Acosta lentament (+10 %)", 10.0), ("Acosta (+25 %)", 25.0),
                                           ("Allunya lentament (−10 %)", -10.0), ("Allunya (−25 %)", -25.0)], sync)
        mm.addSeparator()
        self.param_menu(mm, "fx", "kb", sync)
        sync.append(lambda: mm.menuAction().setEnabled(bool(self.targets_for("fx", True))))

        mo = mx.addMenu("Opacitat i fosa")
        self.param_menu(mo, "vid", "op", sync, presets=[(f"{int(v * 100)} %", v) for v in (1.0, .75, .5, .25)])
        mo.addSeparator()
        fades = [("Cap", 0.0)] + [(num(v) + " s", v) for v in (.25, .5, 1.0, 2.0)]
        self.param_menu(mo, "all", "fi", sync, presets=fades)
        self.param_menu(mo, "all", "fo", sync, presets=fades)
        mo.addSeparator()
        self.act(mo, "Afegeix fades de 0,5 s", None, self.quick_fades)
        self.act(mo, "Fusió amb el clip següent…", "Ctrl+Alt+F", self.crossfade)
        sync.append(lambda: mo.menuAction().setEnabled(bool(self.targets_for("all", True))))

        mk = mx.addMenu("Croma (pantalla verda / blava)")
        self.choice_items(mk, "fx", "ck", list(KEY_COLORS.items()), sync)
        mk.addSeparator()
        self.param_menu(mk, "fx", "cks", sync)
        sync.append(lambda: mk.menuAction().setEnabled(bool(self.targets_for("fx", True))))

        mau = mx.addMenu("Àudio")
        self.param_menu(mau, "aud", "vol", sync, presets=[("Silenci", 0.0)] + [(f"{int(v * 100)} %", v) for v in (.5, 1.0, 1.5, 2.0)])
        mau.addSeparator()
        for lab, key in (("Redueix el soroll", "dn"), ("Millora la veu", "voice"), ("Normalitza el volum", "norm")):
            self.toggle_item(mau, "aud", lab, key, sync)
        sync.append(lambda: mau.menuAction().setEnabled(bool(self.targets_for("aud", True))))

        mx.addSeparator()
        self.act(mx, "Copia els efectes", "Ctrl+Alt+C", self.copy_fx)
        self.act(mx, "Enganxa els efectes", "Ctrl+Alt+V", self.paste_fx)
        self.act(mx, "Restableix tots els efectes", "Ctrl+Alt+R", self.reset_fx)
        mx.addSeparator()
        self.act(mx, "Marca d'aigua…", None, self.watermark_dlg)

        def refresh_head():
            sel = self.sel
            if not sel:
                head.setText("Cap clip seleccionat"); return
            c = sel[0]
            n = sum(1 for k in FX_KEYS if k != "cks" and not self.same(c.get(k, CLIP_DEF[k]), CLIP_DEF[k]))
            who = "Clip seleccionat" if len(sel) == 1 else f"{len(sel)} clips (el primer)"
            head.setText(f"{who}: " + ("sense efectes" if n == 0 else "1 efecte actiu" if n == 1 else f"{n} efectes actius"))
        sync.append(refresh_head)

    def look_matches(self, c: dict, name: str) -> bool:
        return all(self.same(c.get(k, CLIP_DEF[k]), LOOKS[name].get(k, CLIP_DEF[k])) for k in LOOK_KEYS)

    def look_by_name(self, name: str) -> None:
        targets = self.targets_for("fx")
        if not targets:
            return
        self.push_undo()
        for c in targets:
            for k in LOOK_KEYS:
                c[k] = CLIP_DEF[k]
            c.update(LOOKS[name])
        self.after_edit(); self.say(f"Look «{name}» aplicat.")

    def rotate_by(self, deg: float) -> None:
        targets = self.targets_for("vid")
        if not targets:
            return
        self.push_undo()
        for c in targets:
            c["rot"] = float(((c["rot"] + deg + 180) % 360) - 180)
        self.after_edit(); self.say(f"Rotació: {targets[0]['rot']:g}°")

    def reset_fx(self) -> None:
        targets = self.targets_for("all")
        if not targets:
            return
        self.push_undo()
        for c in targets:
            for k in FX_KEYS:
                c[k] = CLIP_DEF[k]
        self.after_edit(); self.say(f"Efectes restablerts a {len(targets)} clip(s).")

    def copy_fx(self) -> None:
        if not self.sel:
            self.say("Selecciona un clip per copiar-ne els efectes."); return
        self.fx_clip = {k: self.sel[0][k] for k in FX_KEYS}
        self.say("Efectes copiats. Selecciona altres clips i enganxa'ls (Ctrl+Alt+V).")

    def paste_fx(self) -> None:
        targets = self.unlocked_sel()
        if not self.fx_clip or not targets:
            self.say("Copia primer els efectes d'un clip i selecciona'n d'altres."); return
        self.push_undo()
        for c in targets:
            c.update(self.fx_clip)
        self.after_edit(); self.say(f"Efectes enganxats a {len(targets)} clip(s).")
