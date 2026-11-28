"""Punt d'entrada: registre d'errors i arrencada de l'aplicació."""
from __future__ import annotations

import logging
import os
import sys
import traceback

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from .core.config import APP, DATA_DIR, HEADLESS, LOG_FILE, VERSION
from .ui.splash import IntroSplash
from .ui.theme import Chrome, apply_palette, make_logo, make_window_icon
from .window.main_window import Main


def setup_logging() -> None:
    """Registre rotatiu senzill a ~/.moviola/moviola.log (útil per diagnosticar errors dels usuaris)."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000:
            LOG_FILE.replace(LOG_FILE.with_suffix(".old"))
        logging.basicConfig(filename=str(LOG_FILE), level=logging.INFO, encoding="utf8",
                            format="%(asctime)s %(levelname)s %(message)s")
    except OSError:
        logging.basicConfig(level=logging.INFO)
    logging.info("=== %s %s ===", APP, VERSION)


def main() -> int:
    setup_logging()
    if "--icon" in sys.argv:
        make_logo(256).save("moviola.ico", sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)])
        return 0
    if os.name == "nt":                                                 # sense això, la barra de tasques mostra la icona de Python
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Moviola.Pro")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setWindowIcon(make_window_icon())
    app.setStyle("Fusion"); app.setApplicationName(APP); app.setOrganizationName("Moviola")
    apply_palette(app); chrome = Chrome(app); app.installEventFilter(chrome)
    intro = not (HEADLESS or "--no-intro" in sys.argv or os.environ.get("MOVIOLA_NOINTRO"))
    splash = None
    if intro:                                                           # la intro es veu ja mentre es construeix l'editor
        splash = IntroSplash(); splash.show(); app.processEvents()
    win = Main()

    def on_error(kind, value, tb) -> None:                              # cap error ha de tancar l'editor sense deixar rastre
        if issubclass(kind, KeyboardInterrupt):
            sys.__excepthook__(kind, value, tb); return
        logging.error("Excepció no controlada:\n%s", "".join(traceback.format_exception(kind, value, tb)))
        try:
            win.autosave()
            QMessageBox.critical(win, APP, f"S'ha produït un error inesperat:\n{value}\n\nEs recomana desar el projecte i reiniciar.\n"
                                           f"S'ha fet una còpia de recuperació. Detalls al registre:\n{LOG_FILE}")
        except Exception:
            pass
    sys.excepthook = on_error

    def reveal() -> None:                                               # l'editor apareix amb un fosa mentre la intro s'esvaeix
        win.setWindowOpacity(0.0); win.show()
        fade = QPropertyAnimation(win, b"windowOpacity", win)
        fade.setDuration(420); fade.setStartValue(0.0); fade.setEndValue(1.0); fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade.start(); win._fade = fade

    def after_start() -> None:
        arg = next((a for a in sys.argv[1:] if a.lower().endswith(".moviola")), None)
        if arg:
            QTimer.singleShot(0, lambda: win.open_project(arg))
        else:
            QTimer.singleShot(300, win.check_recovery)

    if splash is not None:
        splash.reveal.connect(reveal); splash.finished.connect(after_start)
        splash.start()
    else:
        win.show(); after_start()
    return app.exec()
