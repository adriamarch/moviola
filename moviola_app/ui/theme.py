"""Tema: colors, tipografies, full d'estil (QSS), icones, logotip, paleta fosca i barra de títol."""
from __future__ import annotations

import io
import logging
import os
from string import Template

from PIL import Image, ImageDraw
from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontDatabase, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import QApplication, QWidget

from ..core.config import DATA_DIR


# Tokens de disseny — neutres freds amb una sola veu cromàtica (taronja) perquè el contingut sigui el protagonista
C = dict(bg0="#0b0d11", bg1="#111318", bg2="#171a20", bg3="#1f232b", bg4="#2a2f39", line="#252932",
         text="#eceef2", muted="#9aa1ad", faint="#626977", accent="#ff7a1a", accent_hi="#ffa04d", accent_dim="#3d2412",
         ink="#1a0f06", ok="#34d399", warn="#fbbf24", err="#f87171", playhead="#ff4d4d")


TRACK_COLORS = [QColor(c) for c in ("#8b7cf6", "#6c7ef4", "#4c9aff", "#2dd4a7", "#22c3b5", "#4ade80")]


UI_FONT = "'Segoe UI Variable Text', 'Segoe UI', 'SF Pro Text', 'Inter', 'Cantarell', 'DejaVu Sans'"


MONO_FONT = "'Cascadia Mono', 'SF Mono', 'Consolas', 'DejaVu Sans Mono'"


_UI_FAMILY = None


def ui_family() -> str:
    """Primera família tipogràfica disponible de la pila de la interfície (per al que es dibuixa a mà amb QPainter)."""
    global _UI_FAMILY
    if _UI_FAMILY is None:
        have = set(QFontDatabase.families())
        _UI_FAMILY = next((f for f in ("Segoe UI Variable Text", "Segoe UI", "SF Pro Text", "Inter", "Helvetica Neue", "Cantarell", "DejaVu Sans")
                           if f in have), QApplication.font().family())
    return _UI_FAMILY


