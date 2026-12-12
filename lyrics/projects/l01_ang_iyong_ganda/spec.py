# Ang Iyong Ganda (remake of a reference lyric edit; Tagalog). The song's 11 s instrumental intro is cut: audio.wav
# starts at 9.2 s of the original. Times below are written in ORIGINAL-song seconds and shifted by O.
# All timings from the audio: demucs vocals + backtracked onsets + alignment, held syllables build letter by letter.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
O = 9.2
END = 42.0 - O
END_CARD = 39.6 - O    # last "kalawakan" fades ~39.5
END_TITLE = ""         # song title/artist not known yet
INTRO = dict(kind="star", end=10.71 - O)   # video 1 (odd): star intro, ends 0.2 s before "ang"

BEATS = [0.37 + 0.9554 * i for i in range(34)]   # half-time pulse (slow ballad)


def h(*steps):
    return [(t - O, w) for t, w in steps]


def ph(*words):
    return dict(kind="phrase", words=[(t - O, w if isinstance(w, str) else [(a - O, b) for a, b in w]) for t, w in words])


def big(*steps):
    return dict(kind="big", t=steps[0][0] - O, word=h(*steps) if len(steps) > 1 else steps[0][1])


SCREENS = [
    ph((10.91, "ang"), (11.39, [(11.39, "i"), (11.82, "iyo"), (13.32, "iyoo"), (14.66, "iyooong")])),
    big((15.14, "GAN"), (15.64, "GANDA"), (16.43, "GANDAA"), (17.24, "GANDAA'Y")),
    ph((18.55, [(18.55, "u"), (19.03, "uma"), (19.51, "umaa"), (20.18, "umaabot")]), (21.46, "sa")),
    big((21.73, "BU"), (22.34, "BUU"), (23.16, "BUWAN")),
    ph((26.09, "ang"), (26.62, [(26.62, "ti"), (27.03, "tibo"), (28.15, "tiboo"), (29.20, "tibooo"),
                                (30.00, "tiboook")]), (30.25, "ng")),
    big((30.89, "PU"), (31.38, "PUSO"), (31.89, "PUSO'Y")),
    ph((33.71, [(33.71, "ri"), (34.25, "rinig")]), (34.71, "sa")),
    big((35.50, "KA"), (36.05, "KALA"), (36.62, "KALAWA"), (37.40, "KALAWAKA"), (38.06, "KALAWAKAN")),
]

HANDLES = [
    (14.85 - O, 0),   # ang iyooong
    (30.50 - O, 4),   # ang tiboook ng
    (35.05 - O, 6),   # rinig sa
]
AUDIO_CUT = 30.030
