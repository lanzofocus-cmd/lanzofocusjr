"""Cinematic mix + master for projects that have a projects/<name>/mix.py (build.sh uses it automatically).

Usage: python3 tools_mix.py projects/<name> sfx.wav out.wav [music.m4a]

Buses:
  voice   high-pass, low-mid clean-up, presence and air lift, compression: it sits on top and reads on a phone
  music   placed on the timeline (MUSIC_AT = video time of the track's first sample, or MUSIC_CLIPS = several cuts of
          the song, each optionally ending in a tape stop), then automated by the project
          (MUSIC_DB breakpoints, MUSIC_MUFFLE breakpoints = how much of it goes through a low-pass), ducked under
          the voice and under the big hits
  sfx     tools_sfx.py's track (whooshes + sfx_extra.py), with a room reverb send
  hits    the project's impacts(SR, end) layer (sub booms, risers...), with a bigger reverb send
Master: glue compression, a look-ahead peak limiter, then the whole thing set to -14 LUFS (TikTok / Shorts level),
true peak about -1 dB. Unlike ffmpeg's dynamic loudnorm this keeps the hits louder than the talking.
Needs scipy (pip install scipy).
"""
import importlib.util
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

SR = 44100


def db(x):
    return 10 ** (x / 20.0)


def load(path, end):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
    n = int(end * SR)
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def place(x, at, n):
    """x starting at time `at` (may be negative) on a timeline of n samples."""
    out = np.zeros((n, 2))
    a = int(round(at * SR))
    s0, d0 = max(0, -a), max(0, a)
    k = min(len(x) - s0, n - d0)
    if k > 0:
        out[d0:d0 + k] = x[s0:s0 + k]
    return out


def curve(points, n, default=0.0):
    """Piecewise-linear automation from [(t, value), ...]."""
    if not points:
        return np.full(n, default)
    t = np.arange(n) / SR
    ts, vs = zip(*sorted(points))
    return np.interp(t, ts, vs)


def peq(x, f, gain_db, q=0.9, kind="peak"):
    """RBJ biquad: peaking or shelving EQ."""
    A = db(gain_db / 2)
    w = 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    c = np.cos(w)
    if kind == "peak":
        b = [1 + al * A, -2 * c, 1 - al * A]
        a = [1 + al / A, -2 * c, 1 - al / A]
    elif kind == "high":
        sa = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) + (A - 1) * c + sa), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sa)]
        a = [(A + 1) - (A - 1) * c + sa, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sa]
    else:  # low shelf
        sa = 2 * np.sqrt(A) * al
        b = [A * ((A + 1) - (A - 1) * c + sa), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sa)]
        a = [(A + 1) + (A - 1) * c + sa, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sa]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)