QSS_T = Template("""
* { font-family: $ui; font-size: 13px; color: $text; outline: 0; }
QMainWindow { background: $bg0; }
QWidget { background: $bg1; }
QDialog { background: $bg2; }
QSplitter { background: $bg0; }

/* --- menús --- */
QMenuBar { background: $bg1; border-bottom: 1px solid $line; padding: 3px 8px; }
QMenuBar::item { padding: 6px 11px; background: transparent; border-radius: 6px; color: $muted; }
QMenuBar::item:selected, QMenuBar::item:pressed { background: $bg3; color: $text; }
QMenu { background: $bg2; border: 1px solid $bg4; border-radius: 8px; padding: 6px; }
QMenu::item { padding: 7px 34px 7px 12px; border-radius: 6px; margin: 1px 0; }
QMenu::item:selected { background: rgba(255,122,26,.18); color: #fff; }
QMenu::item:disabled { color: $faint; }
QMenu::icon { padding-left: 6px; }
QMenu::separator { height: 1px; background: $line; margin: 6px 10px; }

/* --- barra d'eines --- */
QToolBar { background: $bg1; border: 0; border-bottom: 1px solid $line; padding: 7px 12px; spacing: 3px; }
QToolBar::separator { background: $line; width: 1px; margin: 7px 9px; }
QToolButton { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 6px; }
QToolButton:hover { background: $bg3; }
QToolButton:pressed { background: $bg4; }
QToolButton:checked { background: $accent_dim; border-color: rgba(255,122,26,.45); }
QLabel#brand { font-size: 15px; font-weight: 700; color: $text; padding: 0; }
QLabel#badge { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 $accent_hi, stop:1 $accent); color: $ink;
               font-size: 9px; font-weight: 800; border-radius: 4px; padding: 2px 6px; }

/* --- panells --- */
QFrame#panel { background: $bg1; border: 1px solid $line; border-radius: 12px; }
QLabel#h { font-size: 11px; font-weight: 700; color: $muted; padding: 2px 2px 6px 2px; }
QLabel#sec { font-size: 11px; font-weight: 700; color: $muted; padding: 10px 0 2px 0; }
QLabel#muted { color: $muted; }
QLabel#fl { color: $muted; }
QLabel#empty { color: $muted; border: 1px dashed $bg4; border-radius: 12px; padding: 22px 14px; background: transparent; }
QLabel#dot { background: $accent; border-radius: 3px; }
QLabel#tc { font-size: 21px; font-weight: 600; color: $text; font-family: $mono; background: $bg0; border: 1px solid $line; border-radius: 10px; padding: 3px 14px; }
QLabel#tcDim { font-size: 21px; font-weight: 600; color: $faint; font-family: $mono; background: $bg0; border: 1px solid $line; border-radius: 10px; padding: 3px 14px; }
QFrame#sep { background: $line; max-height: 1px; min-height: 1px; border: 0; }
QFrame#card { background: $bg2; border: 1px solid $line; border-radius: 12px; }
QWidget#row { background: transparent; }
QPushButton#sechead { background: transparent; border: 0; border-radius: 12px; text-align: left; padding: 11px 14px; font-weight: 600; }
QPushButton#sechead:hover { background: $bg3; }

/* --- llistes --- */
QListWidget { background: $bg0; border: 1px solid $line; border-radius: 10px; padding: 6px; }
QListWidget::item { padding: 5px; border-radius: 8px; color: $muted; border: 1px solid transparent; }
QListWidget::item:hover { background: $bg2; color: $text; }
QListWidget::item:selected { background: rgba(255,122,26,.14); color: $text; border: 1px solid rgba(255,122,26,.75); }

/* --- botons --- */
QPushButton { background: $bg3; border: 1px solid $bg4; border-radius: 8px; padding: 7px 14px; }
QPushButton:hover { background: $bg4; border-color: $faint; }
QPushButton:pressed { background: $bg2; }
QPushButton:disabled { color: $faint; border-color: $line; background: $bg2; }
QPushButton:focus { border-color: $accent; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 $accent_hi, stop:1 $accent); border: 1px solid #e0650f;
                      color: $ink; font-weight: 700; padding: 7px 18px; }
QPushButton#primary:hover { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffb272, stop:1 #ff8a3a); }
QPushButton#primary:pressed { background: $accent; }
QPushButton#transport { background: transparent; border: 0; padding: 7px 10px; border-radius: 8px; }
QPushButton#transport:hover { background: $bg3; }
QPushButton#play { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 $accent_hi, stop:1 $accent); border: 0; border-radius: 19px; padding: 0;
                   min-width: 38px; max-width: 38px; min-height: 38px; max-height: 38px; }
QPushButton#play:hover { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #ffb272, stop:1 #ff8a3a); }

/* --- camps --- */
QDoubleSpinBox, QSpinBox, QLineEdit, QPlainTextEdit, QComboBox { background: $bg0; border: 1px solid $bg4; border-radius: 8px; padding: 6px 9px;
                                                                   selection-background-color: $accent; selection-color: #fff; }
QDoubleSpinBox:hover, QSpinBox:hover, QLineEdit:hover, QPlainTextEdit:hover, QComboBox:hover { border-color: $faint; }
QDoubleSpinBox:focus, QSpinBox:focus, QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus { border-color: $accent; }
QDoubleSpinBox:disabled, QSpinBox:disabled, QLineEdit:disabled, QPlainTextEdit:disabled, QComboBox:disabled { color: $faint; border-color: $line; }
QDoubleSpinBox#pv { padding: 3px 6px; border-radius: 6px; }
QDoubleSpinBox#pv::up-button, QDoubleSpinBox#pv::down-button { width: 0px; height: 0px; border: 0; }
QAbstractSpinBox QLineEdit { background: transparent; border: 0; padding: 0; margin: 0; border-radius: 0; }
QComboBox { padding-right: 26px; }
QComboBox::drop-down { border: 0; width: 26px; background: transparent; }
QComboBox::down-arrow { image: url($chev); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: $bg2; border: 1px solid $bg4; border-radius: 8px; padding: 4px; selection-background-color: rgba(255,122,26,.22); selection-color: #fff; outline: 0; }
QCheckBox { spacing: 9px; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px; border: 1px solid $faint; background: $bg0; }
QCheckBox::indicator:hover { border-color: $muted; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; image: url($chk); }

/* --- lliscadors, barres --- */
QSlider::groove:horizontal { height: 4px; background: $bg4; border-radius: 2px; }
QSlider::sub-page:horizontal { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 $accent, stop:1 $accent_hi); border-radius: 2px; }
QSlider::handle:horizontal { background: #fff; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; border: 1px solid #cfd3da; }
QSlider::handle:horizontal:hover { border: 3px solid $accent; }
QProgressBar { background: $bg4; border: 0; border-radius: 6px; text-align: center; color: #fff; font-size: 11px; min-height: 12px; max-height: 14px; }
QProgressBar::chunk { border-radius: 6px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 $accent, stop:1 $accent_hi); }
QScrollArea { border: 0; background: transparent; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 0; }
QScrollBar::handle:horizontal { background: $bg4; border-radius: 4px; min-width: 40px; margin: 3px; }
QScrollBar::handle:horizontal:hover { background: $faint; }
QScrollBar:vertical { background: transparent; width: 12px; margin: 0; }
QScrollBar::handle:vertical { background: $bg4; border-radius: 4px; min-height: 40px; margin: 3px; }
QScrollBar::handle:vertical:hover { background: $faint; }
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page { width: 0; height: 0; background: transparent; }
QScrollBar#tlbar:horizontal { margin: 0 12px; }
QSplitter::handle { background: transparent; }
QSplitter::handle:horizontal { width: 8px; }
QSplitter::handle:vertical { height: 8px; }
QSplitter::handle:hover { background: $accent_dim; }

/* --- estat, diversos --- */
QStatusBar { background: $bg1; border-top: 1px solid $line; color: $muted; }
QStatusBar QLabel { color: $muted; padding: 0 9px; }
QStatusBar::item { border: 0; }
QTextBrowser { background: $bg1; border: 1px solid $line; border-radius: 8px; padding: 8px; }
QLabel, QCheckBox, QSlider { background: transparent; }
QToolTip { background: $bg3; color: $text; border: 1px solid $bg4; border-radius: 6px; padding: 5px 8px; }
""")


