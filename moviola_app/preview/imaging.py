"""Conversions QImage <-> PIL i tipografies carregades des de fitxer."""
from __future__ import annotations

import os

from PIL import Image
from PySide6.QtGui import QFontDatabase, QImage

from ..core.clip_model import LOOK_KEYS


def qimg_to_pil(img: QImage) -> Image.Image:
    img = img.convertToFormat(QImage.Format.Format_RGBA8888)
    return Image.frombuffer("RGBA", (img.width(), img.height()), bytes(img.constBits()), "raw", "RGBA", img.bytesPerLine(), 1)


def pil_to_qimg(im: Image.Image) -> QImage:
    im = im.convert("RGBA")
    q = QImage(im.tobytes(), im.width, im.height, im.width * 4, QImage.Format.Format_RGBA8888)
    return q.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)          # còpia: no depèn del buffer de PIL


GRADE_KEYS = LOOK_KEYS + ("pix", "grain", "neg")


_CUSTOM_FAMILY: dict = {}


def custom_family(path: str) -> str | None:
    """Família d'una tipografia carregada des d'un fitxer .ttf / .otf (es carrega un sol cop)."""
    if path not in _CUSTOM_FAMILY:
        fam = None
        if os.path.isfile(path):
            fid = QFontDatabase.addApplicationFont(path)
            fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            fam = fams[0] if fams else None
        _CUSTOM_FAMILY[path] = fam
    return _CUSTOM_FAMILY[path]
