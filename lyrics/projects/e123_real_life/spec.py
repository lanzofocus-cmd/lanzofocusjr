# E123 Real Life (remake). Lyrics from the old edit + missing words restored ("it", "baby we real life made for
# each other", "with my dude", "and when the chickens tryna get in my crew"), checked with Whisper + CTC scoring;
# ALL timings from the audio: demucs vocals + wav2vec2 alignment, each word at the START of its sound.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 31.40
END_CARD = 28.90      # vocals end ~28.8
END_TITLE = ""        # song title/artist not known yet
INTRO = dict(kind="star", end=1.30)   # odd edit: star intro, ends 0.2 s before "you" (1.50)

BEATS = [round(2.81 + 0.6667 * i, 2) for i in range(-4, 45)]   # 90 BPM grid from the instrumental


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(1.50, "you"), (1.91, "the"), (2.07, "type"), (2.25, "of"), (2.41, "one"),
                               (2.56, "to"), (2.70, "marry")]),
    dict(kind="phrase", words=[(3.00, "and"), (3.08, "keep"), (3.59, "it")]),
    dict(kind="big", t=4.09, word=h((4.09, "MAR"), (4.30, "MARRIED"))),
    dict(kind="phrase", words=[(4.56, "I"), (5.04, "put"), (5.21, "the"), (5.40, "ring"), (5.63, "on"),
                               (5.74, "when"), (5.85, "you're"), (6.05, "ready")]),
    dict(kind="phrase", words=[(6.28, "we"), (6.46, "play"), (6.90, "our"), (7.09, "fantasies"), (7.85, "out"),
                               (7.93, "in"), (8.12, "real"), (8.41, "life")]),
    dict(kind="big", t=8.72, word="WAYS"),
    dict(kind="phrase", words=[(9.11, "and"), (9.42, "no"), (9.61, "final")]),
    dict(kind="big", t=9.93, word="FANTASY,"),
    dict(kind="phrase", words=[(10.42, "can"), (10.61, "we"), (10.83, "end"), (11.09, "these"), (11.41, "games")]),
    dict(kind="big", t=11.74, word="THOUGH?"),
    dict(kind="phrase", words=[(12.06, "you"), (12.23, "give"), (12.42, "me")]),
    dict(kind="big", t=12.57, word=h((12.57, "ENER"), (12.80, "ENERGY"))),
    dict(kind="phrase", words=[(13.05, "make"), (13.25, "me"), (13.42, "feel")]),
    dict(kind="big", t=13.75, word=h((13.75, "LIGHT"), (13.95, "LIGHTWEIGHT"))),
    dict(kind="phrase", words=[(14.42, "like"), (14.55, "the"), (14.73, "birds"), (14.94, "of"), (15.07, "a"),
                               (15.25, "feather")]),
    dict(kind="big", t=15.43, word=h((15.43, "BA"), (15.58, "BABY"))),
    dict(kind="phrase", words=[(15.76, "we"), (16.02, "real"), (16.40, "life"), (16.76, "made"), (17.08, "for"),
                               (17.19, "each"), (17.42, "other")]),
    dict(kind="phrase", words=[(17.57, "and"), (18.03, "it's"), (18.20, "hard"), (18.56, "to"), (18.70, "keep"),
                               (19.08, "my")]),
    dict(kind="big", t=19.32, word="COOL"),
    dict(kind="phrase", words=[(20.03, "when"), (20.40, "the"), (20.53, "b*tches"), (20.89, "tryna"), (21.23, "get"),
                               (21.47, "with"), (21.70, "my"), (22.07, "dude")]),
    dict(kind="phrase", words=[(22.40, "and"), (22.74, "when"), (23.07, "the"), (23.25, "chickens"), (23.56, "tryna"),
                               (23.92, "get"), (24.22, "in"), (24.41, "my"), (24.64, "crew")]),
    dict(kind="phrase", words=[(24.80, "'cause"), (25.08, "you're"), (25.23, "a"), (25.39, "one"), (25.63, "in"),
                               (25.73, "a")]),
    dict(kind="big", t=25.88, word="MILLION"),
    dict(kind="phrase", words=[(26.24, "there"), (26.38, "ain't"), (26.65, "a"), (26.73, "man"), (27.07, "like")]),
    dict(kind="big", t=27.40, word="YOU"),
]

HANDLES = [
    (2.86, 0),    # you the type of one to marry
    (11.56, 8),   # can we end these games
    (22.22, 19),  # when the b*tches tryna get with my dude
]
