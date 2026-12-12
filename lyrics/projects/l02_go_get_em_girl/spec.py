# Go Get 'Em Girl (remake of a reference lyric edit). ALL timings from the audio: demucs vocals + wav2vec2
# alignment + Whisper, each word at the START of its sound (backtracked onset). Audio padded with silence to 17.3 s.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.20
END_CARD = 14.35      # last "girl" ends ~14.2
END_TITLE = ""        # song title/artist not known yet
INTRO = None          # first "oh" at 0.46 s: no room for the skull intro

BEATS = [0.30, 1.07, 1.86, 2.65, 3.39, 4.13, 4.88, 5.62, 6.36, 7.15, 7.89, 8.64, 9.38, 10.12, 10.87, 11.61, 12.35,
         13.10, 13.86, 14.63]   # every other beat of the instrumental (161 BPM)

SCREENS = [
    dict(kind="phrase", words=[(0.46, "oh,"), (2.46, "oh")]),
    dict(kind="phrase", words=[(4.46, "you"), (4.75, "looking"), (5.28, "good")]),
    dict(kind="big", t=5.68, word="GIRL"),
    dict(kind="phrase", words=[(6.51, "go,"), (6.76, "go,"), (6.97, "go"), (7.25, "get"), (7.55, "'em")]),
    dict(kind="big", t=7.79, word="GIRL"),
    dict(kind="phrase", words=[(8.46, "go,"), (8.70, "go,"), (8.97, "go"), (9.25, "get"), (9.35, "'em")]),
    dict(kind="big", t=9.57, word="GIRL"),
    dict(kind="phrase", words=[(10.45, "go,"), (10.69, "go,"), (10.97, "go,"), (11.27, "go,"), (11.44, "go,"),
                               (11.70, "go")]),
    dict(kind="phrase", words=[(12.45, "you"), (12.65, "looking"), (13.24, "good")]),
    dict(kind="big", t=13.70, word="GIRL"),
]

HANDLES = [
    (3.20, 0),    # oh, oh
    (11.95, 7),   # go, go, go, go, go, go
]
AUDIO_CUT = 14.570
