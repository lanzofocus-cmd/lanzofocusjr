# "WYW / My Sweet Thing" (title and artist not confirmed yet)
# Timings from the audio only: isolated vocals (demucs) + wav2vec2 CTC forced alignment + onsets,
# checked on the vocal spectrogram. The four "my sweet thing / place to my heart" rounds repeat
# every ~4.09-4.12 s and are locked to round 1 (anchors: "my" and "place" onsets per round).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 30.70          # audio already fades out (low-passed tail), no TikTok outro sound in it
END_CARD = 28.35     # last sung word "at" 28.08-28.30
END_TITLE = ""       # song name unknown: left off until confirmed
INTRO = dict(kind="star", end=0.566)   # fast star intro (user asked): ends 0.2 s before "says" (0.766)

BEATS = [0.09, 0.6, 1.11, 1.65, 2.14, 2.67, 3.16, 3.69, 4.2, 4.72, 5.24, 5.75, 6.26, 6.83, 7.34, 7.77,
         8.31, 8.82, 9.34, 9.85, 10.36, 10.94, 11.44, 11.92, 12.41, 12.94, 13.43, 13.93, 14.47, 14.95,
         15.45, 15.99, 16.52, 17.03, 17.54, 18.04, 18.56, 19.02, 19.57, 20.09, 20.58, 21.04, 21.47,
         21.93, 22.38, 22.92, 23.41, 23.93, 24.43, 24.94, 25.46, 25.96, 26.48, 26.85, 27.26, 27.77, 28.26]


def held(base, stretched, t0, t_end, step_letters):
    """Variants that add one letter at a time, evenly over the held part [t0+lead, t_end)."""
    out = [(t0, base)]
    n = len(step_letters)
    lead = 0.22
    for i, v in enumerate(step_letters):
        out.append((t0 + lead + (t_end - t0 - lead) * i / n, v))
    return out


def rnd(off, big_thing, big_heart, sweet_fix=0.0):
    """One 'my sweet thing / place to my heart / is where you at' round, offset from round 1."""
    my, sweet, thing = 4.72 + off, 5.12 + off + sweet_fix, 5.75 + off
    place, to, my2, heart = 6.22 + off, 6.52 + off, 6.77 + off, 7.02 + off
    sw = [(sweet, "swee"), (sweet + 0.26, "sweee"), (sweet + 0.46, "sweeet")]
    scr = []
    if big_thing:
        scr.append(dict(kind="phrase", words=[(my, "my"), (sweet, sw)]))
        scr.append(dict(kind="big", t=thing, word="THING"))
    else:
        scr.append(dict(kind="phrase", words=[(my, "my"), (sweet, sw), (thing, "thing")]))
    if big_heart:
        scr.append(dict(kind="phrase", words=[(place, "place"), (to, "to"), (my2, "my")]))
        scr.append(dict(kind="big", t=heart, word=[(heart, "HEA"), (heart + 0.20, "HEAA"), (heart + 0.36, "HEAART")]))
    else:
        scr.append(dict(kind="phrase", words=[(place, "place"), (to, "to"), (my2, "my"),
                                              (heart, [(heart, "hea"), (heart + 0.20, "heaa"), (heart + 0.36, "heaart")])]))
    return scr


