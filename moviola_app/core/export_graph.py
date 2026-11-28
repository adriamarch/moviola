"""Constructor del filtergraph d'FFmpeg i arguments d'exportació."""
from __future__ import annotations

import logging
import math
import os
from pathlib import Path

from PIL import Image, ImageOps

from .clip_model import CLIP_DEF, crop_box, dur, end, is_video
from .export_formats import QUAL
from .media_tools import atempo
from .presets import TITLE_NOFX
from .text_tools import drawtext_filter, find_font, text_font_file, text_transform


def photo_source(path: str, tmp: str, k: int) -> str:
    """Les fotos amb orientació EXIF (mòbils) es giren aquí perquè l'exportació coincideixi amb el visor, que ja les gira."""
    try:
        with Image.open(path) as im:
            if im.getexif().get(274, 1) in (0, 1):
                return path
            out = str(Path(tmp) / f"photo{k}.png")
            ImageOps.exif_transpose(im).save(out)
            return out
    except Exception:
        logging.exception("Foto: no s'ha pogut aplicar l'orientació %s", path)
        return path


def build(clips: list, W: int, H: int, fps: int, tmp: str, video: bool = True, loud: bool = False, rng=None, wm=None):
    """Construeix el filtergraph d'FFmpeg. Retorna (graph, entrades, durada_sortida, avisos).
    `rng` = (entrada, sortida) en segons per exportar només un tros de la línia de temps."""
    tot = max(end(c) for c in clips)
    inputs, parts, audio_labels, warns = [], [], [], []
    cur, font = "bg", find_font()
    if video:
        parts.append(f"color=c=black:s={W}x{H}:r={fps}:d={tot:.3f}[bg]")
    vids = sorted([c for c in clips if is_video(c)], key=lambda c: (-c["tr"], c["s"]))      # V1 a sota, V3 a dalt
    auds = [c for c in clips if not is_video(c)]
    # exportació només d'àudio: els clips de vídeo hi entren igualment (el seu so compta), però només si en tenen
    for c in (vids if video else [v for v in vids if v["au"] and not v.get("ttl") and not v.get("img")]) + auds:
        k, d = len(inputs), dur(c)
        if c.get("ttl") and is_video(c):                                  # clip de text: font transparent, sense llegir cap fitxer
            c = {**c, **{key: CLIP_DEF[key] for key in TITLE_NOFX}}
            inputs.append(["-f", "lavfi", "-t", f"{c['o'] - c['i']:.3f}", "-i", f"color=c=black@0:s={W}x{H}:r={fps},format=rgba"])
        elif c.get("img") and is_video(c):                                # foto: es repeteix com a vídeo de la durada del clip
            inputs.append(["-loop", "1", "-framerate", str(fps), "-t", f"{c['o'] - c['i']:.3f}", "-i", photo_source(c["path"], tmp, k)])
        else:
            inputs.append(["-ss", f"{c['i']:.3f}", "-t", f"{c['o'] - c['i']:.3f}", "-i", c["path"]])
        if is_video(c) and video:
            f = [f"setpts=(PTS-STARTPTS)/{c['speed']}",
                 f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos",
                 f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black", "setsar=1", f"fps={fps}"]
            if (c["br"], c["ct"], c["sat"], c["gam"]) != (0, 1, 1, 1):
                f.append(f"eq=brightness={c['br']:.3f}:contrast={c['ct']:.3f}:saturation={c['sat']:.3f}:gamma={c['gam']:.3f}")
            if c["cl"] or c["cr"] or c["ctp"] or c["cbt"]:                 # retall de la font abans d'escalar
                x, y, fw, fh = crop_box(c)
                f.insert(1, f"crop=iw*{fw:.4f}:ih*{fh:.4f}:iw*{x:.4f}:ih*{y:.4f}")
            if c["hue"]:
                f.append(f"hue=h={c['hue']:.1f}")
            if c["temp"]:
                k2 = c["temp"] * .4                                       # càlid: més vermell, menys blau
                f.append(f"colorbalance=rs={k2:.3f}:rm={k2:.3f}:bs={-k2:.3f}:bm={-k2:.3f}")
            if c["blur"] > 0:
                f.append(f"gblur=sigma={c['blur']:.2f}")
            if c["sharp"] > 0:
                f.append(f"unsharp=5:5:{c['sharp']:.2f}:5:5:0")
            if c["pix"] > 0:                                              # mosaic: es redueix i es torna a ampliar sense suavitzar
                b = max(2.0, c["pix"] * W / 1920)
                f.append(f"scale=w='max(2,trunc(iw/{b:.3f}))':h='max(2,trunc(ih/{b:.3f}))':flags=neighbor,scale={W}:{H}:flags=neighbor")
            if c["grain"] > 0:
                f.append(f"noise=alls={max(1, int(c['grain'] * 40))}:allf=t")
            if c["neg"]:
                f.append("negate")
            if c["vig"] > 0:
                f.append(f"vignette=angle={math.pi / 2 - c['vig'] * (math.pi / 2 - math.pi / 8):.4f}")
            if c["fh"]:
                f.append("hflip")
            if c["fv"]:
                f.append("vflip")
            z, px, py, sx, sy = c["zoom"], c["px"], c["py"], c["sx"], c["sy"]
            zmin = min(z * sx, z * sy)
            if c["rot"] or zmin < 1 or (zmin == 1 and (px or py)):
                f.append("format=yuva420p")                               # cantonades / vores transparents
            if sx != 1 or sy != 1:                                        # estirament en els eixos del clip (abans de girar, com al visor)
                f.append(f"scale=w='trunc(iw*{sx:.4f}/2)*2':h='trunc(ih*{sy:.4f}/2)*2':flags=lanczos")
            if c["rot"]:                                                  # el llenç creix perquè les cantonades no es tallin abans del zoom
                f.append(f"rotate=a={c['rot']:.2f}*PI/180:ow='trunc(hypot(iw,ih)/2)*2':oh='trunc(hypot(iw,ih)/2)*2':c=black@0")
            if z != 1 or px or py or c["rot"] or sx != 1 or sy != 1:
                if z != 1:
                    f.append(f"scale=trunc(iw*{z:.4f}/2)*2:trunc(ih*{z:.4f}/2)*2:flags=lanczos")
                if zmin <= 1:                                             # imatge més petita: llenç transparent més gran
                    f.append(f"pad=iw+{2 * W}:ih+{2 * H}:{W}:{H}:black@0")
                f.append(f"crop={W}:{H}:(iw-ow)/2-({px:.2f})*ow/100:(ih-oh)/2-({py:.2f})*oh/100")
            if c["kb"]:                                                   # zoom animat (Ken Burns): + acosta, - allunya
                k3, D = abs(c["kb"]) / 100, max(dur(c), 0.1)
                ex = f"(1+{k3:.4f}*t/{D:.3f})" if c["kb"] > 0 else f"(1+{k3:.4f}*(1-t/{D:.3f}))"
                f.append(f"scale=w='trunc(iw*{ex}/2)*2':h='trunc(ih*{ex}/2)*2':eval=frame:flags=bilinear")
                f.append(f"crop={W}:{H}:(iw-ow)/2:(ih-oh)/2")
            if c["text"].strip():
                fnt = text_font_file(c) or font
                if fnt:
                    name = f"t{k}.txt"
                    (Path(tmp) / name).write_text(text_transform(c["text"], c.get("tcase", "")), encoding="utf8")
                    f.append(drawtext_filter(c, W, H, fnt, name, d))
                else:
                    warns.append("No s'ha trobat cap tipografia: els textos no s'han inclòs.")
            f.append("format=yuva420p")
            if c["ck"]:
                f.append(f"colorkey={c['ck']}:{c['cks']:.3f}:0.1")
            if c.get("op", 1.0) < 1:
                f.append(f"colorchannelmixer=aa={c['op']:.3f}")
            if c["fi"] > 0: f.append(f"fade=t=in:st=0:d={c['fi']}:alpha=1")
            if c["fo"] > 0: f.append(f"fade=t=out:st={max(0, d - c['fo']):.3f}:d={c['fo']}:alpha=1")
            parts.append(f"[{k}:v]{','.join(f)},setpts=PTS+{c['s']:.3f}/TB[v{k}]")
            parts.append(f"[{cur}][v{k}]overlay=eof_action=pass:enable='between(t,{c['s']:.3f},{end(c):.3f})'[o{k}]")
            cur = f"o{k}"
        if c["au"]:
            a = ["asetpts=PTS-STARTPTS"]
            if c["dn"]:
                a.append("afftdn=nr=12:nf=-40")
            if c["voice"]:
                a += ["highpass=f=80", "acompressor=threshold=0.125:ratio=3:attack=10:release=150:makeup=2"]
            if c["norm"]:
                a.append("dynaudnorm=f=150:g=15")
            a += atempo(c["speed"]) + [f"volume={c['vol']:.3f}"]
            if c["fi"] > 0: a.append(f"afade=t=in:st=0:d={c['fi']}")
            if c["fo"] > 0: a.append(f"afade=t=out:st={max(0, d - c['fo']):.3f}:d={c['fo']}")
            ms = int(round(c["s"] * 1000))
            parts.append(f"[{k}:a]{','.join(a)},aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{k}]")
            audio_labels.append(f"[a{k}]")
    if video and wm and wm.get("on") and os.path.exists(wm.get("path", "")):          # marca d'aigua sobre tot el vídeo
        k = len(inputs)
        inputs.append(["-loop", "1", "-t", f"{tot:.3f}", "-i", wm["path"]])
        pos = {"tl": "20:20", "tr": "W-w-20:20", "bl": "20:H-h-20"}.get(wm["pos"], "W-w-20:H-h-20")
        parts.append(f"[{k}:v]scale={max(16, int(W * wm['size'] / 100)) // 2 * 2}:-2,format=yuva420p,colorchannelmixer=aa={wm['op']:.2f}[wmk]")
        parts.append(f"[{cur}][wmk]overlay={pos}:eof_action=pass[owm]")
        cur = "owm"
    a, b = (max(0.0, rng[0]), min(tot, rng[1])) if rng else (0.0, tot)
    if b - a < 0.05:                                                  # rang buit o invàlid: s'exporta tot
        a, b = 0.0, tot
    trimmed = (a, b) != (0.0, tot)
    if video:
        cut = f",trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS" if trimmed else ""
        parts.append(f"[{cur}]format=yuv420p{cut}[vout]")
    if audio_labels:
        tail = "alimiter=limit=0.97" + (",loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" if loud else "")
        cut = f"atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS" if trimmed else f"atrim=end={tot:.3f}"
        parts.append("".join(audio_labels) + f"amix=inputs={len(audio_labels)}:duration=longest:normalize=0,{tail},{cut},apad=whole_dur={b - a:.3f}[aout]")   # el silenci final compta: l'àudio dura com el projecte
    else:
        parts.append(f"anullsrc=r=48000:cl=stereo,atrim=end={b - a:.3f}[aout]")
    return ";".join(parts), inputs, b - a, sorted(set(warns))


def ffmpeg_args(graph: str, inputs: list, tot: float, tmp: str, vargs, aargs: list, quality: str, out: str) -> list:
    """Línia d'ordres completa d'FFmpeg per a una exportació (separada de la UI perquè sigui comprovable)."""
    a = ["-y", "-hide_banner", "-nostdin", "-progress", "pipe:1", "-nostats"] + [x for i in inputs for x in i]
    if len(graph) > 12000:                                           # límit de línia d'ordres: el graf va a un fitxer
        (Path(tmp) / "graph.txt").write_text(graph, encoding="utf8")
        a += ["-filter_complex_script", "graph.txt"]
    else:
        a += ["-filter_complex", graph]
    a += (["-map", "[vout]"] if vargs else []) + ["-map", "[aout]"]
    a += [x.replace("{q}", str(QUAL[quality])) for x in (vargs or [])] + list(aargs) + ["-t", f"{tot:.3f}", out]
    return a
