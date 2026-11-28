"""Subtítols automàtics: de paraules amb temps a subtítols ben tallats, ben repartits i amb temps de lectura còmode.

Sense Qt ni Whisper: tot són funcions pures (es proven amb tests/test_subtitle_text.py).

Flux:  paraules (inici, final, text)  →  chunk_words()  →  polish_timing()
       i abans, per descartar el que Whisper s'inventa en els silencis: is_hallucination()."""
from __future__ import annotations

import re

SENTENCE_END = ".?!…"
SOFT_END = ",;:"

# Paraules que no es volen deixar al final d'una línia ("…parlava de / la seva mare"): articles, preposicions, conjuncions (ca · es · en · fr).
WEAK_WORDS = frozenset("""
a al als amb com de del dels el els en i la les lo per que se ni o u un una uns unes pels sense sobre
y e con los las por para sin sus su mi tu del al una uno unos unas pero si
the of to and or in on at an is for with by from as but if
le les des du au aux et ou un une pour dans sur par
""".split())

_HALLUCINATIONS = re.compile(
    r"amara\.org|subt[ií]tol[s]?\s+(realitzat|fet)s?\s+per|subt[ií]tulos?\s+(realizados?|hechos?)\s+por|"
    r"sub(title)?s\s+by\s+|translated\s+by\s+|sous-titr(age|es)\s+(par|realis)|www\.\w+\.\w+",
    re.IGNORECASE)


def _plain(word: str) -> str:
    return word.strip().strip(".,;:!?¿¡…«»\"'()[]").lower()


def is_weak_ender(word: str) -> bool:
    """Paraula que no hauria de quedar sola al final d'una línia o d'un subtítol."""
    w = word.strip()
    return bool(w) and w[-1] not in SENTENCE_END + SOFT_END and _plain(w) in WEAK_WORDS


# ---------------------------------------------------------------- línies
def wrap_sub(text: str, max_chars: int) -> str:
    """Parteix un subtítol en com a molt dues línies equilibrades.
    Prefereix tallar després d'una coma o punt, i evita acabar la primera línia amb «de», «la», «que»…"""
    text = " ".join(text.split())
    if len(text) <= max_chars or " " not in text:
        return text
    cuts = [i for i, ch in enumerate(text) if ch == " "]
    fits = [i for i in cuts if i <= max_chars and len(text) - i - 1 <= max_chars]
    best, best_cost = None, 1e9
    for i in fits or cuts:
        left, right = text[:i], text[i + 1:]
        cost = abs(len(left) - len(right))
        if left[-1] in SENTENCE_END + SOFT_END:
            cost -= 8
        if is_weak_ender(left.split()[-1]):
            cost += 10
        if len(right.split()) == 1 and len(right) <= 4:                # una línia de baix que és una sola paraula curta
            cost += 8
        if cost < best_cost:
            best, best_cost = i, cost
    return text[:best] + "\n" + text[best + 1:]


def spread_words(a: float, z: float, text: str) -> list:
    """Si el reconeixement no dóna temps per paraula: repartiment proporcional a la llargada de cada paraula."""
    ws = text.split()
    tot = sum(len(w) for w in ws) or 1
    out, t = [], a
    for w in ws:
        d = (z - a) * len(w) / tot
        out.append((t, t + d, w))
        t += d
    return out


# ---------------------------------------------------------------- subtítols
def _text(ws: list) -> str:
    return " ".join(w[2] for w in ws)


