"""Finestra principal: retall de l'enquadrament d'un clip arrossegant les vores directament sobre el visor."""
from __future__ import annotations


class CropMixin:
    """Finestra principal: mode de retall. Els marges es guarden als camps «cl», «cr», «ctp» i «cbt» (% de cada costat), els mateixos
    que Inspector › Retall: el visor i l'exportació ja els apliquen. Tota la sessió de retall és un sol punt d'undo."""

    CROP_KEYS = ("cl", "cr", "ctp", "cbt")

    _crop0: dict = {}                                                     # marges del clip en entrar (per cancel·lar)
    _crop_pushed = False                                                  # ja s'ha guardat el punt d'undo d'aquesta sessió
    _crop_ulen = 0                                                        # mida de la pila d'undo just després de guardar-lo
    _crop_dirty = False                                                   # estat de «projecte modificat» en entrar

    def crop_toggle(self) -> None:
        if self.vw.crop_mode:
            self.crop_end(True)
        else:
            self.crop_start()

    def crop_start(self) -> None:
        if self.vw.crop_mode:
            return
        p = self.vw.primary()                                             # el clip seleccionat que es veu ara al visor
        if p is None or p[0].get("ttl"):
            self.say("Selecciona un clip de vídeo o una foto i col·loca-hi a sobre el cap de lectura per retallar-lo."); return
        c = p[0]
        if self.tstate[c["tr"]]["lock"]:
            self.say("La pista d'aquest clip està bloquejada."); return
        if self.playing:
            self.toggle()
        self._crop0 = {k: c[k] for k in self.CROP_KEYS}
        self._crop_pushed, self._crop_dirty = False, self.dirty
        self.vw.crop_enter(c["id"])
        self.say("Retall: arrossega les vores o les cantonades · Retorn aplica · Esc cancel·la.")

    def pv_crop(self, cid, props: dict, _phase: str = "") -> None:
        """Marges nous des del visor (arrossegament, proporció triada o «Treu el retall»)."""
        c = next((x for x in self.clips if x["id"] == cid), None)
        if c is None or not props or self.tstate[c["tr"]]["lock"]:
            return
        new = {k: float(props[k]) for k in self.CROP_KEYS if k in props}
        if all(abs(new[k] - c[k]) < 1e-9 for k in new):
            return
        if not self._crop_pushed:
            self.push_undo()                                              # abans de tocar res: un sol punt d'undo per sessió
            self._crop_pushed, self._crop_ulen = True, len(self.undo)
        c.update(new)
        self.load_insp()                                                  # els camps de l'inspector es mouen a l'hora

    def crop_end(self, ok: bool = True) -> None:
        """Surt del mode de retall: amb ok es queden els marges; sense ok es tornen els d'abans."""
        if not self.vw.crop_mode:
            return
        c = next((x for x in self.clips if x["id"] == self.vw.crop_id), None)
        self.vw.crop_leave()
        changed = c is not None and any(abs(c[k] - self._crop0[k]) > 1e-9 for k in self.CROP_KEYS)
        if not ok:
            if c is not None:
                c.update(self._crop0)
            if self._crop_pushed and len(self.undo) == self._crop_ulen:   # ningú més ha tocat l'historial: el punt d'undo del retall ja no fa falta
                self.undo.pop(); self.dirty = self._crop_dirty; self.update_title()
        self._crop_pushed = False
        self.after_edit()
        self.say("Retall cancel·lat." if not ok else "Retall aplicat." if changed else "El retall no ha canviat.")
