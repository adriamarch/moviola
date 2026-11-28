"""Model de clip (un clip és un diccionari): valors per defecte, propietats i funcions de temps."""
from __future__ import annotations

import uuid
from pathlib import Path

from .config import IMAGE_MAX, MIN_CLIP, NV, TRACKS
from .presets import COLOR_RE, KEY_COLORS, TEXT_ALIGN, TEXT_ANIM_IN, TEXT_CASE, TEXT_FONTS, TEXT_POS
from ..ui.inspector_spec import INSPECTOR


CLIP_DEF = dict(speed=1.0, vol=1.0, br=0.0, ct=1.0, sat=1.0, fi=0.0, fo=0.0, text="", tsize=60, tcol="white", tpos="bottom", op=1.0, au=True, name="", s=0.0, i=0.0,
                zoom=1.0, sx=1.0, sy=1.0, px=0.0, py=0.0, rot=0.0, fh=False, fv=False,
                hue=0.0, gam=1.0, temp=0.0, blur=0.0, sharp=0.0, vig=0.0, tbox=False, dn=False, voice=False, ttl=False, tx=0.0, ty=0.0, tfont="sans", tbold=False, tal="center", tsh=False,
                cl=0.0, cr=0.0, ctp=0.0, cbt=0.0, ck="", cks=0.3, kb=0.0, norm=False,
                pix=0.0, grain=0.0, neg=False,
                tocol="", tow=1.0, tbcol="", tbop=.55, tbpad=1.0, tshd=1.0, tpa=1.0, tlh=0.0, tcase="", tin="none", tout="none", tad=.5, tff="", img=False, sub=False)


RESETTABLE = ("speed", "vol", "br", "ct", "sat", "fi", "fo", "text", "tsize", "tcol", "tpos", "tx", "ty", "tfont", "tbold", "tal", "tsh", "op",
              "zoom", "sx", "sy", "px", "py", "rot", "fh", "fv", "hue", "gam", "temp", "blur", "sharp", "vig", "tbox", "dn", "voice",
              "cl", "cr", "ctp", "cbt", "ck", "cks", "kb", "norm", "pix", "grain", "neg",
              "tocol", "tow", "tbcol", "tbop", "tbpad", "tshd", "tpa", "tlh", "tcase", "tin", "tout", "tad", "tff")


WM_DEF = dict(on=False, path="", pos="br", size=15, op=.8)                                    # marca d'aigua del projecte


WM_POS = {"Baix dreta": "br", "Baix esquerra": "bl", "Dalt dreta": "tr", "Dalt esquerra": "tl"}


LOOK_KEYS = ("br", "ct", "sat", "hue", "gam", "temp", "blur", "sharp", "vig")                  # el que toca un "look"


FX_VIS = LOOK_KEYS + ("op", "zoom", "sx", "sy", "px", "py", "rot", "fh", "fv", "cl", "cr", "ctp", "cbt", "ck", "kb", "pix", "grain", "neg")                             # efectes visibles (etiqueta "fx")


FX_KEYS = FX_VIS + ("cks", "vol", "dn", "voice", "norm")                                                      # el que copia / enganxa "Copia els efectes"


CHECKS = {                                                                                     # caselles de l'inspector: secció -> [(etiqueta, clau)]
    "Àudio": (("Redueix el soroll", "dn"), ("Millora la veu", "voice"), ("Normalitza el volum", "norm")),
    "Transformació": (("Emmirallat horitzontal", "fh"), ("Emmirallat vertical", "fv")),
    "Text": (("Requadre de fons", "tbox"), ("Negreta", "tbold"), ("Ombra", "tsh")),
    "Efectes": (("Negatiu (colors invertits)", "neg"),),
}


BOOLS = ("au", "ttl", "img", "sub") + tuple(k for rows in CHECKS.values() for _, k in rows)


CROP_MIN = 2.0                                                                                 # % mínim de la imatge que sempre es veu en retallar


