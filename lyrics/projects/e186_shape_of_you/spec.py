# E186 Shape Of You - Ed Sheeran (remake). Lyrics from the old edit + the missing words restored; ALL timings
# from the audio: demucs vocals + wav2vec2 forced alignment + Whisper, each word at the START of its sound
# (backtracked vocal onset, never later than the aligner) and checked on the vocal spectrogram.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 33.90
END_CARD = 31.45      # last "me" fades out ~31.4
END_TITLE = "Shape Of You - Ed Sheeran"
INTRO = dict(kind="skull", end=1.17)   # even edit: skull intro, ends 0.2 s before "the" (1.37)

BEATS = [round(0.65 + 0.4667 * i, 2) for i in range(66)]   # 128.6 BPM beat grid from the mix


def h(*steps):
    return list(steps)


SCREENS = [
    dict(kind="phrase", words=[(1.37, "the"), (1.51, "club"), (1.88, "isn't"), (2.19, "the"), (2.32, "best"),
                               (2.58, "place"), (2.93, "to"), (3.10, "find"), (3.29, "a")]),
    dict(kind="big", t=3.44, word="LOVER"),
    dict(kind="phrase", words=[(3.74, "so"), (3.90, "the"), (4.06, "bar"), (4.49, "is"), (4.66, "where"),
                               (4.97, "I")]),
    dict(kind="big", t=5.13, word=h((5.13, "GO"), (5.45, "GOO"), (5.78, "GOOO"), (6.12, "GOOOO"))),
    dict(kind="phrase", words=[(6.56, "me"), (6.68, "and"), (6.77, "my"), (7.02, "friends"), (7.33, "at"),
                               (7.60, "the"), (7.81, "table"), (8.12, "doing")]),
    dict(kind="big", t=8.36, word="SHOTS"),
    dict(kind="phrase", words=[(8.71, "drinking"), (9.05, "fast"), (9.32, "and"), (9.51, "then"), (9.70, "we"),
                               (9.85, "talk")]),
    dict(kind="big", t=10.11, word="SLOW"),
    dict(kind="phrase", words=[(10.86, "and"), (11.06, "you"), (11.38, "come"), (11.65, "over"), (11.88, "and"),
                               (11.96, "start"), (12.21, "up"), (12.40, "a"), (12.50, "conversation"),
                               (13.13, "with"), (13.25, "just"), (13.67, "me")]),
    dict(kind="phrase", words=[(13.89, "and"), (14.01, "trust"), (14.32, "me"), (14.56, "I'll"), (14.69, "give"),
                               (14.96, "it"), (15.08, "a")]),
    dict(kind="big", t=15.18, word=h((15.18, "CHA"), (15.30, "CHAA"), (15.42, "CHAAA"), (15.54, "CHAAAA"),
                                     (15.64, "CHAAAANCE"))),
    dict(kind="phrase", words=[(15.76, "now"),
                               (15.88, h((15.88, "ta"), (16.02, "taa"), (16.14, "taaa"), (16.26, "taaaake"))),
                               (16.41, "my"), (16.58, "hand")]),
    dict(kind="phrase", words=[(17.00, "stop"), (17.31, "put"), (17.48, "Van"), (17.66, "the"), (17.82, "Man"),
                               (17.97, "on"), (18.06, "the")]),
    dict(kind="big", t=18.26, word="JUKEBOX"),
    dict(kind="phrase", words=[(18.89, "and"), (19.09, "then"), (19.37, "we"), (19.63, "start"), (19.93, "to"),
                               (20.10, "dance"), (20.47, "and"), (20.60, "now"), (20.80, "I'm"),
                               (20.92, "singing")]),
    dict(kind="big", t=21.28, word="LIKE"),
    dict(kind="phrase", words=[(21.58, "girl"), (21.90, "you"), (22.16, "know"), (22.60, "I"), (22.81, "want"),
                               (23.11, "your")]),
    dict(kind="big", t=23.44, word=h((23.44, "LO"), (23.62, "LOO"), (23.80, "LOOVE"))),
    dict(kind="phrase", words=[(24.02, "your"), (24.26, "love"), (24.47, "was"),
                               (24.68, h((24.68, "ha"), (24.78, "haa"), (24.88, "haaa"), (25.00, "haaandma"),
                                         (25.10, "haaandmaa"), (25.20, "haaandmaaade"))),
                               (25.30, "for"),
                               (25.61, h((25.61, "so"), (25.72, "some"), (25.85, "somebo"), (25.96, "somebody"),
                                         (26.06, "somebodyy"), (26.14, "somebodyyy"), (26.22, "somebodyyyy"))),
                               (26.30, "like")]),
    dict(kind="big", t=26.61, word="ME"),
    dict(kind="phrase", words=[(27.14, "come"), (27.34, "on"), (27.44, "now"), (27.81, "follow"), (28.14, "my")]),
    dict(kind="big", t=28.45, word="LEAD"),
    dict(kind="phrase", words=[(29.01, "I"), (29.19, "may"), (29.52, "be"), (29.66, "crazy"), (30.26, "don't"),
                               (30.57, "mind")]),
    dict(kind="big", t=30.93, word="ME"),
]

HANDLES = [
    (8.22, 4),    # me and my friends at the table doing
    (23.24, 16),  # girl you know I want your
    (30.68, 22),  # I may be crazy don't mind
]
