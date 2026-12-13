#!/usr/bin/env python3
"""Audio analysis for the music visualizer template.

Usage: python3 analyze.py projects/<name>
Reads projects/<name>/config.json, decodes the song segment and writes
projects/<name>/analysis.json with per-frame data the renderer consumes:

  bands[f][64]  smoothed log-frequency spectrum, 0..1 (attack fast, release ~180 ms)
  bass, mid, high, energy  0..1 envelopes per frame
  slow          slow energy envelope (≈1 s) for breakdown / drop structure
  kick          decaying impulse on each detected kick, 0..1
  drop          drop time in seconds (from config or detected)
"""
import json, subprocess, sys, os
import numpy as np

SR = 44100
NB = 64


def load(path, start, dur):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(dur), '-i', path,
                          '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def smooth_ar(x, fps, attack, release):
    a = 1 - np.exp(-1 / (fps * attack)); r = 1 - np.exp(-1 / (fps * release))
    y = np.zeros_like(x); s = x[0]
    for i in range(len(x)):
        k = np.where(x[i] > s, a, r)
        s = s + (x[i] - s) * k
        y[i] = s
    return y


def norm(x, lo=30, hi=99.3):
    a, b = np.percentile(x, lo, axis=0), np.percentile(x, hi, axis=0)
    return np.clip((x - a) / (b - a + 1e-9), 0, 1)


def main(proj):
    cfg = json.load(open(os.path.join(proj, 'config.json')))
    fps = cfg.get('fps', 60)
    dur = cfg['duration']
    song = os.path.join(proj, cfg['music']) if not os.path.isabs(cfg['music']) else cfg['music']
    y = load(song, cfg.get('musicStart', 0), dur)
    n = int(round(dur * fps))
    y = np.pad(y, (2048, 2048 + n * SR // fps))
    N = 4096
    win = np.hanning(N)
    freqs = np.fft.rfftfreq(N, 1 / SR)
    edges = np.geomspace(30, 14000, NB + 1)
    idx = [np.where((freqs >= edges[i]) & (freqs < edges[i + 1]))[0] for i in range(NB)]
    idx = [i if len(i) else np.array([np.argmin(np.abs(freqs - edges[b]))]) for b, i in enumerate(idx)]
    spec = np.zeros((n, NB)); bass = np.zeros(n); mid = np.zeros(n); high = np.zeros(n); rms = np.zeros(n)
    bmask = (freqs >= 25) & (freqs < 140); mmask = (freqs >= 300) & (freqs < 2500); hmask = freqs >= 5000
    for f in range(n):
        c = 2048 + int(f * SR / fps)
        seg = y[c - N // 2:c + N // 2]
        sp = np.abs(np.fft.rfft(seg * win))
        spec[f] = [sp[i].max() for i in idx]
        bass[f] = sp[bmask].sum(); mid[f] = sp[mmask].sum(); high[f] = sp[hmask].sum()
        rms[f] = np.sqrt((seg[N // 2 - 600:N // 2 + 600] ** 2).mean())
    db = 20 * np.log10(spec + 1e-6)
    bands = norm(db, 6, 99.5) ** 1.7
    bands = smooth_ar(bands, fps, 0.025, 0.18)
    tobin = lambda x: norm(20 * np.log10(x + 1e-6)[:, None], 4, 99.5)[:, 0]
    bassn = tobin(bass) ** 1.4; midn = tobin(mid); highn = tobin(high); en = tobin(rms)
    # kicks: positive bass flux peaks
    raw = bassn
    flux = np.maximum(0, np.diff(raw, prepend=raw[0]))
    kick = np.zeros(n); last = -1e9; kicks = []
    w = int(fps * 1.0)
    for f in range(2, n - 1):
        lo, hi = max(0, f - w), min(n, f + w)
        thr = flux[lo:hi].mean() + 1.6 * flux[lo:hi].std()
        if flux[f] > thr and flux[f] >= flux[f - 1] and flux[f] >= flux[f + 1] and raw[f] > 0.35 and f - last > fps * 0.22:
            kicks.append(f); last = f
    for k in kicks:
        t = np.arange(n - k)
        kick[k:] = np.maximum(kick[k:], np.exp(-t / (fps * 0.14)) * min(1, raw[k] * 1.2))
    bass_s = smooth_ar(bassn, fps, 0.02, 0.16)
    slow = np.convolve(en, np.ones(fps) / fps, mode='same')
    slow = (slow - slow.min()) / (slow.max() - slow.min() + 1e-9)
    if cfg.get('drop') is not None:
        drop = float(cfg['drop'])
    else:
        k = 2 * fps
        score = [slow[f:f + k].mean() - slow[max(0, f - k):f].mean() if f > k else -1 for f in range(n - k)]
        drop = int(np.argmax(score)) / fps
    out = dict(fps=fps, frames=n, drop=round(drop, 3), kicks=[round(k / fps, 3) for k in kicks],
               bands=np.round(bands, 3).tolist(), bass=np.round(bass_s, 3).tolist(),
               mid=np.round(smooth_ar(midn, fps, .03, .2), 3).tolist(), high=np.round(smooth_ar(highn, fps, .02, .12), 3).tolist(),
               energy=np.round(smooth_ar(en, fps, .03, .25), 3).tolist(), slow=np.round(slow, 3).tolist(),
               kick=np.round(kick, 3).tolist())
    json.dump(out, open(os.path.join(proj, 'analysis.json'), 'w'), separators=(',', ':'))
    print(f'{n} frames @ {fps} fps, drop at {drop:.2f}s, {len(kicks)} kicks')
    for s in range(0, n, fps):
        print(f'{s / fps:5.1f}s slow={slow[s]:.2f} bass={bass_s[s:s + fps].mean():.2f} kicks={sum(1 for k in kicks if s <= k < s + fps)}')


if __name__ == '__main__':
    main(sys.argv[1])
