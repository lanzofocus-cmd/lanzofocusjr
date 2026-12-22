#!/usr/bin/env python3
"""The user's trending sound, offset so its beat drop (11.54 s into the file) lands exactly on the start of the story.
Same arguments as tools_track.py: _ timings.json drop_time_s out.wav beats.json
beats.json holds only the drop, so render.py cuts and flashes on it without pulsing elsewhere."""
import json, subprocess, sys

SONG, SONG_DROP = "assets/music_viral.m4a", 11.54
_, timings, K, out, beats_out = sys.argv[1:6]
K = float(K)
end = json.load(open(timings))["end"]
off = SONG_DROP - K
af = f"atrim=start={off:.3f},asetpts=PTS-STARTPTS" if off >= 0 else f"adelay={int(-off * 1000)}|{int(-off * 1000)}"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", SONG, "-af", af + f",apad,atrim=0:{end + 1:.2f}", "-ar", "44100", "-ac", "2", out], check=True)
# make the drop hit: a rising sweep into it, a split second of near silence, then a sub boom + crash and a louder song
import numpy as np, soundfile as sf
x, sr = sf.read(out, dtype="float32")
rng = np.random.default_rng(4)
k, gap, rise = int(K * sr), int(.22 * sr), int(2.0 * sr)
t = np.arange(rise) / sr
u = t / t[-1]
nz = np.diff(rng.standard_normal(rise), prepend=0)
sweep = np.sin(2 * np.pi * np.cumsum(180 + 1500 * u ** 2.5) / sr)
riser = (nz * .09 + sweep * .055) * u ** 2.2
x[k - gap - rise:k - gap] += riser[:, None].astype(np.float32)
fade = int(.03 * sr)
env = np.ones(len(x), np.float32)
env[k - gap - fade:k - gap] = np.linspace(1, .04, fade)
env[k - gap:k] = .04
tail = np.arange(len(x) - k) / sr
env[k:] = 1.35 + .65 * np.exp(-tail / 1.2)
x *= env[:, None]
bt = np.arange(int(1.6 * sr)) / sr
boom = np.sin(2 * np.pi * np.cumsum(42 + 75 * np.exp(-bt * 9)) / sr) * np.exp(-bt * 2.6) * .8
crash = np.diff(rng.standard_normal(len(bt)), prepend=0) * np.exp(-bt * 4.5) * .12
x[k:k + len(bt)] += (boom + crash)[:len(x) - k, None].astype(np.float32)
sf.write(out, np.tanh(x * 1.1) / 1.1, sr)
json.dump({"beats": [round(K, 3)], "drop": round(K, 3), "period": 1.0, "open_flash": False, "punch": True}, open(beats_out, "w"))
print(f"viral track: song starts at {off:.2f}s, drop at {K:.2f}s")
