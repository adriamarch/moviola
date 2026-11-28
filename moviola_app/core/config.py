"""Constants globals: rutes, pistes de la línia de temps, límits i extensions de fitxer."""
from __future__ import annotations

import os
from pathlib import Path

import imageio_ffmpeg


APP = "Moviola Pro"


VERSION = "7.5"


HEADLESS = bool(os.environ.get("MOVIOLA_HEADLESS"))          # sense reproductors (tests / servidors)


DATA_DIR = Path(os.environ.get("MOVIOLA_HOME") or Path.home() / ".moviola")


LOG_FILE = DATA_DIR / "moviola.log"


AUTOSAVE_FILE = DATA_DIR / "recuperacio.json"


AUTOSAVE_SECS = 60


MAX_RECENT = 8


UNDO_LEVELS = 100


FF = imageio_ffmpeg.get_ffmpeg_exe()


NO_WINDOW = 0x08000000 if os.name == "nt" else 0              # evita la finestra negra de consola a Windows


HDR, RH, TH = 124, 30, 56                                     # amplada capçalera, alçada regle, alçada pista


TRACKS = ["V3", "V2", "V1", "A1", "A2", "A3"]


NV = 3                                                        # pistes 0..2 = vídeo (0 a dalt de tot), 3..5 = àudio


MAX_AUDIO = len(TRACKS) - NV + 1                              # reproductors d'àudio simultanis a la previsualització


MIN_CLIP = 0.1                                                # durada mínima d'un clip en retallar (s)


IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")                       # fotos: es tracten com a clips de vídeo estàtics


IMAGE_DUR = 5.0                                                                            # durada d'una foto en afegir-la a la línia de temps (s)


IMAGE_MAX = 3600.0                                                                         # una foto es pot allargar tant com es vulgui


MEDIA_EXT = ("*.mp4 *.mov *.mkv *.avi *.webm *.m4v *.wmv *.flv *.mpg *.mp3 *.wav *.flac *.m4a *.aac *.ogg *.opus "
             "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff")


def is_image_path(p) -> bool:
    return str(p).lower().endswith(IMG_EXT)


PROJECT_FILTER = "Projecte Moviola (*.moviola)"


ZOOM_MIN, ZOOM_MAX = 4.0, 800.0                               # píxels per segon de la línia de temps
