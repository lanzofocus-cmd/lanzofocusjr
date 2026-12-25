#!/usr/bin/env python3
"""Build a per-video music track that is cut to the song's beat grid.

Usage: python3 tools_track.py <song name> <timings.json> <drop_time_s|-1> <out.wav> <beats.json>

Layout on the video timeline:
  0 .. K-B      the song's strongest section, starting on its drop (the hook lands on the drop)
  K-B .. K      the song's own build-up (or, for songs without one, a one-beat dropout)
  K ..          the drop again, exactly on the key line of the voiceover (K = drop_time)
Every join is on a beat, so the loop never drifts off the grid. beats.json lists every beat time
on the video timeline plus the drop time, for beat-synced cuts and visual pulses in render.py.
"""
import json, subprocess, sys, tempfile, os
import numpy as np
import soundfile as sf

SONGS = {
    # src, drop (s), beats per minute, loop length in beats, build-up length in beats (0 = dropout)
    "twofaced": dict(src="assets/music_twofaced.m4a", drop=27.67, bpm=73.7, loop_beats=38, build_beats=6),
    "vyzee": dict(src="assets/music.m4a", drop=4.41, bpm=102.6, loop_beats=94, build_beats=0),
}
SR = 44100

name, timings, K, out, beats_out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5]
S = SONGS[name]
end = json.load(open(timings))["end"]
P = 60.0 / S["bpm"]
with tempfile.TemporaryDirectory() as tmp:
    wav = os.path.join(tmp, "s.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", S["src"], "-ar", str(SR), "-ac", "2", wav], check=True)
    song, _ = sf.read(wav, dtype="float32")


def at(t):
    return int(round(t * SR))


D = S["drop"]
loop = song[at(D):at(D + S["loop_beats"] * P)]
gain = 0.1 / max(1e-6, float(np.sqrt(np.mean(loop ** 2))))  # same loudness for every song
song = song * gain
loop = loop * gain


def strong(n):
    """n samples of the strong section, looping on the beat with tiny crossfades."""
    xf = at(0.06)
    outa = np.zeros((0, 2), np.float32)
    while len(outa) < n:
        piece = loop.copy()
        if len(outa):
            ramp = np.linspace(0, 1, xf)[:, None]
            outa[-xf:] = outa[-xf:] * (1 - ramp) + piece[:xf] * ramp
            piece = piece[xf:]
        outa = np.concatenate([outa, piece])
    return outa[:n]


total = at(end + 1)
beats = []
if K <= 0 or K > end - 2:  # no drop line: strong section from frame 0
    track = strong(total)
    beats = list(np.arange(0, end, P))
    K = -1
elif name == "twofaced":  # play the real song from its own timeline so its drop lands on K
    start = max(0.0, D - K)
    track = song[at(start):]
    pre = max(0.0, K - D)
    if pre:  # the drop comes later than in the song: open on the strong section, then fall into the quiet intro
        head = strong(at(pre)); fo = min(at(0.35), len(head)); head[-fo:] *= np.linspace(1, 0, fo)[:, None]
        track = np.concatenate([head, track])
    track[:at(0.05)] *= np.linspace(0, 1, at(0.05))[:, None]
    if len(track) < total:  # song ended: keep the strong section going
        xf = at(0.06); more = strong(total - len(track) + xf)
        r = np.linspace(0, 1, xf)[:, None]; more[:xf] = track[-xf:] * (1 - r) + more[:xf] * r
        track = np.concatenate([track[:-xf], more])
    beats = list(np.arange(K % P, end, P))
    # make the drop hit: louder after K, a riser into it and a sub boom on it
    n = len(track); kk = at(K); rng = np.random.default_rng(3)
    tt = np.arange(n - kk) / SR
    track[kk:] *= (1.7 + 1.7 * np.exp(-tt / 1.6))[:, None].astype(np.float32)
    rl = at(1.6); nz = rng.standard_normal(rl).astype(np.float32); nz = np.diff(nz, prepend=0)  # bright noise
    track[kk - rl:kk] += (nz * (np.linspace(0, 1, rl) ** 2.2) * 0.07)[:, None]
    bt = np.arange(at(1.4)) / SR
    boom = (np.sin(2 * np.pi * (60 - 22 * bt) * bt) * np.exp(-bt * 3.2) * 0.75).astype(np.float32)
    track[kk:kk + len(boom)] += boom[:, None]
    track = np.tanh(track * 1.3) / 1.3
else:
    B = S["build_beats"] * P
    a_len = max(0.0, K - (B if B else P) + 0.2)  # +0.2 s overlap for the crossfade into the build
    track = strong(at(a_len))
    beats += list(np.arange(0, a_len, P))
    if B:
        build = song[at(D - B):at(D)]
        beats += list(K - B + np.arange(0, S["build_beats"]) * P)
    else:  # dropout: one beat of the song fading to silence
        build = song[at(D):at(D + P)] * np.linspace(1, 0, at(P))[:, None] ** 3
    xf = at(0.2)
    if len(track) > xf and len(build) > xf:
        r = np.linspace(0, 1, xf)[:, None]
        track[-xf:] = track[-xf:] * (1 - r) + build[:xf] * r
        build = build[xf:]
    track = np.concatenate([track, build])
    track = track[:at(K)] if len(track) > at(K) else np.concatenate([track, np.zeros((at(K) - len(track), 2), np.float32)])
    track = np.concatenate([track, strong(total - len(track))])
    beats += list(np.arange(K, end, P))
if len(sys.argv) > 6 and sys.argv[6]:  # silence window "a,b": music fades out, a soft heartbeat plays
    a, b = (float(v) for v in sys.argv[6].split(","))
    env = np.ones(len(track), np.float32)
    ia, ib, rr = at(a), at(b), at(0.25)
    env[ia:ib] = 0
    env[max(0, ia - rr):ia] = np.linspace(1, 0, min(rr, ia))
    env[ib:ib + rr] = np.linspace(0, 1, len(env[ib:ib + rr]))
    track = track * env[:, None]
    beat = 0.85
    tt = np.arange(at(0.35)) / SR
    thump = (np.sin(2 * np.pi * 52 * tt) * np.exp(-tt * 14)).astype(np.float32) * 0.1
    k = a + 0.3
    while k < b - 0.3:
        for off, g in ((0, 1.0), (0.22, 0.6)):  # lub-dub
            i0 = at(k + off)
            seg = track[i0:i0 + len(thump)]
            seg += (thump[:len(seg)] * g)[:, None]
        k += beat
    beats = [x for x in beats if not (a <= x < b)]
sf.write(out, np.clip(track[:total], -0.98, 0.98), SR)
json.dump({"beats": [round(float(b), 3) for b in sorted(beats) if b < end], "drop": K, "period": P}, open(beats_out, "w"))
print(out)