def filt(x, f, kind, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def envelope(x, ms):
    """RMS level (linear, mono) with a one-pole time constant of `ms`."""
    p = (x ** 2).mean(axis=1) if x.ndim == 2 else x ** 2
    k = 1 - np.exp(-1 / (SR * ms / 1000))
    return np.sqrt(np.maximum(lfilter([k], [1, k - 1], p), 0))


def smooth_gain(g, attack_ms, release_ms):
    """Gain curve (<= 1): falls within attack_ms (look-ahead, so peaks are caught), recovers over release_ms."""
    L = max(1, int(SR * attack_ms / 1000))
    g = uniform_filter1d(minimum_filter1d(g, 2 * L + 1), L)
    k = 1 - np.exp(-1 / (SR * release_ms / 1000))
    return np.minimum(g, lfilter([k], [1, k - 1], g - 1) + 1)


def compress(x, thr_db, ratio, attack_ms, release_ms, knee_db=6.0, detect=None):
    lvl = 20 * np.log10(envelope(x if detect is None else detect, 8) + 1e-9)
    over = lvl - thr_db
    gr = np.where(over <= -knee_db / 2, 0.0,
                  np.where(over >= knee_db / 2, over, (over + knee_db / 2) ** 2 / (2 * knee_db))) * (1 - 1 / ratio)
    return x * smooth_gain(db(-gr), attack_ms, release_ms)[:, None]


def reverb_ir(seconds=1.6, rt60=1.2, predelay=0.014, damp_hz=5500, seed=3):
    """A smooth stereo room tail: decorrelated decaying noise that darkens as it decays."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    decay = np.exp(-6.91 * t / rt60)[:, None]
    ir = rng.standard_normal((n, 2)) * decay
    dark = filt(ir, damp_hz, "low", 1)
    mixk = np.clip(t / rt60, 0, 1)[:, None]
    ir = ir * (1 - mixk) + dark * mixk
    ir[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))[:, None]
    ir = np.pad(ir, ((int(predelay * SR), 0), (0, 0)))
    return ir / np.sqrt((ir ** 2).sum(axis=0))


def reverb(x, wet, ir):
    if wet <= 0:
        return x
    y = np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in range(2)], axis=1)
    return x + filt(y, 180, "high") * wet


def tape_stop(x, a, length):
    """From sample a, slow the sound to a standstill over `length` s (pitch falling, like grabbing the tape)."""
    out = x.copy()
    out[a:] = 0
    k = int(length * SR)
    if length <= 0 or a >= len(x):
        return out
    u = np.arange(k) / k
    pos = np.clip(a + np.cumsum(1 - u), 0, len(x) - 1)
    for c in range(x.shape[1]):
        seg = np.interp(pos, np.arange(len(x)), x[:, c]) * (1 - u) ** 0.5
        out[a:a + k, c] = seg[:len(out) - a]
    return out


def lufs(x, path):
    sf.write(path, x.astype(np.float32), SR)
    o = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", o)[-1])


def limit(x, ceiling_db=-1.3):
    c = db(ceiling_db)
    peak = np.abs(x).max(axis=1)
    g = smooth_gain(np.minimum(1.0, c / np.maximum(peak, 1e-9)), 3.0, 120.0)
    return np.clip(x * g[:, None], -c, c)


def true_peak_db(x):
    return 20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-12)


def main():
    proj, sfx_path, out_path = sys.argv[1:4]
    music_path = sys.argv[4] if len(sys.argv) > 4 else "assets/music.m4a"
    spec = importlib.util.spec_from_file_location("mixplan", os.path.join(proj, "mix.py"))
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
    tim = json.load(open(os.path.join(proj, "timings.json")))
    end = tim["end"]
    n = int(end * SR)
    tmp = out_path + ".probe.wav"

    # ---- voice: clean, present, steady
    v = place(load(os.path.join(proj, "voiceover.mp3"), end + 1), tim["intro"], n)
    v = filt(v, 85, "high", 2)
    v = peq(v, 260, -2.0, 1.0)
    v = peq(v, 3300, 3.0, 0.8)
    v = peq(v, 9500, 2.5, 0.7, "high")
    v = compress(v, -24, 3.0, 4, 90)
    v = compress(v, -12, 8.0, 1, 40)              # catches the odd loud syllable
    v *= db(-18.0) / max(1e-9, np.sqrt(np.mean(v[np.abs(v).max(1) > 0.003] ** 2)))   # speech at about -18 dB RMS
    v = limit(v, -18.0 + getattr(P, "VOICE_CREST_DB", 9.0))    # tame its peaks so the hits can rise above it
    v *= db(getattr(P, "VOICE_DB", 0.0))

    # ---- music: on the timeline, automated, ducked
    song = load(music_path, 600)
    clips = getattr(P, "MUSIC_CLIPS", None)       # [(video_at, track_from, video_until or None, tape_stop_s), ...]
    if clips:
        m = np.zeros((n, 2))
        for at, frm, until, stop in clips:
            c = place(song[int(frm * SR):], at, n)
            if until is not None:
                c = tape_stop(c, int(until * SR), stop)
            m += c
    else:
        m = place(song, getattr(P, "MUSIC_AT", 0.0), n)
    muff = np.clip(curve(getattr(P, "MUSIC_MUFFLE", []), n), 0, 1)[:, None]
    m = m * (1 - muff) + filt(m, 380, "low", 2) * db(3.0) * muff
    mg = db(curve(getattr(P, "MUSIC_DB", []), n))
    hits = P.impacts(SR, end) if hasattr(P, "impacts") else np.zeros((n, 2))
    hits = np.pad(hits, ((0, max(0, n - len(hits))), (0, 0)))[:n]
    venv = envelope(v, 25)
    duck_v = np.clip((20 * np.log10(venv + 1e-9) + 40) / 14, 0, 1) * getattr(P, "DUCK_DB", 7.0)
    henv = envelope(hits, 15)
    duck_h = np.clip((20 * np.log10(henv + 1e-9) + 30) / 18, 0, 1) * getattr(P, "HIT_DUCK_MUSIC_DB", 4.0)
    duck = smooth_gain(db(-(duck_v + duck_h)), 30, 380)
    m = m * (mg * duck)[:, None] * db(getattr(P, "MUSIC_LEVEL_DB", -10.0))

    # ---- sound effects and hits, each with some room
    hd = smooth_gain(db(-np.clip((20 * np.log10(venv + 1e-9) + 40) / 14, 0, 1) * getattr(P, "HITS_DUCK_DB", 6.0)), 10, 250)
    hits = hits * hd[:, None]                      # booms make room for the words
    s = load(sfx_path, end) * db(getattr(P, "SFX_DB", 0.0))
    s = reverb(s, getattr(P, "SFX_REVERB", 0.25), reverb_ir(1.4, 1.0))
    hits = reverb(hits * db(getattr(P, "HITS_DB", 0.0)), getattr(P, "HITS_REVERB", 0.45), reverb_ir(2.6, 2.2, 0.02, 4000, 7))

    stems = os.environ.get("MIX_STEMS")            # debug: write the four buses before the master
    if stems:
        for name, x in (("voice", v), ("music", m), ("sfx", s), ("hits", hits)):
            sf.write(os.path.join(stems, name + ".wav"), x.astype(np.float32), SR, subtype="FLOAT")

    # ---- master
    mix = v + m + s + hits
    mix = filt(mix, 28, "high", 2)
    mix = compress(mix, -16, 1.8, 15, 220)
    for _ in range(6):                             # loudness then limiting, a few rounds to land on -14
        mix *= db(-14.0 - lufs(mix, tmp))
        mix = limit(mix, -1.3)
    tp = true_peak_db(mix)
    if tp > -1.0:
        mix *= db(-1.0 - tp)
    fo = getattr(P, "FADE_OUT", 0.0)
    if fo:
        k = int(fo * SR)
        mix[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    sf.write(out_path, mix.astype(np.float32), SR, subtype="FLOAT")
    print(f"mix: {lufs(mix, tmp):.1f} LUFS, true peak {true_peak_db(mix):.1f} dB")
    os.remove(tmp)


if __name__ == "__main__":
    main()
