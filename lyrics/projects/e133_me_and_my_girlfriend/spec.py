# E133 Me And My Girlfriend (remake). Lyrics from the old edit + missing "my" restored, checked with Whisper + CTC;
# ALL timings from the audio: demucs vocals + wav2vec2 alignment, each word at the START of its sound, checked
# on the vocal spectrogram. The 0-1.5 s vocal is a cut-off tail with no clear words, so the intro plays over it
# (as in the old edit).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.50           # keeps the video >= 17 s (long end card, as in the old edit)
END_CARD = 8.60       # "boyfriend" ends ~8.5
END_TITLE = ""        # song title/artist not known yet
INTRO = dict(kind="star", end=1.57)   # odd edit: star intro, ends 0.2 s before "it's" (1.77)

BEATS = [0.74, 1.25, 1.90, 2.41, 2.93, 3.41, 3.92, 4.57, 5.06, 5.57, 6.08, 6.57, 7.24, 7.73, 8.24]


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(1.77, "it's"), (2.01, "me"), (2.29, "and"), (2.39, "my")]),
    dict(kind="big", t=2.56, word=h((2.56, "GIRL"), (2.76, "GIRLFRIEND,"))),
    dict(kind="phrase", words=[(3.12, "me"), (3.53, "and"), (3.73, "my")]),
    dict(kind="big", t=3.87, word=h((3.87, "GIRL"), (4.02, "GIRLFRIEND"))),
    dict(kind="phrase", words=[(4.74, "down"), (5.07, "the"), (5.25, "road"), (5.71, "to"), (5.85, "the"),
                               (5.97, "very")]),
    dict(kind="big", t=6.32, word="END,"),
    dict(kind="phrase", words=[(6.80, "it's"), (7.10, "me"), (7.35, "and"), (7.55, "my")]),
    dict(kind="big", t=7.80, word=h((7.80, "BOY"), (8.00, "BOYFRIEND"))),
]

HANDLES = [
    (6.15, 4),    # down the road to the very
    (7.70, 6),    # it's me and my
]
