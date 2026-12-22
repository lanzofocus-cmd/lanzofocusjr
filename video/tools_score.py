#!/usr/bin/env python3
"""Original synthesized score for a bounce-back story: tension under the opening stunt, then a warm, rising
C-G-Am-F theme from the lesson on. Same arguments as tools_track.py: _ timings.json drop_s out.wav beats.json"""
import json, sys
import numpy as np, soundfile as sf

SR = 44100
_, timings, K, out, beats_out = sys.argv[1:6]
tim = json.load(open(timings)); end = tim["end"]; seg = tim["segments"]
K = float(K) if float(K) > 0 else seg[1][0]
BPM = 99.0; P = 60.0 / BPM
buf = np.zeros(int((end + 2) * SR), np.float32)
rng = np.random.default_rng(11)
hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)


def add(sig, at, g):
    i = int(at * SR)
    if 0 <= i < len(buf):
        sig = sig[:len(buf) - i]; buf[i:i + len(sig)] += sig * g


def tt(d): return np.arange(int(d * SR)) / SR


def pad(m, d):
    t = tt(d); e = np.minimum(t / .5, 1) * np.minimum((d - t) / .6, 1)
    return (sum(np.sin(2 * np.pi * hz(m) * x * t) * a for x, a in ((1, 1), (1.004, .7), (2, .18), (3, .06))) * e).astype(np.float32)


def piano(m, d=1.4):
    t = tt(d)
    return (sum(np.sin(2 * np.pi * hz(m) * k * t) * np.exp(-t * (2.6 + k)) / k ** 1.6 for k in (1, 2, 3, 4)) * np.minimum(t / .006, 1)).astype(np.float32)


def kick():
    t = tt(.4)
    return (np.sin(2 * np.pi * (48 + 40 * np.exp(-t * 30)) * t) * np.exp(-t * 9)).astype(np.float32)


def tick(d=.05):
    t = tt(d)
    return (np.diff(rng.standard_normal(len(t)), prepend=0) * np.exp(-t * 90)).astype(np.float32)


# 1) tension (0 .. K): low A drone, heartbeat bass, clock ticks that double after the question, riser into the lesson
add(pad(33, K), 0, .16); add(pad(45, K), 0, .07); add(pad(52, K), 0, .04)
t = 0.0; n = 0
while t < K - .3:
    add(piano(45 if n % 4 < 3 else 44, .6), t, .16 if t > 4 else .09)
    add(tick(), t, .05); add(tick(), t + P / 2, .03 if t > K * .4 else 0)
    t += P; n += 1
# a quiet Am F C G under the story so it is never only a drone
t = seg[1][0]; i = 0
while t < K - .6:
    for j, m in enumerate([[57, 60, 64], [53, 57, 60], [55, 60, 64], [55, 59, 62]][i % 4]):
        add(pad(m, min(4 * P, K - t) + .3), t, .04)
        add(piano(m + 12), t + j * P, .09)
    add(kick(), t, .14); add(kick(), t + 2 * P, .1)
    t += 4 * P; i += 1
r = tt(1.8); add((np.diff(rng.standard_normal(len(r)), prepend=0) * (r / 1.8) ** 2.5).astype(np.float32), K - 1.8, .09)
add(pad(69, 1.8) * np.linspace(0, 1, len(tt(1.8))) ** 2, K - 1.8, .06)

# 2) the lesson (K .. end): C G Am F, one chord per bar, arpeggios; drums join halfway; last chord resolves to C
CH = [(48, [60, 64, 67, 72]), (43, [59, 62, 67, 71]), (45, [60, 64, 69, 72]), (41, [60, 65, 69, 72])]
lift = seg[-4][0] if len(seg) > 6 else K + (end - K) / 2
last = seg[-1][0]
bar = 4 * P; t = K; i = 0
while t < last - .2:
    root, notes = CH[i % 4]; d = min(bar, last - t)
    add(pad(root, d + .3), t, .12); [add(pad(m, d + .3), t, .03) for m in notes[:3]]
    for j in range(8):
        tj = t + j * P / 2
        if tj >= last: break
        add(piano(notes[[0, 1, 2, 3, 2, 1, 2, 3][j]]), tj, .13 if tj < lift else .15)
        if tj >= lift:
            add(tick(), tj, .035)
            if j % 2 == 0: add(kick(), tj, .2 if j % 4 == 0 else .12)
    if t >= lift: add(piano(notes[3] + 12, 2.0), t, .07)
    t += bar; i += 1
for m in (36, 48, 60, 64, 67, 72): add(pad(m, end - last + 1.0), last, .05)
for j, m in enumerate((60, 64, 67, 72, 76)): add(piano(m, 3.0), last + j * .12, .14)

buf = buf[:int((end + 1) * SR)]
buf *= .1 / max(1e-6, float(np.sqrt(np.mean(buf ** 2)))) * 1.3
buf = np.tanh(buf * 1.2) / 1.2
sf.write(out, np.stack([buf, buf], 1), SR)
beats = [K - k * P for k in range(1, int(K / P) + 1)] + [K + k * P for k in range(int((end - K) / P) + 1)]
json.dump({"beats": sorted(round(float(b), 3) for b in beats if 0 <= b < end), "drop": K, "period": P}, open(beats_out, "w"))
print(out)
