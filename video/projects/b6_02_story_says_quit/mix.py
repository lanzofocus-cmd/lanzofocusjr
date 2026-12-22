"""Mix plan for video 152 (used by tools_mix.py).

Shape: the song's beat drops every time STOP falls. In the cold open it slams in with STOP and the rewind grabs
the tape, song and all; it comes back under "This is the story of you" and drops again exactly on the day-47 STOP,
then drives through the refusal, takes a breath before "WAIT.",
lifts for the climb, cuts out when the typing stops, and returns with the hood falling. It closes in under the
gold handwriting and opens up on the DING. Every big moment gets a riser and a sub boom with harmonics that
still read on a phone speaker.
"""
import numpy as np
from scipy.signal import butter, sosfilt

DROP = 11.54                    # where the song's beat drops, in the track
HOOK_STOP, DAY47_STOP = 1.31, 14.78
# the beat drops every time STOP falls: in the cold open (then the rewind grabs the tape and the song with it),
# and again on day 47, where it keeps driving through the refusal
MUSIC_CLIPS = [(0.0, DROP - HOOK_STOP, 1.85, 0.32),
               (DAY47_STOP - DROP, 0.0, None, 0.0)]
MUSIC_AT = DAY47_STOP - DROP
MUSIC_LEVEL_DB = -5.5
VOICE_DB = 0.0
SFX_DB = -6.0
HITS_DB = 0.0
DUCK_DB = 6.0
HIT_DUCK_MUSIC_DB = 0.0         # nothing pushes the music down when it drops
SFX_REVERB = 0.22
HITS_REVERB = 0.5
FADE_OUT = 1.6

#              time   dB
MUSIC_DB = [(0.0, 2.0), (1.2, 2.0), (1.31, 6.0), (2.2, 6.0),                    # hook: the drop, full
            (3.24, 6.0), (14.6, 6.0), (14.78, 5.0), (18.6, 5.0), (19.6, 2.0),   # day 47: the drop, full
            (19.95, -4.0), (20.13, 0.0),                                        # a breath before "WAIT."
            (28.7, 0.0), (29.3, 2.0), (34.3, 2.0), (34.58, -60.0), (35.14, -60.0), (35.2, 0.5),   # climb, silence
            (42.8, 0.5), (43.3, -6.0), (44.55, -6.0), (44.6, 1.5), (46.5, 1.5), (47.5, 0.0)]
MUSIC_MUFFLE = [(42.8, 0.0), (43.3, 0.8), (44.55, 0.8), (44.6, 0.0)]


def _t(sr, sec):
    return np.arange(int(sec * sr)) / sr


def _lp(x, f, sr, order=2):
    return sosfilt(butter(order, f, "low", fs=sr, output="sos"), x, axis=0)


def _hp(x, f, sr, order=2):
    return sosfilt(butter(order, f, "high", fs=sr, output="sos"), x, axis=0)


def boom(sr, gain=1.0, f0=95.0, f1=33.0, length=2.4, seed=0, crack=0.9):
    """Cinematic hit: pitch-dropping sub, saturated harmonics (audible on phones), a crack and a rumble."""
    rng = np.random.default_rng(seed)
    t = _t(sr, length)
    f = f1 + (f0 - f1) * np.exp(-t / 0.11)
    sub = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t / 0.6)
    harm = _hp(np.tanh(4.0 * sub), 110, sr) * 0.75
    crack = _lp(rng.standard_normal(len(t)), 2800, sr) * np.exp(-t / 0.022) * crack
    rum = _lp(rng.standard_normal((len(t), 2)), 180, sr, 4) * np.exp(-t / 0.7)[:, None] * 2.2
    mono = sub + harm + crack
    s = mono[:, None] + rum
    s *= np.minimum(1, t / 0.002)[:, None]
    return s / np.abs(s).max() * gain


