"""Finestra principal: desar / obrir projectes, recuperació automàtica i exportació."""
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from ..core.clip_model import WM_DEF, dur, end, fix_clip, is_video, tcode
from ..core.config import APP, AUTOSAVE_FILE, DATA_DIR, MEDIA_EXT, PROJECT_FILTER, TRACKS
from ..core.export_formats import CODECS, RES
from ..core.export_graph import build, ffmpeg_args
from ..core.media_tools import run
from ..core.text_tools import text_anim, title_card
from ..ui.export_dialogs import ExportDialog, ExportOptions


class ProjectMixin:
    """Finestra principal: desar / obrir projectes, recuperació automàtica i exportació."""

    def export_frame(self) -> None:
        t = self.t
        act = [c for c in self.clips if is_video(c) and not self.tstate[c["tr"]]["off"] and c["s"] <= t < end(c) and c["path"] not in self.offline]
        if not act:
            self.say("No hi ha cap imatge al cap de lectura."); return
        default = str(Path(self.last_dir()) / f"fotograma_{tcode(t, self.fps).replace(':', '-')}.png")
        out = QFileDialog.getSaveFileName(self, "Desa el fotograma", default, "PNG (*.png);;JPEG (*.jpg)")[0]
        if not out:
            return
        if not out.lower().endswith((".png", ".jpg", ".jpeg")):
            out += ".png"
        sub, span = [], 3 / self.fps
        for c in act:                                                 # només un tros minúscul de cada clip actiu
            n = dict(c)
            n["i"] = min(c["i"] + (t - c["s"]) * c["speed"], c["o"] - .02)
            n["o"] = min(c["o"], n["i"] + span * c["speed"])
            n["s"], n["au"], n["fi"], n["fo"] = 0.0, False, 0.0, 0.0
            t_loc, d = t - c["s"], dur(c)                               # el tros comença a 0: les animacions es fixen on és el cap de lectura
            if n["text"].strip() and (n["tin"] != "none" or n["tout"] != "none"):
                a, dx, dy = text_anim(c, t_loc, d, 100.0, 100.0)          # (opacitat, desplaçament X %, desplaçament Y %)
                n["tpa"], n["tx"], n["ty"], n["tin"], n["tout"] = a, c["tx"] + dx, c["ty"] + dy, "none", "none"
            if n["kb"]:
                k3, prog = abs(c["kb"]) / 100, min(1.0, max(0.0, t_loc / max(d, .1)))
                n["zoom"], n["kb"] = c["zoom"] * ((1 + k3 * prog) if c["kb"] > 0 else (1 + k3 * (1 - prog))), 0.0
            sub.append(n)
        W, H = RES[self.res]
        tmp = tempfile.mkdtemp(prefix="moviola_")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            graph, ins, _tot, _w = build(sub, W, H, self.fps, tmp, video=True, wm=self.wm)
            args = ["-y", "-hide_banner", "-v", "error"] + [x for i in ins for x in i] + ["-filter_complex", graph, "-map", "[vout]", "-frames:v", "1"]
            args += (["-q:v", "2"] if out.lower().endswith((".jpg", ".jpeg")) else []) + [out, "-map", "[aout]", "-f", "null", "-"]
            r = run(args, cwd=tmp)                                    # drawtext llegeix els textos (textfile=) des de la carpeta temporal
        except Exception as ex:
            logging.exception("export_frame ha fallat")
            QApplication.restoreOverrideCursor(); shutil.rmtree(tmp, ignore_errors=True)
            QMessageBox.critical(self, APP, f"No s'ha pogut desar el fotograma:\n{ex}"); return
        QApplication.restoreOverrideCursor(); shutil.rmtree(tmp, ignore_errors=True)
        if r.returncode != 0 or not os.path.exists(out):
            QMessageBox.critical(self, APP, "No s'ha pogut desar el fotograma:\n" + r.stderr.decode(errors="ignore")[-600:]); return
        self.remember_dir(out); self.say(f"Fotograma desat: {out}")

    def proj(self, base=None) -> dict:
        """Projecte serialitzable. Amb `base` (carpeta del fitxer) es desa també la ruta relativa de cada mitjà."""
        clips = []
        for c in self.clips:
            n = dict(c)
            if base:
                try:
                    n["rel"] = os.path.relpath(c["path"], base).replace("\\", "/")
                except ValueError:                                   # unitats diferents a Windows
                    n.pop("rel", None)
            clips.append(n)
        return dict(app="moviola", version=4, fps=self.fps, res=self.res, tracks=self.tstate,
                    markers=self.markers, range=self.rng, clips=clips, wm=self.wm)

    def save(self, save_as: bool = False) -> bool:
        f = self.path
        if save_as or not f:
            start = self.path or str(Path(self.last_dir()) / "Projecte.moviola")
            f = QFileDialog.getSaveFileName(self, "Desa el projecte", start, PROJECT_FILTER)[0]
            if not f:
                return False
            if not f.lower().endswith(".moviola"):
                f += ".moviola"
        try:
            if os.path.exists(f):                                       # còpia de seguretat de la versió anterior
                shutil.copy2(f, f + ".bak")
            tmp = f + ".tmp"
            Path(tmp).write_text(json.dumps(self.proj(Path(f).parent), indent=1), encoding="utf8")
            os.replace(tmp, f)                                           # escriptura atòmica: mai un fitxer a mitges
        except OSError as ex:
            logging.exception("No s'ha pogut desar %s", f)
            QMessageBox.critical(self, APP, f"No s'ha pogut desar:\n{ex}")
            return False
        self.path, self.dirty = f, False
        self.remember_dir(f); self.push_recent(f); self.clear_autosave()
        self.update_title(); self.say("Projecte desat.")
        return True

    def maybe_save(self) -> bool:
        if not self.dirty:
            return True
        B = QMessageBox.StandardButton
        r = QMessageBox.question(self, APP, "Hi ha canvis sense desar. Vols desar-los?", B.Save | B.Discard | B.Cancel)
        return self.save() if r == B.Save else r == B.Discard

    def reset(self) -> None:
        if self.playing:
            self.toggle()
        self.eng.shutdown()
        self.clips, self.sel, self.undo, self.redo, self.clipboard, self.t = [], [], [], [], [], 0.0
        self.media, self.items, self.offline = {}, {}, set()
        self.pool.clear()
        self.tstate = [dict(off=False, lock=False) for _ in TRACKS]
        self.markers, self.rng, self.wm = [], [None, None], dict(WM_DEF)
        self.fps, self.res, self.path, self.dirty = self.default_fps(), self.default_res(), None, False

    def new(self) -> None:
        if self.maybe_save():
            self.reset(); self.clear_autosave(); self.after_edit(); self.update_title()

    def open_project(self, f: str | None = None) -> None:
        if not self.maybe_save():
            return
        f = f or QFileDialog.getOpenFileName(self, "Obre un projecte", self.last_dir(), PROJECT_FILTER)[0]
        if not f:
            return
        try:
            d = json.loads(Path(f).read_text(encoding="utf8"))
            if "clips" not in d:
                raise KeyError("clips")
        except (OSError, ValueError, KeyError) as ex:
            logging.exception("Projecte no vàlid: %s", f)
            QMessageBox.critical(self, APP, f"Projecte no vàlid:\n{ex}")
            return
        self.apply_project(d, f)

    def apply_project(self, d: dict, f: str | None, dirty: bool = False) -> None:
        """Carrega un projecte (dict) a l'editor; ofereix localitzar els fitxers que falten."""
        try:
            clips = d["clips"]
            if "version" not in d:                                       # projectes de Moviola 2 (4 pistes)
                for c in clips:
                    c["tr"] = {0: 1, 1: 2, 2: 3, 3: 4}.get(c["tr"], 2)
            clips = [fix_clip(c) for c in clips]
        except (KeyError, TypeError, ValueError) as ex:
            logging.exception("Projecte no vàlid")
            QMessageBox.critical(self, APP, f"Projecte no vàlid:\n{ex}")
            return
        if f:                                                        # primer intenta la ruta relativa al projecte
            for c in clips:
                rel = c.get("rel")
                if rel and not os.path.exists(c["path"]):
                    cand = (Path(f).parent / rel).resolve()
                    if cand.exists():
                        c["path"] = str(cand)
        card = title_card() if any(c.get("ttl") for c in clips) else None
        for c in clips:
            if c.get("ttl") and card:
                c["path"] = card                                              # el suport dels textos és de cada ordinador
        remap: dict = {}
        for p in sorted({c["path"] for c in clips if not os.path.exists(c["path"])}):
            if p in remap:
                continue
            ask = QMessageBox.question(self, APP, f"No es troba el fitxer:\n{p}\n\nVols localitzar-lo?")
            if ask != QMessageBox.StandardButton.Yes:
                continue
            n = QFileDialog.getOpenFileName(self, f"Localitza {Path(p).name}", str(Path(p).parent), f"Mitjans ({MEDIA_EXT});;Tots (*)")[0]
            if not n:
                continue
            remap[p] = n
            old_dir, new_dir = Path(p).parent, Path(n).parent                # resol de cop la resta de fitxers de la mateixa carpeta
            for q in {c["path"] for c in clips if not os.path.exists(c["path"])}:
                cand = new_dir / Path(q).name
                if q not in remap and Path(q).parent == old_dir and cand.exists():
                    remap[q] = str(cand)
        for c in clips:
            c["path"] = remap.get(c["path"], c["path"])
        self.reset()
        self.clips, self.fps = clips, int(d.get("fps", 30))
        self.wm = {**WM_DEF, **{k: v for k, v in (d.get("wm") or {}).items() if k in WM_DEF}}
        self.res = d.get("res") if d.get("res") in RES else self.res
        self.markers = sorted(float(m) for m in d.get("markers", []) if isinstance(m, (int, float)))
        rg = list(d.get("range") or []) + [None, None]
        self.rng = [float(v) if isinstance(v, (int, float)) else None for v in rg[:2]]
        tracks = d.get("tracks", [])
        self.tstate = [dict(off=bool(t.get("off")), lock=bool(t.get("lock"))) for t in tracks[:len(TRACKS)]]
        self.tstate += [dict(off=False, lock=False) for _ in range(len(TRACKS) - len(self.tstate))]
        paths = sorted({c["path"] for c in clips if not c.get("ttl")})
        self.offline = {p for p in paths if not os.path.exists(p)}
        self.import_files([p for p in paths if p not in self.offline])
        if card:
            self.register_card()
        self.path, self.dirty = f, dirty
        if f:
            self.remember_dir(f); self.push_recent(f)
        self.update_title(); self.tlw.zoom_fit(); self.after_edit(); self.set_t(0, True, True)
        if self.offline:
            self.say(f"{len(self.offline)} fitxer(s) no localitzat(s): els clips estan marcats en vermell.")

    # ---- recuperació automàtica ----
    def autosave(self) -> None:
        """Còpia de recuperació cada minut mentre hi hagi canvis sense desar."""
        if not self.dirty or not self.clips:
            return
        try:
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp = AUTOSAVE_FILE.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(origin=self.path, project=self.proj(Path(self.path).parent if self.path else None))), encoding="utf8")
            os.replace(tmp, AUTOSAVE_FILE)
        except OSError:
            logging.exception("Autodesat fallit")

    def clear_autosave(self) -> None:
        try:
            AUTOSAVE_FILE.unlink()
        except OSError:
            pass

    def check_recovery(self) -> None:
        if not AUTOSAVE_FILE.exists():
            return
        try:
            data = json.loads(AUTOSAVE_FILE.read_text(encoding="utf8"))
            n = len(data["project"]["clips"])
        except (OSError, ValueError, KeyError, TypeError):
            self.clear_autosave(); return
        B = QMessageBox.StandardButton
        r = QMessageBox.question(self, APP, f"S'ha trobat una còpia de recuperació ({n} clips) d'una sessió que no es va tancar correctament.\n\nVols restaurar-la?",
                                 B.Yes | B.No, B.Yes)
        if r == B.Yes:
            self.apply_project(data["project"], data.get("origin"), dirty=True)
        else:
            self.clear_autosave()

    def export(self) -> None:
        use = [c for c in self.clips if not self.tstate[c["tr"]]["off"]]
        if not use:
            QMessageBox.information(self, APP, "No hi ha clips actius a la línia de temps."); return
        bad = sorted({Path(c["path"]).name for c in use if c["path"] in self.offline or not os.path.exists(c["path"])})
        if bad:
            QMessageBox.warning(self, APP, "Falten aquests fitxers:\n\n" + "\n".join(bad[:12]) + ("\n…" if len(bad) > 12 else "")); return
        rng_len = (self.rng[1] - self.rng[0]) if self.range_valid() else None
        dlg = ExportOptions(self, self.fps, self.res, max(end(c) for c in use), self.settings, rng_len)
        if not dlg.exec():
            return
        o = dlg.values(); dlg.remember(self.settings)
        vargs, ext, aargs = CODECS[o["codec"]]
        default = str(Path(self.path).with_suffix(ext)) if self.path else str(Path(self.last_dir()) / ("Projecte" + ext))
        out = QFileDialog.getSaveFileName(self, "Desa el fitxer", default, "*" + ext)[0]
        if not out:
            return
        if not out.lower().endswith(ext):
            out += ext
        norm = lambda p: os.path.normcase(os.path.realpath(p))
        if norm(out) in {norm(c["path"]) for c in use}:                  # FFmpeg amb -y sobreescriuria el mitjà original
            QMessageBox.warning(self, APP, "El fitxer de sortida coincideix amb un dels mitjans del projecte.\nTria un altre nom per no sobreescriure l'original.")
            return
        self.remember_dir(out)
        W, H = RES[o["res"]]
        tmp = tempfile.mkdtemp(prefix="moviola_")
        try:
            graph, ins, tot, warns = build(use, W, H, o["fps"], tmp, video=bool(vargs), loud=o["loud"],
                                           rng=tuple(self.rng) if o["use_range"] else None, wm=self.wm)
        except Exception as ex:
            logging.exception("build() ha fallat")
            shutil.rmtree(tmp, ignore_errors=True)
            QMessageBox.critical(self, APP, f"No s'ha pogut preparar l'exportació:\n{ex}"); return
        a = ffmpeg_args(graph, ins, tot, tmp, vargs, aargs, o["quality"], out)
        if self.playing:
            self.toggle()
        ExportDialog(self, a, tot, out, tmp, warns).exec()