SCREENS = [
    dict(kind="phrase", words=[(0.85, "says"), (1.43, "your")]),
    dict(kind="big", t=1.58, word=[(1.58, "SMI"), (1.95, "SMII"), (2.32, "SMIII"),
                                           (2.70, "SMIIILE"), (3.05, "SMIIILEE"), (3.38, "SMIIILEEE")]),
    dict(kind="phrase", words=[(3.69, "where"), (4.04, "you"), (4.21, "at")]),
]
# round 1 (4.72): THING + HEART big
SCREENS += rnd(0.00, True, True)
SCREENS.append(dict(kind="phrase", words=[(7.50, "is"), (7.78, "where"), (8.13, "you"), (8.30, "at")]))
# round 2 (8.82): HEART big
SCREENS += rnd(4.10, False, True, sweet_fix=-0.05)  # "sweet" onset 9.17
SCREENS.append(dict(kind="phrase", words=[(11.59, "is"), (11.88, "where"), (12.22, "you"), (12.46, "at")]))
# round 3 (12.91): THING big
SCREENS += rnd(8.19, True, False)
SCREENS.append(dict(kind="phrase", words=[(15.69, "is"), (15.97, "where"), (16.32, "you"), (16.49, "at")]))
# round 4 (17.03): HEART big
SCREENS += rnd(12.31, False, True)
SCREENS.append(dict(kind="phrase", words=[(19.81, "is"), (20.09, "where"), (20.31, "you"), (20.45, "at")]))
# come back and BAAACK (x2, second round +4.10)
SCREENS += [
    dict(kind="phrase", words=[(20.58, "come"), (20.86, "back"), (21.17, "and")]),
    dict(kind="big", t=21.37, word=[(21.37, "BA"), (21.62, "BAA"), (21.87, "BAAA"), (22.12, "BAAACK")]),
    dict(kind="phrase", words=[(22.62, "my"), (23.10, [(23.10, "swee"), (23.33, "sweee"), (23.52, "sweeet")]),
                               (23.70, "where"), (24.20, "you"), (24.50, "at")]),
    dict(kind="phrase", words=[(24.68, "come"), (24.96, "back"), (25.25, "and")]),
    dict(kind="big", t=25.47, word=[(25.47, "BA"), (25.72, "BAA"), (25.97, "BAAA"), (26.22, "BAAACK")]),
    dict(kind="phrase", words=[(26.74, "my"), (27.21, [(27.21, "swee"), (27.44, "sweeet")]), (27.61, "where"), (27.81, "you"), (28.08, "at")]),
]


def _find(first_word_t):
    for i, sc in enumerate(SCREENS):
        if sc["kind"] == "phrase" and abs(sc["words"][0][0] - first_word_t) < 1e-6:
            return i
    raise KeyError(first_word_t)


# handles (3): after the lyric has landed, until the screen changes
HANDLES = [
    (4.36, _find(3.69)),           # where you at
    (9.95 + 0.0, _find(8.82)),     # my sweet thing (round 2)
    (15.64, _find(6.22 + 8.19)),   # place to my heart (round 3), after "heaart" completes
]


# --- timing pass 2: snap every word to the START of its sound (backtracked vocal onset, the beginning of the
# consonant/energy rise) instead of the loudness peak; never moved later. Verified on the spectrogram for the
# moves > 0.05 s. Held-word steps shift with their word.
SNAP = {0.85: 0.766, 3.69: 3.646, 4.04: 4.011, 4.72: 4.65, 5.75: 5.712, 6.22: 6.165, 6.52: 6.496, 6.77: 6.705,
        7.02: 6.966, 7.78: 7.738, 8.13: 8.075, 8.3: 8.249, 8.82: 8.771, 9.17: 9.102, 9.85: 9.816, 10.32: 10.269,
        10.62: 10.588, 10.87: 10.844, 11.12: 11.093, 11.59: 11.505, 11.88: 11.86, 12.22: 12.173, 12.46: 12.405,
        12.91: 12.875, 13.94: 13.909, 14.41: 14.385, 14.71: 14.663, 14.96: 14.907, 15.21: 15.174, 15.97: 15.952,
        16.32: 16.266, 16.49: 16.44, 17.03: 16.997, 18.06: 18.019, 18.53: 18.483, 18.83: 18.773, 19.08: 19.04,
        19.33: 19.273, 20.09: 20.027, 20.31: 20.283, 20.45: 20.387, 20.58: 20.509, 20.86: 20.846, 21.17: 21.107,
        21.37: 21.328, 22.62: 22.593, 23.1: 23.017, 23.7: 23.679, 24.68: 24.631, 24.96: 24.938, 25.25: 25.188,
        25.47: 25.432, 26.74: 26.697, 27.21: 27.196, 27.61: 27.568, 27.81: 27.765}


def _shift(w, d):
    return w if isinstance(w, str) else [(tt + d, v) for tt, v in w]


for _sc in SCREENS:
    if _sc["kind"] == "big":
        _n = SNAP.get(round(_sc["t"], 2))
        if _n is not None:
            _d = _n - _sc["t"]; _sc["t"] = _n; _sc["word"] = _shift(_sc["word"], _d)
    else:
        _new = []
        for _t, _w in _sc["words"]:
            _n = SNAP.get(round(_t, 2))
            _new.append((_n, _shift(_w, _n - _t)) if _n is not None else (_t, _w))
        _sc["words"] = _new
