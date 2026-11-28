"""Lectura i escriptura de subtítols (.srt / .vtt)."""
from __future__ import annotations

import re
from html import unescape as html_unescape


def srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


_SRT_TIME = re.compile(r"(?:(\d+):)?(\d+):(\d+)[,.](\d{1,3})\d*\s*-->\s*(?:(\d+):)?(\d+):(\d+)[,.](\d{1,3})")      # hores opcionals (WebVTT)


_SUB_TAGS = re.compile(r"</?[a-zA-Z][^>]*>|<\d+:\d+[:.\d]*>|\{\\[^}]*\}")                                      # <i>, <c.groc>, <00:01.000>, {\an8}…


def _sub_secs(h, m, s_, ms) -> float:
    return int(h or 0) * 3600 + int(m) * 60 + int(s_) + int(ms.ljust(3, "0")[:3]) / 1000


def parse_srt(data: str) -> list:
    """Llegeix un fitxer SubRip o WebVTT: llista de (inici, final, text) en segons. Ignora capçaleres, notes, blocs il·legibles,
    etiquetes i codis de posició; entén les entitats HTML (&amp;, &nbsp;…)."""
    out = []
    for block in re.split(r"\r?\n\s*\r?\n", data.replace("\ufeff", "").strip()):
        lines = block.splitlines()
        for i, ln in enumerate(lines):
            m = _SRT_TIME.search(ln)
            if not m:
                continue
            g = m.groups()
            a, z = _sub_secs(*g[0:4]), _sub_secs(*g[4:8])
            raw = html_unescape(_SUB_TAGS.sub("", "\n".join(l.strip() for l in lines[i + 1:] if l.strip()))).replace("\xa0", " ")
            text = "\n".join(l.strip() for l in raw.split("\n") if l.strip())
            if text and z > a:
                out.append((a, z, text))
            break
    return out


def vtt_time(t: float) -> str:
    return srt_time(t).replace(",", ".")


def fit_cues(cues: list) -> list:
    """Ordena per inici i retalla el final de cada subtítol perquè no tapi el següent."""
    cues = sorted(cues, key=lambda c: c[0])
    out = []
    for n, (a, z, txt) in enumerate(cues):
        if n + 1 < len(cues) and z > cues[n + 1][0] and cues[n + 1][0] - a >= 0.05:
            z = cues[n + 1][0]
        out.append((a, z, txt))
    return out


def cues_to_text(cues: list, fmt: str = "srt") -> str:
    """Fitxer de subtítols (SubRip o WebVTT) a partir de (inici, final, text)."""
    if fmt == "vtt":
        return "WEBVTT\n\n" + "\n".join(f"{vtt_time(a)} --> {vtt_time(z)}\n{txt}\n" for a, z, txt in cues)
    return "\n".join(f"{n}\n{srt_time(a)} --> {srt_time(z)}\n{txt}\n" for n, (a, z, txt) in enumerate(cues, 1))


def srt_text(c: dict) -> str:
    """Text d'un clip per a un bloc SRT (sense línies buides, que tancarien el bloc)."""
    return "\n".join(l.strip() for l in c["text"].replace("\\n", "\n").split("\n") if l.strip())
