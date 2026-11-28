"""Proves de la segmentació de subtítols (no necessiten PySide6 ni Whisper):  python -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from moviola_app.core.subtitle_text import chunk_words, is_hallucination, polish_timing, wrap_sub  # noqa: E402


def say(text, t0=0.0, per=0.35, gap=0.0):
    """Genera paraules amb temps a ritme constant."""
    out, t = [], t0
    for w in text.split():
        out.append((t, t + per * 0.9, w)); t += per + gap
    return out


class Wrap(unittest.TestCase):
    def test_short_text_untouched(self):
        self.assertEqual(wrap_sub("Hola a tothom", 38), "Hola a tothom")

    def test_balanced_two_lines(self):
        r = wrap_sub("Això és una frase una mica llarga que s'ha de partir en dues", 38).split("\n")
        self.assertEqual(len(r), 2)
        self.assertTrue(all(len(x) <= 38 for x in r), r)

    def test_not_ending_line_with_weak_word(self):
        r = wrap_sub("He parlat amb el meu germà de la casa que vam comprar l'any passat", 38).split("\n")
        self.assertNotIn(r[0].split()[-1].lower(), {"de", "la", "que", "el", "amb"}, r)

    def test_prefers_comma(self):
        r = wrap_sub("Quan vam arribar a la plaça, tothom ja havia marxat cap a casa", 36).split("\n")
        self.assertTrue(r[0].endswith(","), r)


class Chunk(unittest.TestCase):
    def test_respects_limits(self):
        subs = chunk_words(say("Aquesta és una frase molt llarga que no pot ocupar un sol subtítol perquè no hi cabria mai " * 2), 30)
        for a, z, txt in subs:
            lines = txt.split("\n")
            self.assertLessEqual(len(lines), 2)
            self.assertTrue(all(len(x) <= 32 for x in lines), lines)

    def test_no_overlap_and_ordered(self):
        subs = chunk_words(say("Hola. Com estàs? Jo molt bé, gràcies. I tu què fas avui? Res d'especial, la veritat."))
        for p, n in zip(subs, subs[1:]):
            self.assertLessEqual(p[1], n[0] + 1e-9)

    def test_splits_on_pause(self):
        w = say("primera part de la frase") + say("segona part després", t0=10.0)
        self.assertGreaterEqual(len(chunk_words(w)), 2)

    def test_one_line_mode(self):
        subs = chunk_words(say("Una frase bastant llarga que en mode d'una sola línia s'ha de tallar en més subtítols") , 24, max_lines=1)
        self.assertTrue(len(subs) >= 3)
        self.assertTrue(all("\n" not in s[2] and len(s[2]) <= 24 for s in subs), subs)

    def test_no_orphan_single_word(self):
        subs = chunk_words(say("Això és una frase de prova que acaba amb una paraula"), 20)
        self.assertTrue(all(len(s[2].split()) > 1 for s in subs), subs)

    def test_weak_word_not_at_end(self):
        subs = chunk_words(say("Vam anar a veure la casa del meu oncle que viu a la muntanya amb la seva dona"), 20, max_lines=1)
        for _, _, txt in subs[:-1]:
            self.assertNotIn(txt.split()[-1].lower(), {"de", "del", "la", "el", "a", "que", "amb", "i"}, subs)

    def test_empty(self):
        self.assertEqual(chunk_words([]), [])


class Timing(unittest.TestCase):
    def test_min_duration_and_reading_speed(self):
        out = polish_timing([(0.0, 0.3, "Hola"), (5.0, 5.3, "Això és una frase prou llarga per llegir amb calma")], limit_end=20)
        self.assertGreaterEqual(out[0][1] - out[0][0], 1.0)
        self.assertGreaterEqual(out[1][1] - out[1][0], len(out[1][2]) / 17 - 1e-9)

    def test_never_overlaps_next(self):
        out = polish_timing([(0.0, 0.5, "Un"), (0.8, 1.5, "Dos"), (1.6, 2.0, "Tres")], limit_end=3)
        for p, n in zip(out, out[1:]):
            self.assertLess(p[1], n[0])
        self.assertTrue(all(z > a for a, z, _ in out))

    def test_clip_end(self):
        out = polish_timing([(9.5, 9.7, "Final")], limit_end=10.0)
        self.assertLessEqual(out[0][1], 10.0)


class Hallucination(unittest.TestCase):
    def test_known_phrases(self):
        self.assertTrue(is_hallucination("Subtítols realitzats per la comunitat d'Amara.org"))
        self.assertTrue(is_hallucination("Subtítulos realizados por la comunidad de Amara.org"))
        self.assertFalse(is_hallucination("Bon dia a tothom"))

    def test_silence_segment(self):
        self.assertTrue(is_hallucination("Gràcies", no_speech_prob=0.9, avg_logprob=-1.5))
        self.assertFalse(is_hallucination("Gràcies", no_speech_prob=0.1, avg_logprob=-0.3))

    def test_loop(self):
        self.assertTrue(is_hallucination("Hola", recent=["hola", "hola"]))
        self.assertFalse(is_hallucination("Hola", recent=["adéu", "hola"]))


if __name__ == "__main__":
    unittest.main()
