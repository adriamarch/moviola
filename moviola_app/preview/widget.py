"""Visor de previsualització (classe principal: senyals, estat i construcció)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core.clip_model import WM_DEF
from .crop import PreviewCropMixin
from .interaction import PreviewInteractionMixin
from .render import PreviewRenderMixin


class Preview(PreviewCropMixin, PreviewRenderMixin, PreviewInteractionMixin, QWidget):
    """Visor propi: compon totes les pistes de vídeo (V1 a sota, V3 a dalt) amb els mateixos efectes que l'exportació
    (color, retall, zoom, posició, rotació, emmirallat, desenfocament, vinyeta, croma, text, opacitat, fades i marca d'aigua)."""

    QUALITY = {"Alta": 1280, "Mitjana": 854, "Baixa": 480}               # ample màxim de composició (px)

    zoomed = Signal(float, bool)                                          # factor, True = mida del text

    add_text = Signal(float, float)                                       # desplaçament X / Y (% del llenç) on s'ha fet clic dret

    xform = Signal(object, dict, str)                                     # id del clip, propietats, fase: begin / drag / end / set

    reset_view = Signal()

    crop_edit = Signal(object, dict, str)                                 # retall: id del clip, marges {cl, cr, ctp, cbt} en %, fase: begin / drag / set / end

    crop_exit = Signal(bool)                                              # retall: True = aplica (Retorn), False = cancel·la (Esc)

    crop_request = Signal()                                               # «Retalla el vídeo…» del menú del botó dret

    picked = Signal(object, bool)                                         # id del clip clicat (None = res) i si és additiu (Ctrl / Maj)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(320, 180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.frames: dict = {}                                            # pista -> últim fotograma (QImage)
        self.vids: dict = {}                                              # pista -> clip visible ara
        self.t, self.size_px, self.wm = 0.0, (1920, 1080), dict(WM_DEF)
        self.guides = self.bypass = False                                 # guies de composició · veure l'original sense efectes
        self.maxw = self.QUALITY["Alta"]
        self._wm_cache = (None, None)
        self._vig: dict = {}
        self._mode = None
        self.snap_lines: list = []                                            # línies de guia quan el clip toca el llenç
        self.hot = self.grab_i = None                                         # tirador sota el ratolí · tirador que s'arrossega (0-3 cantonades, 4-7 vores, 8 rotació)
        self.badge = None                                                     # (text, punt) indicador mentre s'arrossega
        self.sel_ids: set = set()
        self.crop_mode, self.crop_id, self._crop, self.crop_hot = False, None, None, None   # mode de retall (vegeu crop.py)
        self.live = False                                                 # reproduint: les animacions del text es veuen sempre
        self.setMouseTracking(True)
        self.setToolTip("Text: arrossega'l pel visor per col·locar-lo\n"
                        "Cantonada: amplia / redueix (l'oposada es queda fixa) · Maj: estira lliurement · Alt: des del centre\n"
                        "Vora: estira només aquest costat · Cercle: gira (Maj: de 15° en 15°) · Dins: mou (Maj: en un sol eix)\n"
                        "Clic sobre un clip: el selecciona (el de més amunt) · Ctrl / Maj + clic: afegeix o treu de la selecció · Ctrl: sense imant · Roda: zoom · Maj+roda: mida del text · Doble clic: restableix · Clic dret: més opcions")

    HANDLE_R, ROT_OFF, MIN_EDGE = 12, 30, 44

    SNAP_PX = 9                                                           # distància (px) a la qual el clip «s'enganxa» a les vores

    Z_MIN, Z_MAX = .25, 4.0