def build_qss() -> str:
    """Genera les poques icones que necessita l'estil (✓ i fletxa de la llista) i en retorna el full d'estil definitiu."""
    paths = dict(chk="", chev="")
    try:
        d = DATA_DIR / "ui"; d.mkdir(parents=True, exist_ok=True)
        for name, col, draw in (("chk", "#1a0f06", lambda p: p.drawPolyline(QPolygonF([QPointF(4.2, 8.4), QPointF(7, 11.2), QPointF(11.8, 5.2)]))),
                                ("chev", C["muted"], lambda p: p.drawPolyline(QPolygonF([QPointF(3.5, 5.8), QPointF(8, 10.4), QPointF(12.5, 5.8)])))):
            pm = QPixmap(32, 32); pm.setDevicePixelRatio(2); pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(QColor(col), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); draw(p); p.end()
            f = d / f"{name}.png"
            if pm.save(str(f), "PNG"):
                paths[name] = f.as_posix()
    except OSError:
        logging.exception("No s'han pogut crear les icones de l'estil")
    return QSS_T.substitute(ui=UI_FONT, mono=MONO_FONT, **C, **paths)


def make_logo(s: int = 256) -> Image.Image:
    """Logotip de l'aplicació (icona de finestra i .ico). Es dibuixa a 4× i es redueix perquè les vores quedin suaus a qualsevol mida."""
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
    d.polygon([(S * .39, S * .22), (S * .39, S * .60), (S * .71, S * .41)], fill=255)          # triangle de «play» centrat òpticament
    d.rounded_rectangle([S * .2, S * .70, S * .8, S * .76], S * .03, fill=255)
    out.paste((255, 255, 255, 255), (0, 0), fg.resize((s, s), Image.Resampling.LANCZOS))
    return out