def crop_box(c: dict) -> tuple:
    """(x, y, amplada, alçada) del retall com a fraccions 0-1 de la font; mai buit ni fora de la imatge, passin els marges que passin."""
    fw = min(1.0, max(CROP_MIN / 100, 1 - (c["cl"] + c["cr"]) / 100))
    fh = min(1.0, max(CROP_MIN / 100, 1 - (c["ctp"] + c["cbt"]) / 100))
    return min(c["cl"] / 100, 1 - fw), min(c["ctp"] / 100, 1 - fh), fw, fh


def has_fx(c: dict) -> bool:
    return any(c.get(k, CLIP_DEF[k]) != CLIP_DEF[k] for k in FX_VIS)


def dur(c: dict) -> float: return (c["o"] - c["i"]) / c["speed"]


def end(c: dict) -> float: return c["s"] + dur(c)


def is_video(c: dict) -> bool: return c["tr"] < NV


def tcode(t: float, fps: int = 30) -> str:
    fr = int(round(max(0, t) * fps))
    sec, f = divmod(fr, int(fps)); m, sec = divmod(sec, 60); h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}:{f:02d}"


def short_t(t: float) -> str:
    m, s = divmod(int(max(0, t) + .5), 60); h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def new_id() -> str: return uuid.uuid4().hex[:10]


def new_clip(path: str, info: dict, tr: int, s: float, **kw) -> dict:
    c = dict(CLIP_DEF)
    img = bool(info.get("image"))
    c.update(id=new_id(), path=path, name=Path(path).name, tr=tr, s=max(0.0, s), o=info["dur"],
             dur=IMAGE_MAX if img else info["dur"], au=False if img else info["audio"], img=img)
    c.update(kw)
    return c


def fix_clip(c: dict) -> dict:
    """Valida i completa un clip carregat d'un projecte (versions antigues o fitxers manipulats)."""
    d = dict(CLIP_DEF); d.update(c)
    for _t, fields in INSPECTOR:                                      # tots els camps numèrics dins del seu rang
        for _l, k, lo, hi, *_ in fields:
            try:
                d[k] = min(hi, max(lo, float(d[k])))
            except (TypeError, ValueError):
                d[k] = CLIP_DEF[k]
    for k in BOOLS:
        d[k] = bool(d[k])
    d["ck"] = d["ck"] if d["ck"] in KEY_COLORS.values() else ""
    d.setdefault("id", new_id())
    d["name"] = d["name"] or Path(d["path"]).name
    d["dur"] = float(d.get("dur") or d["o"])
    if d["img"]:                                                      # una foto no té final: es pot allargar lliurement
        d["dur"], d["au"] = max(d["dur"], IMAGE_MAX), False
    d["speed"] = min(4.0, max(.25, float(d["speed"])))
    d["tr"] = max(0, min(len(TRACKS) - 1, int(d["tr"])))
    d["s"] = max(0.0, float(d["s"]))
    d["op"] = min(1.0, max(0.0, float(d["op"])))
    d["tcol"] = d["tcol"] if COLOR_RE.match(str(d["tcol"])) else "white"
    for k in ("tocol", "tbcol"):                                      # "" = automàtic
        d[k] = d[k] if (d[k] == "" or COLOR_RE.match(str(d[k]))) else ""
    d["tcase"] = d["tcase"] if d["tcase"] in TEXT_CASE.values() else ""
    for k in ("tin", "tout"):
        d[k] = d[k] if d[k] in TEXT_ANIM_IN.values() else "none"
    d["tff"] = d["tff"] if isinstance(d["tff"], str) else ""
    d["tpos"] = d["tpos"] if d["tpos"] in TEXT_POS.values() else "bottom"
    d["tfont"] = d["tfont"] if d["tfont"] in TEXT_FONTS.values() else "sans"
    d["tal"] = d["tal"] if d["tal"] in TEXT_ALIGN.values() else "center"
    d["i"] = max(0.0, float(d["i"]))
    minlen = MIN_CLIP * d["speed"]
    d["o"] = min(max(d["i"] + minlen, float(d["o"])), max(d["dur"], minlen))      # la sortida mai supera el fitxer
    d["i"] = max(0.0, min(d["i"], d["o"] - minlen))
    return d
