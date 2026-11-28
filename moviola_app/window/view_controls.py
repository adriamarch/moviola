"""Finestra principal: zoom, imant, volum i controls del visor."""
from __future__ import annotations

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from ..core.clip_model import is_video
from ..core.config import ZOOM_MAX, ZOOM_MIN
from ..core.export_formats import RES
from ..preview.widget import Preview


class ViewControlsMixin:
    """Finestra principal: zoom, imant, volum i controls del visor."""

    def set_master(self, v: int) -> None: self.eng.master = v / 100; self.set_t(self.t, True)

    def set_snap(self, v: bool) -> None: self.snapping = bool(v); self.refresh_status(); self.say("Imant " + ("activat" if v else "desactivat"))

    def zoom(self, k: float) -> None: self.tlw.pps = min(ZOOM_MAX, max(ZOOM_MIN, self.tlw.pps * k)); self.tlw.refresh(); self.sync_scroll()

    def zoom_slider_changed(self, v: int) -> None:
        t = self.tlw
        centre = t.sc + t.visible_secs() / 2
        t.pps = ZOOM_MIN * (ZOOM_MAX / ZOOM_MIN) ** (v / 1000)
        t.sc = max(0.0, centre - t.visible_secs() / 2)
        t.refresh(); self.sync_scroll()

    def pv_targets(self) -> list:
        t = [c for c in self.sel if not self.tstate[c["tr"]]["lock"]]
        if not t:
            self.say("Selecciona un clip per ampliar-lo, reduir-lo o moure'l.")
        return t

    def pv_zoom(self, k: float, text: bool = False) -> None:
        """Amplia / redueix el clip seleccionat (zoom) o el seu text, des del visor o els botons. Als clips de text, sempre el text."""
        targets = [c for c in self.pv_targets() if text or is_video(c)]
        if not targets:
            return
        self.push_undo("p:zoom" + ("t" if text else ""))
        for c in targets:
            key, lo, hi = ("tsize", 20, 200) if (text or c.get("ttl")) else ("zoom", .25, 4)
            c[key] = round(min(hi, max(lo, c[key] * k)), 0 if key == "tsize" else 3)
        key = "tsize" if (text or targets[0].get("ttl")) else "zoom"
        self.load_insp(); self.tlw.refresh(); self.set_t(self.t, True)
        self.say(f"{'Text' if key == 'tsize' else 'Zoom'}: {targets[0][key]:.2f}".rstrip("0").rstrip("."))

    def pv_pick(self, cid, add: bool) -> None:
        """Clic al visor: selecciona el clip de més amunt sota el cursor (Ctrl / Maj: l'afegeix o el treu); clic en buit: deselecciona."""
        if cid is None:
            self.select_none(); return
        c = next((x for x in self.clips if x["id"] == cid), None)
        if c is None:
            return
        if add: self.toggle_sel(c)
        else: self.select_only(c)

    def pv_xform(self, cid, props: dict, phase: str) -> None:
        """Transformació des del visor: arrossegament (relatiu al clip marcat, s'aplica a tota la selecció) o ordre del menú."""
        targets = [c for c in self.sel if not self.tstate[c["tr"]]["lock"] and is_video(c)]
        if phase == "begin":
            self._xf0 = {c["id"]: {k: c[k] for k in self.XF_KEYS} for c in targets}
            self._xf_base, self._xf_pushed = dict(props), False
            return
        if phase == "end":
            if getattr(self, "_xf_pushed", False):
                self.tlw.refresh()
            self._xf0 = {}
            return
        if phase == "set":
            c = next((x for x in targets if x["id"] == cid), None)
            if c is None:
                self.say("El clip està bloquejat o no està seleccionat."); return
            self.push_undo()
            for k, val in props.items():
                c[k] = round(min(self.XF_LIM[k][1], max(self.XF_LIM[k][0], val)), 3) if k in self.XF_LIM else (val if k == "rot" else bool(val))
            self.load_insp(); self.tlw.refresh(); self.set_t(self.t, True)
            return
        base, start = getattr(self, "_xf_base", None), getattr(self, "_xf0", {})
        if not base or cid not in start:
            return
        if not self._xf_pushed:
            if all(abs(props.get(k, base[k]) - base[k]) < 1e-9 for k in self.XF_KEYS):
                return
            self.push_undo(); self._xf_pushed = True                      # un sol punt d'undo per arrossegament
        for c in targets:
            s0 = start.get(c["id"])
            if s0 is None:
                continue
            for k in ("zoom", "sx", "sy"):                                # factors: es mantenen les proporcions de cada clip
                if k in props:
                    lo, hi = self.XF_LIM[k]
                    c[k] = round(min(hi, max(lo, s0[k] * props[k] / base[k])), 3)
            for k in ("px", "py", "tx", "ty"):                            # desplaçaments: sumen la diferència
                if k in props:
                    lo, hi = self.XF_LIM[k]
                    c[k] = round(min(hi, max(lo, s0[k] + props[k] - base[k])), 2)
            if "rot" in props:
                c["rot"] = round((s0["rot"] + props["rot"] - base["rot"] + 180) % 360 - 180, 2)
        self.load_insp(); self.set_t(self.t, True)

    def pv_reset(self) -> None:
        targets = [c for c in self.pv_targets() if is_video(c)]
        if not targets:
            return
        self.push_undo()
        for c in targets:
            c["zoom"], c["sx"], c["sy"], c["px"], c["py"], c["rot"] = 1.0, 1.0, 1.0, 0.0, 0.0, 0.0
        self.after_edit(); self.say("Transformació restablerta.")

    def set_guides(self, v: bool) -> None:
        self.vw.guides = bool(v); self.vw.update()

    def set_bypass(self, v: bool) -> None:
        self.vw.bypass = bool(v); self.vw.update()
        self.say("Es mostra l'original sense efectes (només previsualització)." if v else "Efectes visibles de nou.")

    def set_quality(self, name: str) -> None:
        self.vw.maxw = Preview.QUALITY[name]; self.settings.setValue("prefs/pvq", name); self.vw.update()
        self.say(f"Qualitat de la previsualització: {name.lower()}.")

    def copy_frame(self) -> None:
        """Copia al porta-retalls el que es veu ara al visor (tots els efectes inclosos)."""
        W, H = RES[self.res]
        cw = min(W, 1920)
        img = self.vw.compose(cw, int(round(cw * H / W)))
        QApplication.clipboard().setImage(img.convertToFormat(QImage.Format.Format_RGB32))
        self.say("Fotograma copiat al porta-retalls.")

    def fullscreen(self) -> None:
        self.showNormal() if self.isFullScreen() else self.showFullScreen()