def riser(sr, length, gain=0.4, bright=False, seed=1):
    """Tension into a hit: noise opening up, a climbing tone with quickening tremolo; ends dead on time."""
    rng = np.random.default_rng(seed)
    t = _t(sr, length)
    u = t / length
    n = rng.standard_normal((len(t), 2))
    fc = 300 * (30 if bright else 18) ** u                   # one-pole low-pass sweeping open
    a = np.exp(-2 * np.pi * fc / sr)
    y = np.zeros_like(n)
    acc = np.zeros(2)
    for i in range(len(t)):
        acc = a[i] * acc + (1 - a[i]) * n[i]
        y[i] = acc
    y = _hp(y, 250, sr) * 3.0
    base = 220 if not bright else 440
    ph = 2 * np.pi * np.cumsum(base * 2 ** (1.6 * u)) / sr
    trem = 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(4 + 20 * u ** 2) / sr)
    tone = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.2 * np.sin(1.5 * ph)) * trem * 0.35
    s = (y + tone[:, None]) * (u ** 2.2)[:, None]
    s[-int(0.006 * sr):] *= np.linspace(1, 0, int(0.006 * sr))[:, None]
    return s / np.abs(s).max() * gain


def suck(sr, length=0.7, gain=0.35, seed=2):
    """Reverse swell: air rushing in, cut right at the hit."""
    rng = np.random.default_rng(seed)
    t = _t(sr, length)
    s = _lp(rng.standard_normal((len(t), 2)), 3000, sr) * np.exp((t - length) / 0.18)[:, None]
    s[-int(0.004 * sr):] *= np.linspace(1, 0, int(0.004 * sr))[:, None]
    return s / np.abs(s).max() * gain


def tape_stop(x, sr, at, length=0.32):
    """From `at` seconds, slow the sound to a stop over `length` (like the rewind grabbing the tape)."""
    a = int(at * sr)
    if a >= len(x):
        return x
    k = int(length * sr)
    u = np.arange(k) / k
    pos = a + np.cumsum(1 - u) # playback speed falls from 1 to 0
    pos = np.clip(pos, 0, len(x) - 1)
    seg = np.stack([np.interp(pos, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], axis=1)
    seg *= (1 - u)[:, None] ** 0.5
    out = x.copy()
    out[a:a + k] = seg[:len(out) - a]
    out[a + k:] = 0
    return out


def _add(out, s, at, sr):
    a = int(at * sr)
    if a < 0:
        s, a = s[-a:], 0
    k = min(len(s), len(out) - a)
    if k > 0:
        out[a:a + k] += s[:k]


def impacts(sr, end):
    out = np.zeros((int(end * sr) + sr, 2))
    # the hook: tension, the slam, and the rewind grabbing the tape
    hook = np.zeros_like(out)
    _add(hook, riser(sr, 0.95, 0.22, seed=11), 1.31 - 0.95, sr)
    _add(hook, boom(sr, 0.6, seed=1, crack=0.5), 1.31, sr)
    out += tape_stop(hook, sr, 1.85)
    _add(out, boom(sr, 0.28, 70, 30, 1.6, seed=2), 3.12, sr)                  # the story starts
    _add(out, boom(sr, 0.42, 85, 34, 1.8, seed=3), 11.24, sr)                 # TIRED lands on you
    _add(out, riser(sr, 1.5, 0.45, seed=12), 14.78 - 1.5, sr)                 # day 47 again...
    _add(out, boom(sr, 0.6, 100, 31, 2.8, seed=4, crack=0.5), 14.78, sr)      # STOP, under the song's drop
    _add(out, boom(sr, 0.8, 90, 32, 2.4, seed=5), 18.19, sr)                  # STOP topples and cracks
    _add(out, suck(sr, 0.6, 0.3), 20.06 - 0.6, sr)
    _add(out, boom(sr, 0.6, 90, 34, 2.0, seed=6), 20.06, sr)                  # "WAIT."
    for t_, g in ((24.89, 0.5), (26.97, 0.6), (28.63, 0.78)):                 # the words crash into stairs
        _add(out, boom(sr, g, 92, 33, 2.0, seed=int(t_)), t_, sr)
    _add(out, riser(sr, 1.3, 0.38, seed=13), 34.55 - 1.3, sr)                 # top of the climb
    _add(out, boom(sr, 0.85, 85, 30, 3.0, seed=7, crack=0.25), 35.16, sr)                  # the hood falls
    _add(out, boom(sr, 0.25, 60, 30, 1.6, seed=8, crack=0.0), 37.66, sr)                 # a hand on the old hand
    _add(out, riser(sr, 1.45, 0.34, bright=True, seed=14), 44.59 - 1.45, sr)  # the gold writes itself
    _add(out, boom(sr, 0.7, 110, 36, 2.6, seed=9), 44.59, sr)                 # DING
    _add(out, boom(sr, 0.45, 80, 32, 2.4, seed=10), 47.75, sr)                # the question
    return out
