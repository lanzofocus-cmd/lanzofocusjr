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
    # kicks: locked to a beat grid. Fine low-band onsets (5.8 ms hop) -> tempo + phase -> grid beats
    # snapped to the real hit within +-45 ms; only beats with a real hit become kicks.
    raw = bassn
    hop, W = 256, 1024
    lo_y = y[2048:2048 + int(dur * SR)]
    nf = max(1, (len(lo_y) - W) // hop)
    fq = np.fft.rfftfreq(W, 1 / SR); lm = (fq >= 30) & (fq < 160)
    hw = np.hanning(W)
    le = np.array([np.abs(np.fft.rfft(lo_y[i * hop:i * hop + W] * hw))[lm].sum() for i in range(nf)])
    le = np.log1p(le / (le.max() + 1e-9) * 1000)
    on = np.maximum(0, np.diff(le, prepend=le[0]))
    fr = SR / hop
    oc = on - on.mean()
    ac = np.correlate(oc, oc, 'full')[len(oc) - 1:]
    lags = np.arange(int(fr * 60 / 190), int(fr * 60 / 55))
    wgt = np.exp(-0.5 * (np.log2((60 * fr / lags) / 120) / 0.9) ** 2)
    L0 = lags[np.argmax(ac[lags] * wgt)]
    if 1 <= L0 < len(ac) - 1:
        a_, b_, c_ = ac[L0 - 1], ac[L0], ac[L0 + 1]; den = a_ - 2 * b_ + c_
        P = L0 + (0.5 * (a_ - c_) / den if den != 0 else 0)
    else:
        P = float(L0)
    if cfg.get('bpm'): P = fr * 60 / float(cfg['bpm'])
    sm = np.convolve(on, np.ones(3), 'same')
    best = max(range(int(P)), key=lambda ph: sm[np.arange(ph, len(sm), P).astype(int)].sum())
    beats = []; x = float(best); tol = int(0.045 * fr)
    while x < len(on):
        i = int(round(x)); lo_, hi_ = max(0, i - tol), min(len(on), i + tol + 1)
        j = lo_ + int(np.argmax(on[lo_:hi_])) if hi_ > lo_ else i
        strong = on[j] > np.percentile(on, 90) * 0.5
        t_beat = j if strong else i
        beats.append((t_beat / fr + W / 2 / SR, on[j]))
        x = (0.7 * t_beat + 0.3 * x) + P if strong else x + P
    ref = np.percentile([v for _, v in beats], 75) if beats else 1
    beat_times = [bt for bt, _ in beats]
    kick_ev = [(bt, min(1.0, v / (ref + 1e-9))) for bt, v in beats if v > ref * 0.45]
    kicks = [int(round(bt * fps)) for bt, _ in kick_ev]
    bpm = 60 * fr / P
    kick = np.zeros(n)
    for (bt, v) in kick_ev:
        k = int(round(bt * fps))
        if k >= n: continue
        t = np.arange(n - k)
        kick[k:] = np.maximum(kick[k:], np.exp(-t / (fps * 0.14)) * min(1, max(raw[min(k + 1, n - 1)], v) * 1.2))
    bass_s = smooth_ar(bassn, fps, 0.02, 0.16)
    slow = np.convolve(en, np.ones(fps) / fps, mode='same')
    slow = (slow - slow.min()) / (slow.max() - slow.min() + 1e-9)
    if cfg.get('drop') is not None:
        drop = float(cfg['drop'])
    else:
        k = 2 * fps
        score = [slow[f:f + k].mean() - slow[max(0, f - k):f].mean() if f > k else -1 for f in range(n - k)]
        drop = int(np.argmax(score)) / fps
        if kick_ev:
            near = [bt for bt, v in kick_ev if abs(bt - drop) < 0.6]
            if near: drop = min(near, key=lambda bt: abs(bt - drop))
    out = dict(fps=fps, frames=n, drop=round(drop, 3), kicks=[round(bt, 3) for bt, _ in kick_ev], beats=[round(b, 3) for b in beat_times], bpm=round(bpm, 2),
               bands=np.round(bands, 3).tolist(), bass=np.round(bass_s, 3).tolist(),
               mid=np.round(smooth_ar(midn, fps, .03, .2), 3).tolist(), high=np.round(smooth_ar(highn, fps, .02, .12), 3).tolist(),
               energy=np.round(smooth_ar(en, fps, .03, .25), 3).tolist(), slow=np.round(slow, 3).tolist(),
               kick=np.round(kick, 3).tolist())
    json.dump(out, open(os.path.join(proj, 'analysis.json'), 'w'), separators=(',', ':'))
    print(f'{n} frames @ {fps} fps, drop at {drop:.2f}s, {len(kicks)} kicks, {bpm:.1f} BPM')
    for s in range(0, n, fps):
        print(f'{s / fps:5.1f}s slow={slow[s]:.2f} bass={bass_s[s:s + fps].mean():.2f} kicks={sum(1 for k in kicks if s <= k < s + fps)}')


if __name__ == '__main__':
    main(sys.argv[1])
