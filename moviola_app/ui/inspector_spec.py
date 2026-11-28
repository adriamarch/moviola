"""Definició de l'inspector (seccions i camps) i taules de claus que reutilitzen els menús."""
from __future__ import annotations

from ..core.presets import TEXT_STYLE_KEYS


# Camps numèrics de l'inspector: (secció, [(etiqueta, clau, mínim, màxim, pas, sufix, decimals)])
INSPECTOR = (
    ("Temps", (("Velocitat", "speed", .25, 4, .05, " ×", 2), ("Fade in", "fi", 0, 10, .1, " s", 1), ("Fade out", "fo", 0, 10, .1, " s", 1))),
    ("Àudio", (("Volum", "vol", 0, 2, .05, "", 2),)),
    ("Imatge", (("Opacitat", "op", 0, 1, .05, "", 2),)),
    ("Transformació", (("Zoom", "zoom", .25, 4, .05, " ×", 2), ("Estirament X", "sx", .25, 4, .05, " ×", 2), ("Estirament Y", "sy", .25, 4, .05, " ×", 2),
                       ("Posició X", "px", -100, 100, 1, " %", 0),
                       ("Posició Y", "py", -100, 100, 1, " %", 0), ("Rotació", "rot", -180, 180, 1, "°", 0))),
    ("Color", (("Brillantor", "br", -.5, .5, .05, "", 2), ("Contrast", "ct", .5, 2, .05, "", 2), ("Saturació", "sat", 0, 3, .05, "", 2),
               ("Matís", "hue", -180, 180, 1, "°", 0), ("Gamma", "gam", .4, 2.5, .05, "", 2), ("Temperatura", "temp", -1, 1, .05, "", 2))),
    ("Retall", (("Esquerra", "cl", 0, 98, 1, " %", 1), ("Dreta", "cr", 0, 98, 1, " %", 1), ("Dalt", "ctp", 0, 98, 1, " %", 1), ("Baix", "cbt", 0, 98, 1, " %", 1))),
    ("Efectes", (("Desenfocament", "blur", 0, 20, .5, "", 1), ("Nitidesa", "sharp", 0, 3, .1, "", 1), ("Vinyeta", "vig", 0, 1, .05, "", 2),
                 ("Zoom animat", "kb", -50, 50, 5, " %", 0), ("Pixelat", "pix", 0, 60, 1, " px", 0),
                 ("Gra de pel·lícula", "grain", 0, 1, .05, "", 2), ("Tolerància croma", "cks", .01, .6, .01, "", 2))),
    ("Text", (("Mida", "tsize", 20, 200, 5, "", 0), ("Desplaçament X", "tx", -60, 60, 1, " %", 0), ("Desplaçament Y", "ty", -60, 60, 1, " %", 0),
              ("Interlineat", "tlh", -30, 100, 5, " %", 0), ("Opacitat del text", "tpa", 0, 1, .05, "", 2))),
    ("Text · contorn i fons", (("Gruix del contorn", "tow", 0, 5, .25, " ×", 2), ("Distància de l'ombra", "tshd", 0, 4, .25, " ×", 2),
                              ("Opacitat del requadre", "tbop", 0, 1, .05, "", 2), ("Marge del requadre", "tbpad", 0, 4, .25, " ×", 2))),
    ("Text · animació", (("Durada de l'animació", "tad", .1, 3, .1, " s", 1),)),
)


SEC_OPEN = ("Temps", "Àudio", "Text")                                 # seccions obertes al principi


SEC_EXTRA = {"Text": ("tcol", "tpos", "tfont", "tal", "tcase", "tff"), "Efectes": ("ck",)}


SEC_FOR = {"text": ("Temps", "Text", "Text · contorn i fons", "Text · animació"), "audio": ("Temps", "Àudio")}   # què té sentit per a cada tipus de clip


# Paràmetres numèrics (etiqueta, mínim, màxim, pas, sufix, decimals) a partir de l'inspector: els menús Text i Efectes els reutilitzen
PARAM = {k: (lab, lo, hi, st, suf, dec) for _t, fields in INSPECTOR for lab, k, lo, hi, st, suf, dec in fields}


COLOR_KEYS = ("br", "ct", "sat", "hue", "gam", "temp")


IMG_KEYS = ("blur", "sharp", "vig", "grain", "pix")


XF_RESET = ("zoom", "sx", "sy", "px", "py", "rot", "fh", "fv")


CROP_PRESETS = (("Barres de cinemascope (2,39:1, fonts 16:9)", 12.8), ("Barres panoràmiques (1,85:1, fonts 16:9)", 2.0))


TEXT_SIZES = (36, 48, 60, 80, 110, 150)


USER_STYLE_KEYS = tuple(k for k in TEXT_STYLE_KEYS)
