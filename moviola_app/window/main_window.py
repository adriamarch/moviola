"""Finestra principal (Main): estat, construcció i esdeveniments de finestra. La resta és als mixins d'aquesta carpeta."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QSettings, QThreadPool, QTimer, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QDialog, QLabel, QMainWindow, QPushButton, QTextBrowser, QVBoxLayout

from ..core.clip_model import WM_DEF, end, short_t, tcode
from ..core.config import APP, AUTOSAVE_SECS, FF, HEADLESS, LOG_FILE, TRACKS, VERSION
from ..engine.playback import Engine, NullEngine
from ..preview.widget import Preview
from ..ui.help_text import HELP
from ..ui.media_pool import Sig
from ..ui.theme import build_qss, logo_pixmap, make_window_icon
from .clip_edit import ClipEditMixin
from .crop_mode import CropMixin
from .history import HistoryMixin
from .inspector import InspectorMixin
from .markers import MarkersMixin
from .media_import import MediaImportMixin
from .menu_fx import FxMenuMixin
from .menu_helpers import MenuHelpersMixin
from .menu_text import TextMenuMixin
from .playback_ctrl import PlaybackMixin
from .project_io import ProjectMixin
from .selection import SelectionMixin
from .settings import SettingsMixin
from .subtitle_actions import SubtitleActionsMixin
from .ui_build import UiBuildMixin
from .view_controls import ViewControlsMixin


class Main(
    UiBuildMixin,
    SettingsMixin,
    ViewControlsMixin,
    CropMixin,
    MarkersMixin,
    HistoryMixin,
    SelectionMixin,
    InspectorMixin,
    MediaImportMixin,
    ClipEditMixin,
    SubtitleActionsMixin,
    MenuHelpersMixin,
    TextMenuMixin,
    FxMenuMixin,
    PlaybackMixin,
    ProjectMixin,
    QMainWindow,
):
    def __init__(self):
        super().__init__()
        self.resize(1500, 950)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(build_qss())
        self.setAcceptDrops(True)
        self.settings = QSettings("Moviola", "MoviolaPro")
        # model
        self.clips, self.sel, self.undo, self.redo, self.clipboard = [], [], [], [], []
        self.media, self.items, self.offline = {}, {}, set()
        self.path, self.dirty = None, False
        self.fps, self.res = self.default_fps(), self.default_res()
        self.markers, self.rng = [], [None, None]                  # marcadors i rang In/Out (s)
        self.loop, self.fx_clip, self.wm = False, None, dict(WM_DEF)                      # bucle del rang i efectes copiats
        self.tstate = [dict(off=False, lock=False) for _ in TRACKS]
        # estat de la interfície
        self.t, self.playing, self.snapping, self.updating = 0.0, False, True, False
        self.last_key, self.last_key_t = None, 0.0
        self.jobs_total = self.jobs_done = 0
        # importació en segon pla
        self.sig = Sig(); self.sig.done.connect(self.media_ready)
        self.threads = QThreadPool(); self.threads.setMaxThreadCount(3)
        # icona de finestra
        self.setWindowIcon(make_window_icon())
        # reproducció
        self.vw = Preview()
        self.vw.maxw = Preview.QUALITY.get(str(self.settings.value("prefs/pvq", "Alta")), Preview.QUALITY["Alta"])
        self.vw.zoomed.connect(self.pv_zoom); self.vw.xform.connect(self.pv_xform); self.vw.add_text.connect(lambda x, y: self.add_title(x, y)); self.vw.reset_view.connect(self.pv_reset); self.vw.picked.connect(self.pv_pick)
        self.vw.crop_edit.connect(self.pv_crop); self.vw.crop_exit.connect(self.crop_end); self.vw.crop_request.connect(self.crop_start)
        self.eng = NullEngine() if HEADLESS else Engine(self.vw)
        self.timer = QTimer(self); self.timer.setInterval(33); self.timer.timeout.connect(self.tick)
        self.clock, self.base = QElapsedTimer(), 0.0
        self.scrubbing = False                                            # el cap de lectura s'està arrossegant amb el ratolí
        self.autosave_timer = QTimer(self); self.autosave_timer.setInterval(int(self.settings.value("prefs/autosave", AUTOSAVE_SECS // 60, type=int)) * 60000); self.autosave_timer.timeout.connect(self.autosave)
        self.autosave_timer.start()
        self.build_ui()
        self.restore_layout()
        self.update_title(); self.load_insp()

    def header(self, text: str, name: str = "h") -> QLabel:
        lab = QLabel(text.upper()); lab.setObjectName(name)
        return lab

    def say(self, text: str) -> None:
        self.statusBar().showMessage(text, 6000)

    def act(self, menu, text, keys, fn, check=False, icon=None):
        a = QAction(text, self)
        a.setCheckable(check)
        if icon:
            a.setIcon(self.icons[icon])
        if keys:
            seqs = [QKeySequence(k) for k in ([keys] if isinstance(keys, str) else keys)]
            a.setShortcuts(seqs)
            a.setToolTip(f"{text.replace('…', '')}  ({seqs[0].toString(QKeySequence.SequenceFormat.NativeText)})")
        else:
            a.setToolTip(text)
        (a.toggled if check else a.triggered).connect((lambda v: fn(v)) if check else (lambda *_: fn()))
        menu.addAction(a)
        self.addAction(a)                                     # les dreceres funcionen encara que el menú estigui tancat
        return a

    def about(self) -> None:
        d = QDialog(self); d.setWindowTitle(f"Quant a {APP}"); d.setFixedWidth(430)
        lay = QVBoxLayout(d); lay.setContentsMargins(30, 28, 30, 22); lay.setSpacing(6)
        lg = QLabel(); lg.setPixmap(logo_pixmap(76)); lg.setFixedSize(76, 76); lay.addWidget(lg, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(8)
        t = QLabel(APP); t.setObjectName("brand"); t.setStyleSheet("font-size: 22px; font-weight: 700;"); t.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(t)
        v = QLabel(f"Versió {VERSION}"); v.setObjectName("muted"); v.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(v)
        lay.addSpacing(10)
        s = QLabel("Editor de vídeo multipista amb PySide6 i FFmpeg."); s.setWordWrap(True); s.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(s)
        lay.addSpacing(10)
        det = QLabel(f"FFmpeg: {FF}\nRegistre: {LOG_FILE}"); det.setObjectName("muted"); det.setWordWrap(True); det.setStyleSheet("font-size: 11px;")
        det.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse); lay.addWidget(det)
        lay.addSpacing(12)
        ok = QPushButton("Tanca"); ok.setObjectName("primary"); ok.clicked.connect(d.accept); ok.setDefault(True); lay.addWidget(ok, 0, Qt.AlignmentFlag.AlignHCenter)
        d.exec()

    def help(self) -> None:
        d = QDialog(self); d.setWindowTitle("Dreceres de teclat"); d.resize(580, 560)
        lay = QVBoxLayout(d); b = QTextBrowser(); b.setHtml(HELP); lay.addWidget(b); d.exec()

    def total(self) -> float: return max([end(c) for c in self.clips] or [0.0])

    def is_sel(self, c: dict) -> bool: return any(c is o for o in self.sel)

    XF_KEYS = ("zoom", "sx", "sy", "px", "py", "rot", "tx", "ty")

    XF_LIM = dict(zoom=(.25, 4), sx=(.25, 4), sy=(.25, 4), px=(-100, 100), py=(-100, 100), tx=(-100, 100), ty=(-100, 100))

    def update_title(self) -> None:
        name = Path(self.path).name if self.path else "Sense títol"
        self.setWindowTitle(f"{'● ' if self.dirty else ''}{name} — {APP}")

    def refresh_status(self) -> None:
        self.totl.setText(tcode(self.total(), self.fps))
        rng = f" · rang {short_t(self.rng[1] - self.rng[0])}" if self.range_valid() else ""
        self.nlab.setText(f"{len(self.clips)} clips · {short_t(self.total())}{rng}")
        self.lab_proj.setText(f"{self.res} · {self.fps} fps")
        self.lab_snap.setText("Imant activat" if self.snapping else "Imant desactivat")
        self.pool_hint.setVisible(self.pool.count() == 0)                    # el suport dels textos no surt a la llista

    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e) -> None:
        files = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if len(files) == 1 and files[0].lower().endswith(".moviola"):
            self.open_project(files[0])
        else:
            self.import_files(files)

    def closeEvent(self, e) -> None:
        if not self.maybe_save():
            e.ignore(); return
        self.save_layout()
        self.timer.stop(); self.autosave_timer.stop(); self.eng.shutdown()
        self.clear_autosave()
        e.accept()
