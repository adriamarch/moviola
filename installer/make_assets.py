"""Genera les imatges de l'instal·lador (Windows, macOS, Linux) amb la mateixa identitat visual que l'app.

Només necessita Pillow i NumPy:   python installer/make_assets.py
Les imatges ja generades es guarden a installer/assets/ (no cal tornar-les a fer per compilar).
"""
from __future__ import annotations

import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent / "assets"
OUT.mkdir(exist_ok=True)

C = dict(bg0="#0b0d11", bg1="#111318", bg2="#171a20", bg3="#1f232b", line="#252932", text="#eceef2",
         muted="#9aa1ad", faint="#626977", accent="#ff7a1a", accent_hi="#ffa04d")
TRACKS = ["#8b7cf6", "#6c7ef4", "#4c9aff", "#2dd4a7", "#22c3b5", "#4ade80"]

FONT_DIRS = ["/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts"]


def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    for d in FONT_DIRS:
        for name in (f"Inter-{weight}.otf", "DejaVuSans-Bold.ttf" if weight != "Regular" else "DejaVuSans.ttf", "segoeuib.ttf"):
            p = Path(d) / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def rgb(h: str, a: int = 255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def make_logo(s: int = 256) -> Image.Image:
    """Mateix logotip que moviola_app/ui/theme.py (copiat perquè aquest script no depèn de PySide6)."""
    k = 4
    S = s * k
    g = Image.new("RGB", (s, s))
    px = g.load()
    for y in range(s):
        for x in range(s):
            t = (x + y) / (2 * s)
            px[x, y] = (int(249 - 10 * t), int(115 - 47 * t), int(22 + 68 * t))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], S // 4, fill=255)
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(g, mask=mask.resize((s, s), Image.Resampling.LANCZOS))
    fg = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(fg)
    d.polygon([(S * .39, S * .22), (S * .39, S * .60), (S * .71, S * .41)], fill=255)
    d.rounded_rectangle([S * .2, S * .70, S * .8, S * .76], S * .03, fill=255)
    out.paste((255, 255, 255, 255), (0, 0), fg.resize((s, s), Image.Resampling.LANCZOS))
    return out


def gradient(w, h, top, bottom) -> Image.Image:
    t = np.linspace(0, 1, h)[:, None, None]
    a, b = np.array(rgb(top)[:3], float), np.array(rgb(bottom)[:3], float)
    arr = (a + (b - a) * t).repeat(w, axis=1)
    return Image.fromarray(arr.astype("uint8"), "RGB").convert("RGBA")


def glow(img: Image.Image, cx, cy, r, color, strength=.5) -> None:
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    alpha = np.clip(1 - d, 0, 1) ** 2 * strength
    layer = Image.new("RGBA", (w, h), rgb(color)[:3] + (0,))
    layer.putalpha(Image.fromarray((alpha * 255).astype("uint8"), "L"))
    img.alpha_composite(layer)


def tracked(d: ImageDraw.ImageDraw, xy, text, f, fill, spacing=0.0, anchor="l"):
    """Text amb espaiat entre lletres; anchor 'm' = centrat respecte a x."""
    widths = [d.textlength(c, font=f) + spacing for c in text]
    total = sum(widths) - spacing
    x, y = xy
    if anchor == "m":
        x -= total / 2
    for c, w in zip(text, widths):
        d.text((x, y), c, font=f, fill=fill)
        x += w
    return total


