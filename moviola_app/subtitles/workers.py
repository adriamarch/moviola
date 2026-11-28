"""Subtítols automàtics: procés en segon pla (Whisper) i instal·lació del paquet."""
from __future__ import annotations

import importlib.util
import logging
import os
import subprocess
import sys
import tempfile

from PySide6.QtCore import QThread, Signal

from ..core.config import DATA_DIR, NO_WINDOW
from ..core.media_tools import run
from ..core.subtitle_text import chunk_words, is_hallucination, normalized, polish_timing, spread_words
from . import cache


SUB_LANGS = {"Detecta l'idioma": "", "Català": "ca", "Castellà": "es", "Anglès": "en", "Francès": "fr", "Alemany": "de",
             "Italià": "it", "Portuguès": "pt", "Neerlandès": "nl", "Japonès": "ja", "Xinès": "zh"}


SUB_MODELS = {"Ràpid (tiny · 75 MB)": "tiny", "Equilibrat (base · 145 MB)": "base",
              "Precís (small · 480 MB)": "small", "Molt precís (medium · 1,5 GB)": "medium",
              "Màxima qualitat (large-v3 turbo · 1,6 GB)": "large-v3-turbo"}


SUB_LINES = {"2 línies": 2, "1 línia": 1}

SUB_STYLE_DEFAULT = "Subtítol de pel·lícula"

# Frase d'exemple amb puntuació: Whisper imita l'estil del text previ, i així posa comes, punts i interrogants.
PUNCT_PROMPT = {"ca": "Hola, com estàs? Això és una transcripció amb puntuació correcta.",
                "es": "Hola, ¿cómo estás? Esto es una transcripción con puntuación correcta.",
                "en": "Hello, how are you? This is a transcript with correct punctuation.",
                "fr": "Bonjour, comment allez-vous ? Ceci est une transcription avec une ponctuation correcte.",
                "de": "Hallo, wie geht es dir? Dies ist eine Transkription mit korrekter Zeichensetzung.",
                "it": "Ciao, come stai? Questa è una trascrizione con punteggiatura corretta.",
                "pt": "Olá, como você está? Esta é uma transcrição com pontuação correta."}

_SUB_THREADS: list = []                                               # fils cancel·lats que encara no han acabat (no s'han de destruir)


def whisper_available() -> bool:
    try:
        return importlib.util.find_spec("faster_whisper") is not None
    except (ValueError, ImportError):                                 # mòdul ja carregat sense especificació
        return "faster_whisper" in sys.modules


class _Cancelled(Exception):
    pass


