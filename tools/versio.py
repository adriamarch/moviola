"""Imprimeix la versió de l'app (la fan servir CREAR_EXE.bat per posar-la a l'instal·lador)."""
import re
from pathlib import Path

print(re.search(r'VERSION\s*=\s*"([^"]+)"', (Path(__file__).resolve().parent.parent / "moviola_app/core/config.py").read_text(encoding="utf8")).group(1))