def chunk_words(words: list, max_chars: int = 38, max_dur: float = 6.0, pause: float = 0.8, max_lines: int = 2) -> list:
    """[(inici, final, paraula)] → [(inici, final, text en ≤ max_lines línies)].

    Talla per pauses, durada, llargada i final de frase; si ha de tallar a mig fragment, ho fa a l'última coma / punt
    i no deixa paraules febles («de», «la»…) al final. Les paraules soltes s'enganxen al subtítol veí."""
    limit = max_chars * max_lines
    ws = []
    for a, z, t in words:
        t = t.strip()
        if t:
            ws.append((a, max(z, a + 0.05), t))
    chunks, cur = [], []

    def split_point() -> int:
        """On tallar `cur` quan no hi cap res més: després de l'última puntuació raonable, o sense paraula feble al final."""
        for k in range(len(cur) - 1, 0, -1):
            if cur[k - 1][2][-1] in SENTENCE_END + SOFT_END and len(_text(cur[:k])) >= limit * 0.4:
                return k
        k = len(cur)
        while k > 1 and is_weak_ender(cur[k - 1][2]):
            k -= 1
        return k

    def flush(k: int | None = None) -> None:
        nonlocal cur
        k = len(cur) if k is None else k
        if k:
            chunks.append(cur[:k])
        cur = cur[k:]

    for w in ws:
        a, z, t = w
        if cur and a - cur[-1][1] > pause:
            flush()
        if cur and (len(_text(cur)) + 1 + len(t) > limit or z - cur[0][0] > max_dur):
            flush(split_point())
        cur.append(w)
        txt = _text(cur)
        if t[-1] in SENTENCE_END and len(txt) >= max_chars * 0.6:
            flush()
        elif t[-1] in SOFT_END and len(txt) >= limit * 0.75:
            flush()
    flush()

    # paraules soltes: s'afegeixen al subtítol veí si hi caben i no hi ha una pausa llarga
    merged: list = []
    for ch in chunks:
        if merged and len(ch) == 1 and ch[0][0] - merged[-1][-1][1] <= pause and len(_text(merged[-1] + ch)) <= limit \
                and merged[-1][-1][2][-1] not in SENTENCE_END:
            merged[-1] = merged[-1] + ch
        else:
            merged.append(ch)

    out = []
    for ch in merged:
        txt = _text(ch)
        out.append((ch[0][0], ch[-1][1], wrap_sub(txt, max_chars) if max_lines > 1 else txt))
    res = []
    for n, (a, z, txt) in enumerate(out):
        z = max(z, a + 0.7)
        if n + 1 < len(out):
            z = min(z, out[n + 1][0])
        res.append((a, max(z, a + 0.05), txt))
    return res


def polish_timing(subs: list, limit_end: float | None = None, min_dur: float = 1.0, cps: float = 17.0,
                  hold: float = 0.25, gap: float = 0.04) -> list:
    """Ajusta els temps perquè es puguin llegir: cada subtítol dura com a mínim `min_dur` i `lletres / cps` segons,
    es queda `hold` s de més a pantalla, i mai no pisa el següent (deixa `gap` s entre tots dos). `limit_end` = final del clip."""
    subs = sorted(subs, key=lambda s: s[0])
    out = []
    for n, (a, z, txt) in enumerate(subs):
        nxt = subs[n + 1][0] if n + 1 < len(subs) else (limit_end if limit_end is not None else float("inf"))
        want = max(min_dur, len(txt.replace("\n", " ")) / cps)
        z2 = max(z + hold, a + want)
        ceiling = nxt - gap if n + 1 < len(subs) else nxt
        if z2 > ceiling:
            z2 = max(ceiling, min(z, nxt))
        out.append((a, max(z2, a + 0.05), txt))
    return out


# ---------------------------------------------------------------- filtre d'al·lucinacions
def is_hallucination(text: str, no_speech_prob: float = 0.0, avg_logprob: float = 0.0, recent: tuple | list = ()) -> bool:
    """True si el fragment és gairebé segur que Whisper se l'ha inventat (típic en silencis, música o soroll)."""
    t = " ".join(text.split())
    if not t:
        return True
    if _HALLUCINATIONS.search(t):
        return True
    if no_speech_prob > 0.6 and avg_logprob < -1.0:
        return True
    norm = _plain(t)
    if len(recent) >= 2 and all(norm == r for r in recent[-2:]):         # bucle: el mateix text tres cops seguits
        return True
    return False


def normalized(text: str) -> str:
    return _plain(" ".join(text.split()))
