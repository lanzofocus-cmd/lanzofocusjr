# E119 You And Me (remake). Lyrics from the old edit + missing words restored ("trash", "had", "so", "super",
# "but you make me feel some type of"), checked with Whisper + CTC scoring; ALL timings from the audio:
# demucs vocals + wav2vec2 alignment, each word at the START of its sound, checked on the vocal spectrogram.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 39.90
END_CARD = 37.60      # last "love" fades ~37.5
END_TITLE = ""        # song title/artist not known yet
INTRO = dict(kind="star", end=1.33)   # odd edit: star intro, ends 0.2 s before "what" (1.53)

BEATS = [round(1.56 + 0.4617 * i, 2) for i in range(80)]   # 130 BPM grid from the instrumental


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(1.53, "what"), (1.99, "you"), (2.23, "say,")]),
    dict(kind="phrase", words=[(3.58, "you"), (3.81, "and")]),
    dict(kind="big", t=4.05, word="ME"),
    dict(kind="phrase", words=[(5.42, "just"), (5.65, "forget"), (6.53, "about"), (6.87, "the")]),
    dict(kind="big", t=7.02, word="PAST"),
    dict(kind="phrase", words=[(7.77, "throw"), (8.39, "it"), (8.48, "in"), (8.74, "the")]),
    dict(kind="big", t=8.86, word="TRASH"),
    dict(kind="phrase", words=[(9.20, "what"), (9.31, "you"), (9.66, "say,")]),
    dict(kind="phrase", words=[(11.02, "you"), (11.25, "and")]),
    dict(kind="big", t=11.51, word="ME"),
    dict(kind="phrase", words=[(12.95, "live"), (13.20, "the"), (13.39, "life"), (13.81, "we"), (14.03, "never"),
                               (14.47, "had,")]),
    dict(kind="phrase", words=[(14.80, "like"), (15.29, "I'm"), (15.79, "never"), (15.97, "going")]),
    dict(kind="big", t=16.47, word="BACK"),
    dict(kind="phrase", words=[(20.85, "feel"), (21.07, "like"), (21.43, "sun"), (23.07, "on"), (23.27, "my")]),
    dict(kind="big", t=23.50, word="SKIN"),
    dict(kind="phrase", words=[(24.97, "so"), (25.35, "this"), (25.58, "is")]),
    dict(kind="big", t=25.94, word="LOVE"),
    dict(kind="phrase", words=[(27.26, "I"), (27.59, "know"), (27.85, "it")]),
    dict(kind="big", t=28.15, word="IS"),
    dict(kind="phrase", words=[(29.07, "I"), (29.29, "know"), (29.50, "it"), (29.62, "sounds"), (29.83, "super")]),
    dict(kind="big", t=30.13, word=h((30.13, "CLICHE"), (30.45, "CLICHEE"), (30.70, "CLICHEEE"))),
    dict(kind="phrase", words=[(31.11, "but"), (31.30, "you"), (31.51, "make"), (31.64, "me"), (31.85, "feel"),
                               (32.00, "some"), (32.18, "type"), (32.45, "of")]),
    dict(kind="big", t=32.66, word="WAY"),
    dict(kind="phrase", words=[(32.95, "this"), (33.80, "is"),
                               (34.29, h((34.29, "fa"), (34.55, "faa"), (34.80, "faaa"), (35.05, "faaalling,"))),
                               (35.36, h((35.36, "fa"), (35.65, "faa"), (35.95, "faaa"), (36.20, "faaalling"))),
                               (36.40, "in")]),
    dict(kind="big", t=36.62, word="LOVE"),
]

HANDLES = [
    (2.55, 0),    # what you say,
    (9.95, 7),    # what you say,
    (25.76, 15),  # so this is
]
