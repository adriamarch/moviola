#!/usr/bin/env python3
"""Detecta noms que fan servir els mòduls sense haver-los importat (el típic NameError que, en repartir el codi
en fitxers, només sortiria en executar aquella línia).

    python tools/check_names.py

No necessita PySide6 ni res instal·lat. Surt amb codi 1 si troba algun problema."""
import builtins
import symtable
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "moviola_app"
OK = set(dir(builtins)) | {"__name__", "__file__", "__doc__", "__class__"}


def free_names(code: str, name: str):
    top = symtable.symtable(code, name, "exec")
    bound = {s.get_name() for s in top.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
    used = set()

    def walk(t, is_top):
        for s in t.get_symbols():
            n = s.get_name()
            if is_top:
                if s.is_referenced() and not (s.is_assigned() or s.is_imported() or s.is_namespace()):
                    used.add(n)
            elif s.is_global() and not s.is_assigned():
                used.add(n)
        for c in t.get_children():
            walk(c, False)

    walk(top, True)
    return sorted(used - bound - OK)


bad = 0
for f in sorted(ROOT.rglob("*.py")):
    miss = free_names(f.read_text(encoding="utf-8"), str(f))
    if miss:
        bad += 1
        print(f"{f.relative_to(ROOT.parent)}: falta importar -> {', '.join(miss)}")
print("Tot correcte." if not bad else f"\n{bad} fitxer(s) amb problemes.")
sys.exit(1 if bad else 0)
