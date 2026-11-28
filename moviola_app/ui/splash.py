"""Intro: logotip, nom i lema amb un fosa d'entrada i de sortida (tot dibuixat amb QPainter, cap recurs extern)."""
from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QRectF, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget

from ..core.config import VERSION
from .theme import C, logo_pixmap, ui_family


def _clamp01(x: float) -> float: return 0.0 if x < 0 else 1.0 if x > 1 else x


def _seg(t: float, a: float, b: float) -> float: return _clamp01((t - a) / (b - a))          # progrés 0..1 de t dins [a, b]


def _out_cubic(x: float) -> float: return 1 - (1 - x) ** 3


class IntroSplash(QWidget):
    """Intro de l'aplicació: el logotip, «MOVIOLA PRO» i el lema apareixen amb un fosa suau i una barra fina marca el progrés.
    Un clic o Esc la salta."""

    reveal = Signal()                                    # comença el fosa de sortida: és el moment de mostrar la finestra principal
    finished = Signal()

    W, H, M = 520, 330, 30                               # mida del giny i marge per a l'ombra
    T_IN, T_FADE, T_END = 0.40, 1.50, 1.90               # fi del fosa d'entrada · inici i final del fosa de sortida (s)

    def __init__(self) -> None:
        super().__init__(None, Qt.WindowType.SplashScreen | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.t, self.offset, self.revealed, self.over = 0.0, 0.0, False, False
        self.clock = QElapsedTimer()
        self.timer = QTimer(self); self.timer.setInterval(15); self.timer.timeout.connect(self.tick)
        self.logo = logo_pixmap(88)
        geo = (self.screen() or QApplication.primaryScreen()).availableGeometry()
        self.move(geo.center() - self.rect().center())

    def start(self) -> None:
        """El rellotge arrenca ara (i no en crear el giny) perquè la càrrega de l'editor no es mengi l'animació."""
        self.clock.start(); self.timer.start()

    def skip(self) -> None:
        if self.t < self.T_FADE:
            self.offset += self.T_FADE - self.t

    def mousePressEvent(self, _e) -> None: self.skip()
    def keyPressEvent(self, _e) -> None: self.skip()

    def tick(self) -> None:
        if self.over:
            return
        self.t = self.clock.elapsed() / 1000 + self.offset
        if self.t >= self.T_FADE and not self.revealed:
            self.revealed = True; self.reveal.emit()
        if self.t >= self.T_END:
            self.over = True; self.timer.stop(); self.finished.emit(); self.close(); self.deleteLater(); return
        self.update()

    # ---- dibuix ----
    def _font(self, px: int, weight=QFont.Weight.Normal, spacing: float = 0.0) -> QFont:
        f = QFont(ui_family()); f.setPixelSize(px); f.setWeight(weight)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
        return f

    def paintEvent(self, _e) -> None:
        t, W, H, M = self.t, self.W, self.H, self.M
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform | QPainter.RenderHint.TextAntialiasing)
        fade_in = _out_cubic(_seg(t, 0.0, self.T_IN))
        base = fade_in * (1 - _seg(t, self.T_FADE, self.T_END))                    # opacitat global: entrada i fosa de sortida
        if base <= 0:
            p.end(); return
        p.setOpacity(base)
        cx = W / 2
        card = QRectF(M, M, W - 2 * M, H - 2 * M)

        # ombra i targeta
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(12, 0, -1):
            p.setBrush(QColor(0, 0, 0, 7))
            p.drawRoundedRect(card.adjusted(-i * 1.4, -i * 1.4 + 6, i * 1.4, i * 1.4 + 6), 20 + i, 20 + i)
        g = QLinearGradient(card.topLeft(), card.bottomLeft())
        g.setColorAt(0, QColor(C["bg2"])); g.setColorAt(1, QColor(C["bg0"]))
        p.setBrush(g); p.setPen(QPen(QColor(C["line"]), 1))
        p.drawRoundedRect(card, 20, 20)

        # logotip, nom i lema pugen una mica mentre apareixen
        rise = (1 - fade_in) * 10
        p.drawPixmap(int(cx - 44), int(card.top() + 34 + rise), self.logo)

        wf = self._font(34, QFont.Weight.Bold, 5.0)                                 # nom + etiqueta «PRO»
        fm = QFontMetricsF(wf)
        name_w, pill_w, gap = fm.horizontalAdvance("MOVIOLA"), 50.0, 14.0
        x0 = cx - (name_w + gap + pill_w) / 2
        base_y = card.top() + 176 + rise
        p.setFont(wf); p.setPen(QColor(C["text"]))
        p.drawText(QRectF(x0, base_y - fm.ascent(), name_w + 8, fm.height()), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "MOVIOLA")
        pill = QRectF(x0 + name_w + gap, base_y - 26, pill_w, 26)
        pg = QLinearGradient(pill.topLeft(), pill.bottomRight())
        pg.setColorAt(0, QColor(C["accent_hi"])); pg.setColorAt(1, QColor(C["accent"]))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(pg); p.drawRoundedRect(pill, 7, 7)
        p.setFont(self._font(15, QFont.Weight.Bold, 1.2)); p.setPen(QColor(C["ink"]))
        p.drawText(pill, Qt.AlignmentFlag.AlignCenter, "PRO")

        p.setFont(self._font(11, QFont.Weight.Medium, 3.0)); p.setPen(QColor(C["muted"]))
        p.drawText(QRectF(card.left(), base_y + 14, card.width(), 22), Qt.AlignmentFlag.AlignCenter, "EDITOR DE VÍDEO MULTIPISTA")

        # barra de progrés fina i versió
        bar = QRectF(card.left() + 60, card.bottom() - 42, card.width() - 120, 2.5)
        prog = _out_cubic(_seg(t, 0.15, self.T_FADE))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(C["line"])); p.drawRoundedRect(bar, 1.25, 1.25)
        p.setBrush(QColor(C["accent"])); p.drawRoundedRect(QRectF(bar.left(), bar.top(), bar.width() * prog, bar.height()), 1.25, 1.25)
        p.setFont(self._font(11, QFont.Weight.Normal, 0.4)); p.setPen(QColor(C["faint"]))
        p.drawText(QRectF(card.left(), card.bottom() - 32, card.width(), 18), Qt.AlignmentFlag.AlignCenter, f"v{VERSION}")
        p.end()
