# PyInstaller:  pyinstaller moviola_build.spec --noconfirm      (executar des de l'arrel del projecte)
import re, sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

VERSION = re.search(r'VERSION\s*=\s*"([^"]+)"', Path("moviola_app/core/config.py").read_text(encoding="utf8")).group(1)

datas, binaries, hiddenimports = [], [], []
for pkg in ("faster_whisper", "ctranslate2", "tokenizers", "onnxruntime", "av", "imageio_ffmpeg"):
    try:
        d, b, h = collect_all(pkg)
        datas += d; binaries += b; hiddenimports += h
    except Exception:
        pass  # paquet opcional no instal·lat

icon = {"win32": "installer/assets/moviola.ico", "darwin": "installer/assets/moviola.icns"}.get(sys.platform)

a = Analysis(["moviola.py"], datas=datas, binaries=binaries, hiddenimports=hiddenimports,
             excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Moviola", console=False, icon=icon)
coll = COLLECT(exe, a.binaries, a.datas, name="Moviola")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="Moviola.app", icon=icon, bundle_identifier="app.moviola.pro", info_plist={
        "CFBundleName": "Moviola Pro", "CFBundleDisplayName": "Moviola Pro",
        "CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION,
        "CFBundleDevelopmentRegion": "ca", "CFBundleLocalizations": ["ca"],
        "NSHighResolutionCapable": True, "LSMinimumSystemVersion": "11.0",
        "LSApplicationCategoryType": "public.app-category.video",
    })
