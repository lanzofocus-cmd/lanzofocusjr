# E204 Milkshake - Kelis (remake). Lyrics/order from the user's old edit captions; ALL timings from the audio:
# demucs vocals + wav2vec2 forced alignment + Whisper, each word placed at the START of its sound (backtracked
# vocal onset) and checked on the vocal spectrogram.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.50
END_CARD = 14.62      # "charge" ends ~14.56
END_TITLE = "Milkshake - Kelis"
INTRO = None          # first word "get" at 0.06 s: no room for an intro

BEATS = [0.84, 1.52, 2.18, 2.87, 3.53, 4.21, 4.88, 5.57, 6.23, 6.91, 7.58, 8.25, 8.93, 9.61, 10.27, 10.97, 11.62, 12.31, 12.97, 13.67, 14.32]  # instrumental beat track


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(0.06, "get"), (0.34, "out"), (0.57, "my")]),
    dict(kind="big", t=0.86, word=h((0.86, "HA"), (1.03, "HAA"), (1.20, "HAAY"))),
    dict(kind="phrase", words=[(1.47, "get"), (1.70, "out"), (1.94, "my"), (2.20, "hay"), (2.46, "b*tch")]),
    dict(kind="phrase", words=[(2.83, "get"), (3.04, "out"), (3.27, "my")]),
    dict(kind="big", t=3.46, word=h((3.46, "HA"), (3.64, "HAA"), (3.82, "HAAA"), (3.98, "HAAAY"))),
    dict(kind="phrase", words=[(4.18, "my"),
                               (4.35, h((4.35, "mi"), (4.41, "mii"), (4.47, "miii"), (4.53, "miiilksha"),
                                        (4.63, "miiilkshaa"), (4.70, "miiilkshaaa"), (4.78, "miiilkshaaake"))),
                               (4.85, "brings"), (5.20, "all"), (5.33, "the"), (5.49, "boys"), (5.84, "to"),
                               (5.93, "the")]),
    dict(kind="big", t=6.14, word=h((6.14, "YA"), (6.28, "YAA"), (6.40, "YAAA"), (6.50, "YAAARD"))),
    dict(kind="phrase", words=[(6.59, "and"), (6.84, "they're"), (7.13, "like"), (7.81, "it's"),
                               (8.17, "better"), (8.54, "than")]),
    dict(kind="big", t=8.85, word=h((8.85, "YOU"), (9.00, "YOOU"), (9.13, "YOOOU"), (9.27, "YOOOURS"))),
    dict(kind="phrase", words=[(9.58, "damn"),
                               (9.96, h((9.96, "ri"), (10.05, "rii"), (10.13, "riii"), (10.22, "riiight"))),
                               (10.51, "it's"), (10.88, "better"), (11.27, "than")]),
    dict(kind="big", t=11.61, word=h((11.61, "YOU"), (11.73, "YOOU"), (11.86, "YOOOURS"))),
    dict(kind="phrase", words=[(11.95, "I"), (12.11, "can"), (12.23, "teach"), (12.64, "you"), (13.22, "but"),
                               (13.40, "I"), (13.59, "have"), (13.91, "to")]),
    dict(kind="big", t=14.23, word="CHARGE"),
]

HANDLES = [
    (2.62, 2),    # get out my hay b*tch
    (8.66, 7),    # and they're like it's better than
    (11.37, 9),   # damn riiight it's better than
]
