"""Components de la interfície reutilitzables: lliscadors, camps numèrics, seccions plegables."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget

from .theme import C, make_icon


def num(v: float) -> str:
    return f"{v:g}".replace(".", ",")


class NoWheelSlider(QSlider):
    def wheelEvent(self, e) -> None:                                      # la roda desplaça el panell, no canvia el valor per accident
        e.ignore()


class NoWheelSpin(QDoubleSpinBox):
    def wheelEvent(self, e) -> None:
        e.ignore()


class DClickLabel(QLabel):
    doubleClicked = Signal()

    def mouseDoubleClickEvent(self, e) -> None:
        self.doubleClicked.emit()


class RowForm(QVBoxLayout):
    """Llista de files «etiqueta · camp» (substitueix el QFormLayout: més aire i sense desquadrar-se)."""
    LABEL_W = 112

    def __init__(self):
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0); self.setSpacing(8)

    def make(self, label: str, w: QWidget) -> QWidget:
        if isinstance(w, PropRow):
            return w
        r = QWidget(); r.setObjectName("row")
        h = QHBoxLayout(r); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(8)
        if label:
            lab = QLabel(label); lab.setObjectName("fl"); lab.setFixedWidth(self.LABEL_W); h.addWidget(lab)
        h.addWidget(w, 1)
        return r

    def addRow(self, label: str, w: QWidget) -> None:
        self.addWidget(self.make(label, w))

    def insertRow(self, i: int, label: str, w: QWidget) -> None:
        self.insertWidget(i, self.make(label, w))


class PropRow(QWidget):
    """Una propietat numèrica: etiqueta · lliscador · valor. Doble clic a l'etiqueta = valor per defecte."""
    valueChanged = Signal(float)
    reset = Signal()

    def __init__(self, label: str, lo: float, hi: float, st: float, suf: str, dec: int):
        super().__init__()
        self.setObjectName("row")
        self.lo, self.hi, self.st, self.dec = lo, hi, st, dec
        h = QHBoxLayout(self); h.setContentsMargins(0, 0, 0, 0); h.setSpacing(8)
        self.lab = DClickLabel(label); self.lab.setObjectName("fl"); self.lab.setFixedWidth(RowForm.LABEL_W)
        self.lab.setToolTip("Doble clic: valor per defecte"); self.lab.doubleClicked.connect(self.reset.emit)
        self.sl = NoWheelSlider(Qt.Orientation.Horizontal); self.sl.setRange(0, max(1, int(round((hi - lo) / st)))); self.sl.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.spin = NoWheelSpin(); self.spin.setObjectName("pv"); self.spin.setDecimals(dec); self.spin.setRange(lo, hi); self.spin.setSingleStep(st)
        self.spin.setSuffix(suf); self.spin.setKeyboardTracking(False)       # sense botons: ho resol l'estil (Qt 6.12 col·lapsa el camp amb NoButtons + estil)
        self.spin.setFixedWidth(76); self.spin.setAlignment(Qt.AlignmentFlag.AlignRight)
        h.addWidget(self.lab); h.addWidget(self.sl, 1); h.addWidget(self.spin)
        self.sl.valueChanged.connect(self._slid); self.spin.valueChanged.connect(self._typed)

    def _slid(self, i: int) -> None:
        v = min(self.hi, max(self.lo, round(self.lo + i * self.st, 4)))
        self.spin.blockSignals(True); self.spin.setValue(v); self.spin.blockSignals(False)
        self.valueChanged.emit(v)

    def _typed(self, v: float) -> None:
        self.sl.blockSignals(True); self.sl.setValue(int(round((v - self.lo) / self.st))); self.sl.blockSignals(False)
        self.valueChanged.emit(v)

    def setValue(self, v: float) -> None:                                  # sense emetre cap senyal
        self.sl.blockSignals(True); self.spin.blockSignals(True)
        self.spin.setValue(v); self.sl.setValue(int(round((v - self.lo) / self.st)))
        self.sl.blockSignals(False); self.spin.blockSignals(False)

    def minimum(self) -> float:
        return self.lo


class Section(QFrame):
    """Targeta plegable de l'inspector. El punt taronja indica que hi ha alguna propietat canviada."""

    def __init__(self, title: str, opened: bool):
        super().__init__()
        self.setObjectName("card")
        self.title, self.opened, self.modified = title, opened, False
        self.ic_open, self.ic_closed = make_icon("chev_d", C["muted"], size=16, hover=C["text"]), make_icon("chev_r", C["muted"], size=16, hover=C["text"])
        v = QVBoxLayout(self); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
        self.head = QPushButton(); self.head.setObjectName("sechead"); self.head.setCursor(Qt.CursorShape.PointingHandCursor)
        self.head.setIconSize(QSize(14, 14)); self.head.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.head.clicked.connect(lambda _=False: self.set_open(not self.opened))
        hl = QHBoxLayout(self.head); hl.setContentsMargins(0, 0, 14, 0); hl.addStretch()
        self.dot = QLabel(); self.dot.setObjectName("dot"); self.dot.setFixedSize(7, 7)
        self.dot.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents); self.dot.setToolTip("Hi ha propietats canviades"); self.dot.hide()
        hl.addWidget(self.dot)
        self.body = QWidget(); self.body.setObjectName("row")
        bl = QVBoxLayout(self.body); bl.setContentsMargins(12, 2, 12, 12)
        self.form = RowForm(); bl.addLayout(self.form)
        v.addWidget(self.head); v.addWidget(self.body)
        self.set_open(opened)

    def retitle(self) -> None:
        self.head.setText("  " + self.title)
        self.head.setIcon(self.ic_open if self.opened else self.ic_closed)
        self.dot.setVisible(self.modified)

    def set_open(self, o: bool) -> None:
        self.opened = o; self.body.setVisible(o); self.retitle()

    def set_modified(self, m: bool) -> None:
        if m != self.modified:
            self.modified = m; self.retitle()