class SubtitleWorker(QThread):
    """Extreu l'àudio dels clips amb FFmpeg i el transcriu amb faster-whisper (al fil, perquè la interfície no es congeli).
    Les paraules reconegudes es guarden a la memòria (subtitles/cache.py): tornar a generar amb una altra llargada o estil és immediat."""
    status = Signal(str)
    progress = Signal(float)
    ok = Signal(list)                                                 # [(inici, final, text)] en segons de la línia de temps
    failed = Signal(str)

    def __init__(self, jobs: list, lang: str, model: str, max_chars: int, enhance: bool = True, translate: bool = False,
                 prompt: str = "", max_lines: int = 2):
        super().__init__()
        self.jobs, self.lang, self.model_name, self.max_chars = jobs, lang, model, max_chars
        self.enhance, self.translate, self.prompt = enhance, translate, prompt.strip()
        self.max_lines = max_lines
        self.cancelled = False

    def run(self) -> None:
        try:
            subs = self.transcribe_all()
        except _Cancelled:
            return
        except Exception as ex:
            logging.exception("Subtítols automàtics")
            self.failed.emit(str(ex)); return
        if not self.cancelled:
            self.ok.emit(subs)

    def check(self) -> None:
        if self.cancelled:
            raise _Cancelled()

    # ---- model i opcions
    def load_model(self):
        from faster_whisper import WhisperModel
        self.status.emit("Carregant el model… (la primera vegada es descarrega i pot trigar una estona)")
        root = str(DATA_DIR / "models")
        try:
            return WhisperModel(self.model_name, device="auto", compute_type="auto", download_root=root)
        except Exception:
            logging.exception("Model amb device=auto; es reintenta amb CPU")
            return WhisperModel(self.model_name, device="cpu", compute_type="int8", download_root=root)

    def initial_prompt(self) -> str | None:
        """Vocabulari de l'usuari + una frase amb puntuació en l'idioma triat (millora comes, punts i noms propis)."""
        terms = f"Vocabulari: {self.prompt}." if self.prompt else ""
        sample = PUNCT_PROMPT.get(self.lang, "")
        return (" ".join(x for x in (terms, sample) if x)) or None

    def transcribe(self, model, wav: str):
        base = dict(language=self.lang or None, task="translate" if self.translate else "transcribe", word_timestamps=True,
                    vad_filter=True, beam_size=5, initial_prompt=self.initial_prompt(), condition_on_previous_text=False)
        extra = dict(vad_parameters=dict(min_silence_duration_ms=500, speech_pad_ms=300),       # talla a les pauses de debò i no empasta frases
                     hallucination_silence_threshold=2.0, repetition_penalty=1.05)               # menys text inventat en silencis i bucles
        try:
            return model.transcribe(wav, **base, **extra)
        except TypeError:                                             # versió antiga de faster-whisper sense aquestes opcions
            logging.warning("faster-whisper antic: es transcriu sense les opcions avançades")
            return model.transcribe(wav, **base)

    # ---- un clip
    def extract_audio(self, j: dict, n: int) -> str:
        self.status.emit(f"Extraient l'àudio ({n}/{len(self.jobs)}): {j['name']}")
        fd, wav = tempfile.mkstemp(suffix=".wav"); os.close(fd)
        clean = ["-af", "highpass=f=80,lowpass=f=8000,dynaudnorm=f=150:g=15"] if self.enhance else []      # veu més clara i de volum uniforme
        r = run(["-v", "error", "-y", "-ss", f"{j['i']:.3f}", "-t", f"{j['span']:.3f}", "-i", j["path"],
                 "-vn", "-ac", "1", "-ar", 16000, *clean, "-c:a", "pcm_s16le", wav])
        if r.returncode:
            os.remove(wav)
            raise RuntimeError(f"FFmpeg no ha pogut extreure l'àudio de «{j['name']}».")
        return wav

    def recognise(self, model, j: dict, n: int, done: float, total: float):
        """→ (paraules en temps del fitxer, idioma detectat)."""
        wav = self.extract_audio(j, n)
        try:
            self.status.emit(f"Transcrivint ({n}/{len(self.jobs)}): {j['name']}")
            segs, info = self.transcribe(model, wav)
            lang = getattr(info, "language", "") or self.lang
            if not self.lang and lang:
                self.status.emit(f"Transcrivint ({n}/{len(self.jobs)}): {j['name']} · idioma detectat: {lang}")
            words, recent = [], []
            for seg in segs:
                self.check()
                self.progress.emit(min(1.0, (done + min(seg.end, j["span"])) / total))
                text = seg.text.strip()
                if is_hallucination(text, getattr(seg, "no_speech_prob", 0.0), getattr(seg, "avg_logprob", 0.0), recent):
                    continue
                recent = (recent + [normalized(text)])[-3:]
                ws = getattr(seg, "words", None)
                words += [(w.start, w.end, w.word) for w in ws] if ws else spread_words(seg.start, seg.end, seg.text)
            return words, lang
        finally:
            try:
                os.remove(wav)
            except OSError:
                pass

    # ---- tots els clips
    def transcribe_all(self) -> list:
        total = sum(j["span"] for j in self.jobs) or 1.0
        model, done, out = None, 0.0, []
        for n, j in enumerate(self.jobs, 1):
            self.check()
            key = cache.make_key(j, self.model_name, self.lang, self.translate, self.prompt, self.enhance)
            hit = cache.load(key)
            if hit is not None:
                self.status.emit(f"Transcripció ja feta ({n}/{len(self.jobs)}): {j['name']}")
                words = hit[0]
            else:
                if model is None:
                    model = self.load_model()
                    self.check()
                words, lang = self.recognise(model, j, n, done, total)
                cache.save(key, words, lang)
            tend = j["s"] + j["span"] / j["speed"]
            subs = []
            for a, z, txt in chunk_words(words, self.max_chars, max_lines=self.max_lines):   # de temps del fitxer a temps de la línia de temps
                ta = j["s"] + a / j["speed"]
                tz = min(tend, j["s"] + z / j["speed"])
                if tz - ta >= 0.05:
                    subs.append((ta, tz, txt))
            out += polish_timing(subs, limit_end=tend)
            done += j["span"]
            self.progress.emit(min(1.0, done / total))
        out.sort(key=lambda x: x[0])
        return out


class PipWorker(QThread):
    done = Signal(bool, str)

    def run(self) -> None:
        try:
            r = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "faster-whisper"],
                               capture_output=True, text=True, creationflags=NO_WINDOW)
            self.done.emit(r.returncode == 0, (r.stderr or r.stdout or "")[-700:])
        except Exception as ex:
            self.done.emit(False, str(ex))
