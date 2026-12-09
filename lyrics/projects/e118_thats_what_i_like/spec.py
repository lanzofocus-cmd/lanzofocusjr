# E118 That's What I Like - Bruno Mars (remake). Lyrics from the old edit + missing words restored ("just to put
# a smile on it", "so", "on ice", the repeated "that's what I like" lines); ALL timings from the audio: demucs
# vocals + wav2vec2 alignment + Whisper, each word at the START of its sound, checked on the vocal spectrogram.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 24.50
END_CARD = 22.35      # vocals end ~22.2
END_TITLE = "That's What I Like - Bruno Mars"
INTRO = None          # "just" starts at 0.09 s: no room for the skull intro

BEATS = [round(0.60 + 0.4448 * i, 2) for i in range(54)]   # 135 BPM grid from the instrumental


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(0.09, "just"), (0.37, "to"), (0.57, "put"), (0.77, "a"), (0.83, "smile"),
                               (1.06, "on"), (1.15, "it")]),
    dict(kind="phrase", words=[(1.92, "you"), (2.14, "deserve"), (2.60, "it"), (2.82, "baby,"), (3.29, "you"),
                               (3.51, "deserve"), (3.66, "it")]),
    dict(kind="big", t=3.98, word=h((3.98, "ALL"), (4.35, "ALLL"), (4.70, "ALLLL"))),
    dict(kind="phrase", words=[(5.25, "and"), (5.42, "I'm"), (5.84, "gonna"), (6.35, "give"), (6.82, "it"),
                               (7.00, "to")]),
    dict(kind="big", t=7.10, word=h((7.10, "YOU"), (7.32, "YOUU"), (7.52, "YOUUU"))),
    dict(kind="phrase", words=[(7.73, "gold"), (8.20, "jewelry"), (9.09, "shining"), (9.95, "so")]),
    dict(kind="big", t=10.44, word="BRIGHT"),
    dict(kind="phrase", words=[(11.15, h((11.15, "straw"), (11.85, "strawber"), (12.30, "strawberry"))),
                               (12.71, h((12.71, "cham"), (13.18, "champagne"))), (13.73, "on")]),
    dict(kind="big", t=14.00, word="ICE"),
    dict(kind="phrase", words=[(14.77, "lucky"), (15.23, "for"), (15.37, "you,"), (15.63, "that's"),
                               (15.91, "what"), (16.07, "I")]),
    dict(kind="big", t=16.34, word="LIKE"),
    dict(kind="phrase", words=[(16.96, "that's"), (17.24, "what"), (17.48, "I"), (17.71, "like")]),
    dict(kind="phrase", words=[(18.36, "lucky"), (18.76, "for"), (18.96, "you,"), (19.21, "that's"),
                               (19.48, "what"), (19.66, "I"), (19.96, "like")]),
    dict(kind="phrase", words=[(20.53, "that's"), (20.81, "what"), (21.00, "I")]),
    dict(kind="big", t=21.15, word="LIKE"),
]

HANDLES = [
    (1.45, 0),    # just to put a smile on it
    (17.95, 11),  # that's what I like
    (20.15, 12),  # lucky for you, that's what I like
]
