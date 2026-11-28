"""Finestra principal: reproducció, cap de lectura i desplaçament de la línia de temps."""
from __future__ import annotations

import math

from ..core.clip_model import end, is_video, tcode
from ..core.config import HDR, ZOOM_MAX, ZOOM_MIN
from ..core.export_formats import RES


class PlaybackMixin:
    """Finestra principal: reproducció, cap de lectura i desplaçament de la línia de temps."""

    def active(self, t: float):
        """Clip de vídeo visible a cada pista de vídeo (pista -> clip) i clips d'àudio que sonen a l'instant t."""
        vids, auds = {}, []
        for c in sorted(self.clips, key=lambda c: (c["tr"], c["s"])):
            if not (c["s"] <= t < end(c)) or self.tstate[c["tr"]]["off"] or c["path"] in self.offline:
                continue
            if is_video(c):
                vids.setdefault(c["tr"], c)
            elif c["au"]:
                auds.append(c)
        return vids, auds

    def set_t(self, t: float, force: bool = False, reveal: bool = False, tick: bool = False) -> None:
        new = max(0.0, t)
        if self.playing and not tick and abs(new - self.t) > 1e-6:
            self.base = new; self.clock.restart()                         # salt de l'usuari: el rellotge continua des d'aquí (abans tornava enrere)
        self.t = new
        self.tcl.setText(tcode(self.t, self.fps))
        vids, auds = self.active(self.t)
        self.eng.update(vids, auds, self.t, self.playing and not self.scrubbing, force)
        self.vw.set_state(self.t, vids, RES[self.res], self.wm)
        x = self.tlw.px(self.t)
        if ((self.playing and not self.scrubbing) or reveal) and (x > self.tlw.width() - 40 or x < HDR):
            self.tlw.sc = max(0.0, self.t - .5)
            self.tlw.refresh(); self.sync_scroll()
        self.tlw.update()

    def end_scrub(self) -> None:
        """Es deixa anar el cap de lectura: si estava sonant, la reproducció continua des del punt nou."""
        self.scrubbing = False
        if self.playing:
            self.base = self.t; self.clock.restart()
        self.set_t(self.t, True)

    def toggle(self) -> None:
        if self.vw.crop_mode:                                             # reproduir dona per acabat el retall
            self.crop_end(True)
        if self.playing:
            self.playing = self.scrubbing = False; self.timer.stop(); self.eng.hold(); self.pbtn.setIcon(self.icons["play"])
            self.vw.live = False; self.vw.update()
            return
        if not self.clips:
            return
        if self.t >= self.total() - 1e-3:
            self.t = 0.0
        self.playing, self.scrubbing = True, False
        self.vw.live = True
        self.pbtn.setIcon(self.icons["pause"])
        self.base = self.t
        self.clock.restart(); self.timer.start()
        self.set_t(self.t, True, True)

    def tick(self) -> None:
        if self.scrubbing:                                                # mentre s'arrossega el cap de lectura el temps no avança
            self.base = self.t; self.clock.restart()
            return
        t = self.base + self.clock.elapsed() / 1000
        if self.loop and self.range_valid() and t >= self.rng[1] and self.rng[1] <= self.total():
            self.base = self.rng[0]; self.clock.restart(); self.set_t(self.rng[0], True, tick=True)
            return
        if t >= self.total():
            self.toggle(); self.set_t(self.total(), True, True)
            return
        self.set_t(t, tick=True)

    def step(self, k: int) -> None:
        if self.playing:
            self.toggle()
        self.set_t(round((self.t + k / self.fps) * self.fps) / self.fps, True, True)

    def edit_point(self, k: int) -> None:
        pts = sorted({0.0} | {v for c in self.clips for v in (c["s"], end(c))})
        e = .5 / self.fps
        cands = [p for p in pts if p > self.t + e] if k > 0 else [p for p in pts if p < self.t - e]
        if cands:
            self.set_t(cands[0] if k > 0 else cands[-1], True, True)

    def sync_scroll(self) -> None:
        t = self.tlw
        mx = max(self.total() + t.visible_secs() * .5, t.visible_secs())
        self.sbar.blockSignals(True)
        self.sbar.setRange(0, int(max(0, mx - t.visible_secs()) * 100))
        self.sbar.setPageStep(int(t.visible_secs() * 100))
        self.sbar.setValue(int(t.sc * 100))
        self.sbar.blockSignals(False)
        zs = getattr(self, "zoom_slider", None)
        if zs is not None:
            zs.blockSignals(True)
            zs.setValue(round(math.log(max(t.pps, ZOOM_MIN) / ZOOM_MIN) / math.log(ZOOM_MAX / ZOOM_MIN) * 1000))
            zs.blockSignals(False)

    def scrolled(self, v: int) -> None:
        self.tlw.sc = v / 100
        self.tlw.refresh()
