"""Utilitats de mitjans amb FFmpeg: exploració, miniatures, pics d'àudio, silencis i velocitat."""
from __future__ import annotations

import re
import subprocess
import sys
from array import array

from .config import FF, IMAGE_DUR, NO_WINDOW, is_image_path


def run(args, **kw) -> subprocess.CompletedProcess:
    """Executa FFmpeg i recull la sortida (sense bloquejar per stdin)."""
    return subprocess.run([FF, "-nostdin"] + [str(a) for a in args], capture_output=True, creationflags=NO_WINDOW, **kw)


def probe(path: str) -> dict:
    """Durada, mida i pistes d'un fitxer. dur=0 si no es pot llegir."""
    text = run(["-hide_banner", "-i", path]).stderr.decode(errors="ignore")
    d = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", text)
    vs = re.search(r"Stream #\S+.*?Video: ([^\n]*)", text)
    wh = re.search(r"[, ](\d{2,5})x(\d{2,5})", vs[1]) if vs else None
    if is_image_path(path) and wh is not None:                        # foto: no té durada, se li dóna la per defecte
        return dict(dur=IMAGE_DUR, w=int(wh[1]), h=int(wh[2]), audio=False, video=True, image=True)
    return dict(dur=int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0.0,
                w=int(wh[1]) if wh else 0, h=int(wh[2]) if wh else 0,
                audio=bool(re.search(r"Stream #\S+.*?Audio:", text)),
                video=bool(vs) and "attached pic" not in vs[0] and wh is not None, image=False)


def thumb_png(path: str, info: dict, w: int = 260) -> bytes:
    ss = [] if info.get("image") else ["-ss", f"{min(1.0, info['dur'] / 3):.2f}"]
    r = run([*ss, "-i", path, "-frames:v", "1", "-vf", f"scale={w}:-2",
             "-f", "image2pipe", "-vcodec", "png", "-"])
    return r.stdout if r.returncode == 0 else b""


def peaks_of(path: str, per_sec: int = 100, sr: int = 2000) -> list:
    """Pics d'amplitud (0..1) per dibuixar l'ona. Decodifica a 2 kHz mono."""
    r = run(["-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", sr, "-f", "s16le", "-"])
    a = array("h")
    a.frombytes(r.stdout[:len(r.stdout) // 2 * 2])
    if sys.byteorder == "big":
        a.byteswap()
    n = sr // per_sec
    return [max(max(seg), -min(seg)) / 32768.0 for seg in (a[i:i + n] for i in range(0, len(a) - n + 1, n))]


def find_silences(c: dict, noise: float, min_dur: float) -> list:
    """Intervals de silenci (segons dins del tros de fitxer del clip, relatius a c['i']) detectats amb FFmpeg."""
    span = c["o"] - c["i"]
    r = run(["-hide_banner", "-ss", f"{c['i']:.3f}", "-t", f"{span:.3f}", "-i", c["path"], "-vn",
             "-af", f"silencedetect=noise={noise:g}dB:d={min_dur:g}", "-f", "null", "-"])
    txt = r.stderr.decode(errors="ignore")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", txt)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", txt)]
    if len(starts) > len(ends):
        ends.append(span)
    return [(max(0.0, a), min(span, b)) for a, b in zip(starts, ends) if b > a]


def atempo(speed: float) -> list:
    """FFmpeg només accepta atempo entre 0,5 i 2: s'encadenen filtres."""
    chain = []
    while speed > 2:
        chain.append("atempo=2"); speed /= 2
    while speed < .5:
        chain.append("atempo=0.5"); speed *= 2
    return chain + [f"atempo={speed:.4f}"]