def timeline(img: Image.Image, x0, y0, w, rows, rh, gap, seed=7, alpha=150) -> None:
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(rows):
        x, y = x0, y0 + i * (rh + gap)
        while x < x0 + w:
            cw = rnd.randint(int(w * .12), int(w * .38))
            cw = min(cw, x0 + w - x)
            if rnd.random() > .22:
                d.rounded_rectangle([x, y, x + cw, y + rh], rh // 3, fill=rgb(TRACKS[i % 6], alpha))
            x += cw + rnd.randint(int(gap * 1.5), int(w * .06))


# ---------------------------------------------------------------- Windows: imatge gran de benvinguda / final
def wizard_large(w=328, h=604) -> Image.Image:
    S = 2
    W, H = w * S, h * S
    img = gradient(W, H, C["bg0"], C["bg2"])
    glow(img, W * .5, H * .2, W * .95, C["accent"], .42)
    glow(img, W * .1, H * .95, W * .8, "#4c9aff", .12)
    d = ImageDraw.Draw(img, "RGBA")
    logo = make_logo(int(W * .46))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))                                       # ombra suau sota el logotip
    glow(sh, W * .5, H * .2 + logo.height * .55, logo.width * .85, "#000000", .55)
    img.alpha_composite(sh)
    img.alpha_composite(logo, (int(W * .5 - logo.width / 2), int(H * .12)))
    name_y = int(H * .12 + logo.height + H * .055)
    f1 = font("ExtraBold", int(W * .105))
    tw = sum(d.textlength(c, font=f1) + W * .012 for c in "MOVIOLA") - W * .012            # només per mesurar
    pro_f = font("Bold", int(W * .05))
    pill_w, pill_h, gap = int(W * .15), int(W * .075), int(W * .03)
    x0 = W / 2 - (tw + gap + pill_w) / 2
    tracked(d, (x0, name_y), "MOVIOLA", f1, rgb(C["text"]), spacing=W * .012)
    px0, py0 = x0 + tw + gap, name_y + int(W * .02)
    d.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], pill_h // 2, fill=rgb(C["accent"]))
    d.text((px0 + pill_w / 2, py0 + pill_h / 2 + 1), "PRO", font=pro_f, fill=rgb("#1a0f06"), anchor="mm")
    sub = font("SemiBold", int(W * .04))
    tracked(d, (W / 2, name_y + int(W * .17)), "EDITOR DE VÍDEO MULTIPISTA", sub, rgb(C["muted"]), spacing=W * .012, anchor="m")
    d.line([W * .3, name_y + int(W * .3), W * .7, name_y + int(W * .3)], fill=rgb(C["accent"], 120), width=S * 2)
    timeline(img, int(W * .08), int(H * .70), int(W * .84), 6, int(H * .022), int(H * .012))
    d.rectangle([0, int(H * .70) - H * .03, W, int(H * .70) - H * .03 + 1], fill=rgb(C["line"], 0))
    ph = int(W * .26)                                                                      # capçal de reproducció
    d.rectangle([ph, int(H * .67), ph + S * 2, int(H * .70) + 6 * (int(H * .022) + int(H * .012))], fill=rgb("#ff4d4d"))
    d.polygon([(ph - S * 4, int(H * .67)), (ph + S * 6, int(H * .67)), (ph + S, int(H * .67) + S * 9)], fill=rgb("#ff4d4d"))
    return img.resize((w, h), Image.Resampling.LANCZOS).convert("RGB")


def wizard_small(s: int) -> Image.Image:
    return make_logo(s)


# ---------------------------------------------------------------- macOS: fons del DMG (clar: les etiquetes del Finder són fosques)
def dmg_background(scale=1) -> Image.Image:
    w, h, S = 660, 400, 2 * scale
    W, H = w * S, h * S
    img = gradient(W, H, "#fbf8f4", "#efe9e1")
    glow(img, W * .5, -H * .1, W * .8, C["accent"], .22)
    d = ImageDraw.Draw(img, "RGBA")
    d.text((W / 2, 52 * S), "Instal·la Moviola Pro", font=font("ExtraBold", 26 * S), fill=rgb("#1a1410"), anchor="mm")
    d.text((W / 2, 80 * S), "Editor de vídeo multipista", font=font("Medium", 13 * S), fill=rgb("#7a6f63"), anchor="mm")
    y = 200 * S                                                                             # fletxa entre les dues icones
    x1, x2 = 262 * S, 398 * S
    d.line([x1, y, x2 - 10 * S, y], fill=rgb(C["accent"]), width=5 * S)
    d.polygon([(x2, y), (x2 - 22 * S, y - 15 * S), (x2 - 22 * S, y + 15 * S)], fill=rgb(C["accent"]))
    pill = [W / 2 - 205 * S, 330 * S, W / 2 + 205 * S, 362 * S]
    d.rounded_rectangle(pill, 16 * S, fill=rgb("#ffffff", 190), outline=rgb("#e6ddd2"), width=S)
    d.text((W / 2, 346 * S), "Arrossega Moviola a la carpeta Aplicacions", font=font("SemiBold", 13 * S), fill=rgb("#3a332b"), anchor="mm")
    return img.resize((w * scale, h * scale), Image.Resampling.LANCZOS).convert("RGB")


def main() -> None:
    big = wizard_large(328, 604)
    for sz in ((164, 302), (246, 453), (328, 604)):
        big.resize(sz, Image.Resampling.LANCZOS).save(OUT / f"wizard_{sz[0]}x{sz[1]}.png")
    for s in (55, 83, 110):
        wizard_small(s).save(OUT / f"wizard_small_{s}.png")
    logo = make_logo(1024)
    logo.save(OUT / "moviola.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])
    logo.save(OUT / "moviola.icns")
    logo.resize((512, 512), Image.Resampling.LANCZOS).save(OUT / "moviola.png")
    dmg_background(1).save(OUT / "dmg_background.png")
    dmg_background(2).save(OUT / "dmg_background@2x.png")
    print("Fet:", ", ".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
