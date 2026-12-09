# E183 Talking Body - Tove Lo (remake). Lyrics from the old edit + missing words restored ("you", "right", "and on");
# ALL timings from the audio: demucs vocals + wav2vec2 alignment + Whisper, each word at the START of its sound
# (backtracked vocal onset) and checked on the vocal spectrogram.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 27.80
END_CARD = 25.50      # last "oooonn" fades ~25.4
END_TITLE = "Talking Body - Tove Lo"
INTRO = dict(kind="star", end=0.20)   # odd edit: very fast star intro, "let's" at 0.22 (no delay)

BEATS = [round(0.09 + 0.5 * i, 2) for i in range(51)]   # ~120 BPM grid from the instrumental


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(0.22, "let's"), (0.52, "go"),
                               (0.99, h((0.99, "o"), (1.10, "oo"), (1.20, "ooo"), (1.30, "oooo"), (1.40, "oooonn"))),
                               (1.49, "and"), (1.77, "on"), (2.27, "and")]),
    dict(kind="big", t=2.59, word="ON"),
    dict(kind="phrase", words=[(3.38, "and"), (3.50, "on")]),
    dict(kind="phrase", words=[(4.21, "let's"), (4.52, "go"), (4.58, "on"), (4.99, "and")]),
    dict(kind="big", t=5.74, word=h((5.74, "OO"), (6.25, "OOO"), (6.75, "OOOO"), (7.30, "OOOONN"))),
    dict(kind="phrase", words=[(8.20, "let's")]),
    dict(kind="big", t=8.38, word="GO"),
    dict(kind="phrase", words=[(9.40, "oh"), (9.73, "now"), (10.63, "if"), (10.71, "we're"), (11.02, "talking")]),
    dict(kind="big", t=11.51, word=h((11.51, "BO"), (11.72, "BOO"), (11.92, "BOOO"), (12.12, "BOOODY"),
                                     (12.24, "BOOODYY"), (12.34, "BOOODYYY"))),
    dict(kind="phrase", words=[(12.46, "you"), (13.23, "got"), (13.59, "a"),
                               (13.93, h((13.93, "pe"), (14.04, "pee"), (14.15, "peee"), (14.28, "peeerfect")))]),
    dict(kind="big", t=14.50, word="ONE"),
    dict(kind="phrase", words=[(14.66, "so"), (14.98, "put"), (15.26, "it"), (15.55, "on")]),
    dict(kind="big", t=15.99, word="ME"),
    dict(kind="phrase", words=[(17.18, "swear"), (17.63, "it"),
                               (17.77, h((17.77, "wo"), (17.84, "woo"), (17.91, "wooon't"))),
                               (18.00, "take"), (18.23, "you")]),
    dict(kind="big", t=18.63, word="LONG"),
    dict(kind="phrase", words=[(19.13, "if"), (19.23, "you"), (19.48, "love"), (19.74, "me"), (20.02, "right")]),
    dict(kind="phrase", words=[(21.25, "we"), (21.48, "f*ck"), (21.75, "for")]),
    dict(kind="big", t=21.87, word=h((21.87, "LI"), (22.04, "LII"), (22.20, "LIII"), (22.36, "LIIIIFE"))),
    dict(kind="phrase", words=[(23.04, "on"), (23.56, "and"), (23.87, "on"), (24.30, "and")]),
    dict(kind="big", t=24.64, word=h((24.64, "OO"), (24.85, "OOO"), (25.05, "OOOO"), (25.25, "OOOONN"))),
]

HANDLES = [
    (11.25, 7),   # oh now if we're talking
    (18.42, 13),  # swear it wooon't take you
    (20.45, 15),  # if you love me right
]
