"""Llistes d'opcions i estils predefinits: looks, colors, tipografies, animacions i estils de text."""
from __future__ import annotations

import re


KEY_COLORS = {"Cap": "", "Verd": "0x00ff00", "Blau": "0x0000ff"}                               # colors de croma (pantalla verda / blava)


LOOKS = {
    "Sense look": {},
    "Cinema": dict(ct=1.15, sat=.9, temp=.15, vig=.35, gam=.95),
    "Vintage": dict(sat=.7, ct=1.1, temp=.35, vig=.5, br=.03, hue=-8),
    "Blanc i negre": dict(sat=0, ct=1.2, vig=.2),
    "Fred": dict(temp=-.4, sat=.95, ct=1.05),
    "Càlid": dict(temp=.4, sat=1.1),
    "Viu": dict(sat=1.5, ct=1.12, sharp=.6),
    "Somni": dict(blur=2.0, br=.05, sat=1.1, ct=.95),
    "Drama": dict(ct=1.3, sat=.8, gam=.9, vig=.5, br=-.02),
    "Brillant": dict(br=.08, ct=1.05, sat=1.25, gam=1.1),
    "Mat (apagat)": dict(ct=.85, sat=.8, br=.04, gam=1.1),
    "Nit": dict(temp=-.5, br=-.1, ct=1.15, sat=.8, vig=.4, gam=.85),
    "Cian i taronja": dict(temp=.25, hue=-6, sat=1.25, ct=1.12, vig=.2),
    "Nostàlgia": dict(sat=.6, temp=.25, ct=.95, br=.05, vig=.45, blur=.5),
}


TEXT_COLORS = {"Blanc": "white", "Groc": "0xffd60a", "Negre": "black", "Vermell": "0xff453a", "Verd": "0x30d158", "Blau": "0x0a84ff"}


TEXT_POS = {"Baix": "bottom", "Centre": "center", "Dalt": "top"}


TEXT_FONTS = {"Sans": "sans", "Serif": "serif", "Monoespaiada": "mono", "Impact": "impact", "Arial Black": "black", "Georgia": "georgia",
              "Verdana": "verdana", "Trebuchet": "trebuchet"}


TEXT_CASE = {"Tal com l'has escrit": "", "MAJÚSCULES": "upper", "minúscules": "lower", "Primera Lletra Majúscula": "title"}


TEXT_ANIM_IN = {"Cap": "none", "Fosa": "fade", "Puja (des de baix)": "up", "Baixa (des de dalt)": "down",
                "Des de l'esquerra": "left", "Des de la dreta": "right"}


TEXT_ANIM_OUT = {"Cap": "none", "Fosa": "fade", "Puja (cap amunt)": "up", "Baixa (cap avall)": "down",
                 "Cap a l'esquerra": "left", "Cap a la dreta": "right"}


COLOR_RE = re.compile(r"^(0x[0-9a-fA-F]{6}|white|black)$")


TEXT_SLIDE_X, TEXT_SLIDE_Y = .15, .12                                 # recorregut de les animacions (fracció de l'ample / alt del llenç)


TEXT_STYLE_KEYS = ("tsize", "tcol", "tpos", "tx", "ty", "tfont", "tff", "tbold", "tal", "tsh", "tbox", "tocol", "tow", "tbcol", "tbop", "tbpad",
                   "tshd", "tpa", "tlh", "tcase", "tin", "tout", "tad")


TEXT_STYLES = {                                                       # estils d'un clic (el text i la posició manual no es toquen)
    "Per defecte": {},
    "Títol gran": dict(tsize=130, tpos="center", tbold=True, tsh=True, tow=1.5, tin="fade", tout="fade", tad=.8),
    "Subtítol de pel·lícula": dict(tsize=48, tpos="bottom", tow=1.5, tsh=True),
    "Subtítol amb fons": dict(tsize=46, tpos="bottom", tbox=True, tbop=.7, tow=0),
    "Tercer inferior": dict(tsize=54, tpos="bottom", tal="left", tbold=True, tbox=True, tbcol="0x0a84ff", tbop=.92, tbpad=1.3, tow=0,
                            ty=-6, tin="left", tout="left", tad=.6),
    "Neó": dict(tsize=110, tpos="center", tbold=True, tcol="0x00f5ff", tocol="0x0066ff", tow=2.5, tsh=True, tshd=1.5, tin="fade", tout="fade"),
    "Terminal": dict(tsize=50, tpos="bottom", tfont="mono", tcol="0x30d158", tbox=True, tbcol="0x000000", tbop=.85, tow=0, tal="left"),
    "Elegant (serif)": dict(tsize=85, tpos="center", tfont="serif", tow=.6, tsh=True, tin="fade", tout="fade", tad=1.0),
    "Vídeo curt (groc)": dict(tsize=105, tpos="center", tbold=True, tcol="0xffd60a", tow=3, tcase="upper", tsh=True, tin="up", tout="fade", tad=.35),
    "Crèdits": dict(tsize=62, tpos="center", tfont="serif", tlh=25, tin="up", tout="up", tad=1.0),
}


TEXT_ALIGN = {"Centre": "center", "Esquerra": "left", "Dreta": "right"}


TEXT_FAMILIES = {"sans": ["Arial", "Helvetica", "DejaVu Sans"], "serif": ["Times New Roman", "Georgia", "DejaVu Serif"],
                 "mono": ["Courier New", "Menlo", "DejaVu Sans Mono"], "impact": ["Impact", "Haettenschweiler", "Arial", "DejaVu Sans"],
                 "black": ["Arial Black", "Arial", "DejaVu Sans"], "georgia": ["Georgia", "DejaVu Serif"],
                 "verdana": ["Verdana", "DejaVu Sans"], "trebuchet": ["Trebuchet MS", "DejaVu Sans"]}


TITLE_NOFX = ("br", "ct", "sat", "gam", "hue", "temp", "blur", "sharp", "vig", "cl", "cr", "ctp", "cbt", "ck", "kb", "pix", "grain", "neg",
              "zoom", "sx", "sy", "px", "py", "rot", "fh", "fv")      # un clip de text només porta text (+ fades i opacitat)


TITLE_DUR = 1800.0                                                    # durada màxima d'un clip de text (s)
