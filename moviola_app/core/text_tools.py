"""Tipografies, transformacions de text i filtre drawtext d'FFmpeg per als títols."""
from __future__ import annotations

import os
import re

from PySide6.QtGui import QColor

from .clip_model import CLIP_DEF
from .config import DATA_DIR
from .media_tools import run
from .presets import TEXT_SLIDE_X, TEXT_SLIDE_Y, TITLE_DUR


_FONT_FILES = {
    ("sans", False): ("C:/Windows/Fonts/arial.ttf", "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf",
                      "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                      "/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    ("sans", True): ("C:/Windows/Fonts/arialbd.ttf", "/Library/Fonts/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ("serif", False): ("C:/Windows/Fonts/times.ttf", "/Library/Fonts/Times New Roman.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
                       "/usr/share/fonts/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/TTF/DejaVuSerif.ttf",
                       "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"),
    ("serif", True): ("C:/Windows/Fonts/timesbd.ttf", "/Library/Fonts/Times New Roman Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
                      "/usr/share/fonts/dejavu/DejaVuSerif-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf",
                      "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"),
    ("mono", False): ("C:/Windows/Fonts/cour.ttf", "/Library/Fonts/Courier New.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                      "/usr/share/fonts/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
                      "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
    ("mono", True): ("C:/Windows/Fonts/courbd.ttf", "/Library/Fonts/Courier New Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
                     "/usr/share/fonts/dejavu/DejaVuSansMono-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
                     "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"),
}


_FONT_FILES.update({
    ("impact", False): ("C:/Windows/Fonts/impact.ttf", "/Library/Fonts/Impact.ttf", "/System/Library/Fonts/Supplemental/Impact.ttf"),
    ("black", False): ("C:/Windows/Fonts/ariblk.ttf", "/Library/Fonts/Arial Black.ttf", "/System/Library/Fonts/Supplemental/Arial Black.ttf"),
    ("georgia", False): ("C:/Windows/Fonts/georgia.ttf", "/Library/Fonts/Georgia.ttf", "/System/Library/Fonts/Supplemental/Georgia.ttf"),
    ("georgia", True): ("C:/Windows/Fonts/georgiab.ttf", "/Library/Fonts/Georgia Bold.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"),
    ("verdana", False): ("C:/Windows/Fonts/verdana.ttf", "/Library/Fonts/Verdana.ttf", "/System/Library/Fonts/Supplemental/Verdana.ttf"),
    ("verdana", True): ("C:/Windows/Fonts/verdanab.ttf", "/Library/Fonts/Verdana Bold.ttf", "/System/Library/Fonts/Supplemental/Verdana Bold.ttf"),
    ("trebuchet", False): ("C:/Windows/Fonts/trebuc.ttf", "/Library/Fonts/Trebuchet MS.ttf", "/System/Library/Fonts/Supplemental/Trebuchet MS.ttf"),
    ("trebuchet", True): ("C:/Windows/Fonts/trebucbd.ttf", "/Library/Fonts/Trebuchet MS Bold.ttf", "/System/Library/Fonts/Supplemental/Trebuchet MS Bold.ttf"),
})


def font_available(kind: str) -> bool:
    """True si aquest ordinador té el fitxer de la tipografia (les genèriques sans / serif / mono sempre hi són amb alguna alternativa)."""
    return any(os.path.exists(f) for b in (False, True) for f in _FONT_FILES.get((kind, b), ()))


def find_font(kind: str = "sans", bold: bool = False) -> str | None:
    """Fitxer de tipografia per a drawtext (format escapat per a FFmpeg). Si no hi és la variant demanada, la normal o la sans."""
    for key in ((kind, bool(bold)), (kind, False), ("sans", bool(bold)), ("sans", False)):
        for f in _FONT_FILES.get(key, ()):
            if os.path.exists(f):
                return f.replace("\\", "/").replace(":", "\\:")
    return None


def text_font_file(c: dict) -> str | None:
    """Tipografia d'un clip per a drawtext: el fitxer propi (.ttf / .otf) si n'hi ha, i si no la família triada."""
    own = c.get("tff") or ""
    if own and os.path.isfile(own) and "'" not in own:
        return own.replace("\\", "/").replace(":", "\\:")
    return find_font(c.get("tfont", "sans"), c.get("tbold", False))


def text_transform(s: str, mode: str = "") -> str:
    """Text tal com es dibuixa (salts de línia reals, majúscules / minúscules)."""
    s = s.replace("\\n", "\n")
    if mode == "upper":
        return s.upper()
    if mode == "lower":
        return s.lower()
    if mode == "title":
        return re.sub(r"(?<![\w'’])(\w)(\w*)", lambda m: m.group(1).upper() + m.group(2).lower(), s)
    return s


def ff_color(q: QColor) -> str:
    return "0x%02x%02x%02x" % (q.red(), q.green(), q.blue())


def qcolor(v, default: QColor | None = None) -> QColor:
    q = QColor(str(v or "").replace("0x", "#"))
    return q if q.isValid() else (default if default is not None else QColor("white"))


def text_anim(c: dict, t: float, d: float, cw: float = 1.0, ch: float = 1.0):
    """(opacitat, desplaçament X, desplaçament Y) del text a l'instant local t d'un clip de durada d (la mateixa fórmula que usa l'exportació)."""
    a, dx, dy = float(c.get("tpa", 1.0)), 0.0, 0.0
    tin, tout = c.get("tin", "none"), c.get("tout", "none")
    D = max(.05, min(float(c.get("tad", .5)), d / 2)) if d > 0 else .05
    if tin != "none" and t < D:
        p = min(1.0, max(0.0, t / D)); k = (1 - p) ** 3
        a *= p
        dx += {"left": -1, "right": 1}.get(tin, 0) * k * TEXT_SLIDE_X * cw
        dy += {"up": 1, "down": -1}.get(tin, 0) * k * TEXT_SLIDE_Y * ch
    if tout != "none" and t > d - D:
        p = min(1.0, max(0.0, (t - (d - D)) / D)); e = 1 - (1 - p) ** 3
        a *= 1 - p
        dx += {"left": -1, "right": 1}.get(tout, 0) * e * TEXT_SLIDE_X * cw
        dy += {"up": -1, "down": 1}.get(tout, 0) * e * TEXT_SLIDE_Y * ch
    return a, dx, dy


def text_anim_expr(c: dict, d: float, W: int, H: int):
    """Expressions d'FFmpeg (opacitat, desplaçament X, desplaçament Y) equivalents a text_anim(). Cadena buida = no cal."""
    tin, tout = c.get("tin", "none"), c.get("tout", "none")
    D = max(.05, min(float(c.get("tad", .5)), d / 2))
    pin, pout = f"min(1,t/{D:.3f})", f"min(1,max(0,(t-{max(0.0, d - D):.3f})/{D:.3f}))"
    alpha, dx, dy = [], "", ""
    tpa = float(c.get("tpa", 1.0))
    if tpa != 1:
        alpha.append(f"{tpa:.3f}")
    if tin != "none":
        alpha.append(pin)
        sx, sy = {"left": -1, "right": 1}.get(tin, 0), {"up": 1, "down": -1}.get(tin, 0)
        if sx: dx += f"+({sx * TEXT_SLIDE_X * W:.2f})*pow(1-{pin},3)"
        if sy: dy += f"+({sy * TEXT_SLIDE_Y * H:.2f})*pow(1-{pin},3)"
    if tout != "none":
        alpha.append(f"(1-{pout})")
        sx, sy = {"left": -1, "right": 1}.get(tout, 0), {"up": -1, "down": 1}.get(tout, 0)
        if sx: dx += f"+({sx * TEXT_SLIDE_X * W:.2f})*(1-pow(1-{pout},3))"
        if sy: dy += f"+({sy * TEXT_SLIDE_Y * H:.2f})*(1-pow(1-{pout},3))"
    return "*".join(alpha), dx, dy


def drawtext_filter(c: dict, W: int, H: int, fnt: str, textfile: str, d: float) -> str:
    """Filtre drawtext d'un clip (tipografia, color, contorn, requadre, ombra, interlineat i animacions)."""
    g = lambda k: c.get(k, CLIP_DEF[k])
    fs = max(10, int(H * g("tsize") / 1080))
    col = g("tcol") or "white"
    auto = "white" if col == "black" else "black"
    outline, boxc = g("tocol") or auto, g("tbcol") or auto
    ypos = {"top": "h*0.08", "center": "(h-text_h)/2"}.get(g("tpos"), "h-text_h-h*0.08") + f"+({g('ty'):.2f})*h/100"
    xpos = {"left": "w*0.05", "right": "w-text_w-w*0.05"}.get(g("tal"), "(w-text_w)/2") + f"+({g('tx'):.2f})*w/100"
    alpha, dx, dy = text_anim_expr(c, d, W, H)
    bw = int(round(max(1, fs // 22) * g("tow")))
    o = f"drawtext=fontfile='{fnt}':textfile={textfile}:expansion=none:fontsize={fs}:fontcolor={col}"
    if bw > 0:
        o += f":borderw={bw}:bordercolor={outline}@0.8"
    if g("tbox"):
        o += f":box=1:boxcolor={boxc}@{g('tbop'):.2f}:boxborderw={int(round(max(4, fs // 3) * g('tbpad')))}"
    sd = int(round(max(2, fs // 16) * g("tshd")))
    if g("tsh") and sd > 0:
        o += f":shadowx={sd}:shadowy={sd}:shadowcolor=black@0.6"
    if g("tlh"):
        o += f":line_spacing={int(fs * g('tlh') / 100)}"
    if alpha:
        o += f":alpha='{alpha}'"
    return o + f":x='{xpos}{dx}':y='{ypos}{dy}'"


def title_card() -> str | None:
    """Vídeo de fons fix que dóna suport als clips de text. Es genera un sol cop a la carpeta de l'usuari; mai es veu (el clip és transparent)."""
    d = DATA_DIR
    f = d / "title_card.mp4"
    if f.exists() and f.stat().st_size > 1000:
        return str(f)
    try:
        d.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    for codec in (["-c:v", "libx264", "-preset", "ultrafast", "-crf", "40"], ["-c:v", "mpeg4", "-q:v", "20"]):
        r = run(["-y", "-f", "lavfi", "-i", f"color=c=0x2b2b3a:s=640x360:r=5:d={TITLE_DUR:.0f}", *codec, "-pix_fmt", "yuv420p", "-g", "25", str(f)])
        if r.returncode == 0 and f.exists() and f.stat().st_size > 1000:
            return str(f)
        f.unlink(missing_ok=True)
    return None