def logo_pixmap(size: int) -> QPixmap:
    buf = io.BytesIO(); make_logo(size * 2).save(buf, "PNG")
    pm = QPixmap(); pm.loadFromData(buf.getvalue()); pm.setDevicePixelRatio(2)
    return pm


def make_window_icon() -> QIcon:
    """Icona amb diverses mides (barra de títol, barra de tasques, Alt+Tab) perquè Qt no hagi d'escalar una sola imatge."""
    icon = QIcon()
    for n in (16, 24, 32, 48, 64, 128, 256):
        buf = io.BytesIO(); make_logo(n).save(buf, "PNG")
        pm = QPixmap(); pm.loadFromData(buf.getvalue()); icon.addPixmap(pm)
    return icon


def _draw_icon(p: QPainter, name: str) -> None:
    """Dibuixa la icona `name` sobre una quadrícula lògica de 22×22 (el traç ja està configurat)."""
    P = QPointF
    poly = lambda *pts: QPolygonF([P(x, y) for x, y in pts])
    if name == "import":
        p.drawLine(P(11, 5), P(11, 17)); p.drawLine(P(5, 11), P(17, 11))
    elif name == "open":
        p.drawPolyline(poly((3, 17), (3, 5), (8, 5), (10, 7.5), (19, 7.5), (19, 17), (3, 17)))
    elif name == "save":
        p.drawRoundedRect(QRectF(4, 4, 14, 14), 2, 2); p.drawRect(QRectF(7, 4, 8, 5)); p.drawRect(QRectF(7, 12, 8, 6))
    elif name == "split":
        p.drawLine(P(11, 3), P(11, 19)); p.drawRect(QRectF(3.5, 7, 5, 8)); p.drawRect(QRectF(13.5, 7, 5, 8))
    elif name == "delete":
        p.drawLine(P(4.5, 6.5), P(17.5, 6.5)); p.drawLine(P(9, 4), P(13, 4)); p.drawPolyline(poly((6, 6.5), (7, 18), (15, 18), (16, 6.5)))
    elif name in ("undo", "redo"):
        if name == "redo":
            p.translate(22, 0); p.scale(-1, 1)
        path = QPainterPath(P(5, 10)); path.lineTo(12.5, 10); path.quadTo(18, 10, 18, 15)
        p.drawPath(path); p.drawPolyline(poly((8.5, 6), (5, 10), (8.5, 14)))
    elif name == "magnet":
        path = QPainterPath(P(5, 3.5)); path.lineTo(5, 11); path.arcTo(QRectF(5, 5, 12, 12), 180, 180); path.lineTo(17, 3.5)
        p.drawPath(path); p.drawLine(P(5, 7), P(8.5, 7)); p.drawLine(P(13.5, 7), P(17, 7))
    elif name == "fit":
        p.drawLine(P(3, 11), P(19, 11)); p.drawPolyline(poly((6.5, 7.5), (3, 11), (6.5, 14.5))); p.drawPolyline(poly((15.5, 7.5), (19, 11), (15.5, 14.5)))
    elif name == "chev_r":
        p.drawPolyline(poly((8, 5), (14, 11), (8, 17)))
    elif name == "chev_d":
        p.drawPolyline(poly((5, 8), (11, 14), (17, 8)))
    elif name == "export":
        p.drawLine(P(11, 14), P(11, 4)); p.drawPolyline(poly((7, 8), (11, 4), (15, 8))); p.drawPolyline(poly((4, 13), (4, 18), (18, 18), (18, 13)))
    else:
        p.setBrush(p.pen().color())
        if name == "play": p.drawPolygon(poly((7, 4.5), (7, 17.5), (17.5, 11)))
        elif name == "pause": p.drawRect(QRectF(6, 5, 3.5, 12)); p.drawRect(QRectF(12.5, 5, 3.5, 12))
        elif name == "back": p.drawPolygon(poly((16, 5), (16, 17), (7, 11)))
        elif name == "fwd": p.drawPolygon(poly((6, 5), (6, 17), (15, 11)))
        elif name == "start": p.drawRect(QRectF(5, 5, 2, 12)); p.drawPolygon(poly((17, 5), (17, 17), (8.5, 11)))
        elif name == "end": p.drawRect(QRectF(15, 5, 2, 12)); p.drawPolygon(poly((5, 5), (5, 17), (13.5, 11)))
        elif name == "volume":
            p.drawPolygon(poly((3, 8), (7, 8), (12, 4), (12, 18), (7, 14), (3, 14)))
            p.setBrush(Qt.BrushStyle.NoBrush); p.drawArc(QRectF(10, 7, 6, 8), -60 * 16, 120 * 16)


