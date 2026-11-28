"""Memòria de transcripcions: guarda les paraules reconegudes de cada clip perquè canviar la llargada de línia,
el nombre de línies o l'estil no obligui a tornar a transcriure (que és el pas lent)."""
from __future__ import annotations

import hashlib
import json
import logging
import os

from ..core.config import DATA_DIR

CACHE_DIR = DATA_DIR / "cache"
VERSION = 1                                                          # puja'l si canvia el format o la manera de transcriure
KEEP = 80                                                            # màxim de transcripcions guardades


def make_key(job: dict, model: str, lang: str, translate: bool, prompt: str, enhance: bool) -> str:
    try:
        st = os.stat(job["path"])
        ident = (st.st_size, st.st_mtime_ns)
    except OSError:
        ident = (0, 0)
    raw = json.dumps([VERSION, job["path"], ident, round(job["i"], 3), round(job["span"], 3), model, lang, bool(translate), prompt, bool(enhance)],
                     ensure_ascii=False)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:24]


def load(key: str):
    """→ (paraules [(inici, final, text)], idioma detectat) o None."""
    try:
        d = json.loads((CACHE_DIR / f"subs_{key}.json").read_text(encoding="utf-8"))
        return [tuple(w) for w in d["words"]], d.get("lang", "")
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save(key: str, words: list, lang: str = "") -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        (CACHE_DIR / f"subs_{key}.json").write_text(json.dumps(dict(words=words, lang=lang), ensure_ascii=False), encoding="utf-8")
        files = sorted(CACHE_DIR.glob("subs_*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
        for f in files[KEEP:]:
            f.unlink(missing_ok=True)
    except OSError:
        logging.exception("No s'ha pogut desar la memòria de transcripcions")