def make_icon(name: str, color: str = C["muted"], on_color: str = C["accent"], size: int = 22, hover: str = "#ffffff") -> QIcon:
    """Icona vectorial nítida (2× HiDPI). L'estat «marcat» (On) usa el color d'accent."""
    icon = QIcon()
    for state, col in ((QIcon.State.Off, color), (QIcon.State.On, on_color)):
        for mode, c in ((QIcon.Mode.Normal, col), (QIcon.Mode.Active, hover if state == QIcon.State.Off else col),
                        (QIcon.Mode.Disabled, C["faint"])):
            pm = QPixmap(size * 2, size * 2); pm.setDevicePixelRatio(2); pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(QColor(c), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.setBrush(Qt.BrushStyle.NoBrush)
            _draw_icon(p, name); p.end(); icon.addPixmap(pm, mode, state)
    return icon


def apply_palette(app: QApplication) -> None:
    """Paleta fosca coherent amb el full d'estil: els diàlegs natius (colors, fitxers…) i el que l'estil no cobreix no queden «clars»."""
    pal, R, G = QPalette(), QPalette.ColorRole, QPalette.ColorGroup
    for role, col in ((R.Window, C["bg1"]), (R.WindowText, C["text"]), (R.Base, C["bg0"]), (R.AlternateBase, C["bg2"]), (R.Text, C["text"]),
                      (R.Button, C["bg3"]), (R.ButtonText, C["text"]), (R.ToolTipBase, C["bg3"]), (R.ToolTipText, C["text"]),
                      (R.Highlight, C["accent"]), (R.HighlightedText, "#ffffff"), (R.Link, C["accent_hi"]), (R.PlaceholderText, C["faint"]),
                      (R.BrightText, "#ffffff")):
        pal.setColor(role, QColor(col))
    for role in (R.WindowText, R.Text, R.ButtonText):
        pal.setColor(G.Disabled, role, QColor(C["faint"]))
    app.setPalette(pal)


def dark_titlebar(w: QWidget) -> None:
    """Windows 10/11: barra de títol fosca (i, a Windows 11, del color de la interfície) perquè la finestra no tingui la «franja blanca»."""
    if os.name != "nt":
        return
    try:
        import ctypes
        hwnd = ctypes.c_void_p(int(w.winId()))
        rgb = lambda h: int(h[5:7] + h[3:5] + h[1:3], 16)                        # COLORREF = 0x00BBGGRR
        for attr, val in ((20, 1), (19, 1), (35, rgb(C["bg1"])), (34, rgb(C["line"])), (36, rgb(C["text"]))):
            v = ctypes.c_int(val)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v))
    except Exception:
        pass


class Chrome(QObject):
    """Aplica la barra de títol fosca a cada finestra i diàleg quan es mostra."""
    def eventFilter(self, o, e) -> bool:
        if e.type() == QEvent.Type.Show and isinstance(o, QWidget) and o.isWindow() and o.windowType() in (Qt.WindowType.Window, Qt.WindowType.Dialog):
            dark_titlebar(o)
        return False
