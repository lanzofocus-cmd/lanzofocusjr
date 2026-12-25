#!/usr/bin/env python3
"""Voices, mouth movement, word times and soundtrack for a low-poly story.
Usage: python3 lowpoly/voice.py projects/<name>   (reads story.json, writes audio.wav + data.json)
Needs the Kokoro files listed in tts/speak.py. The music is an original soft pad, made here."""
import json, os, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); TTS = os.path.join(os.path.dirname(HERE), "tts")
sys.path.insert(0, TTS)
import perform
from kokoro_onnx import Kokoro

proj = sys.argv[1]; story = json.load(open(os.path.join(proj, "story.json")))
SR, FPS, END = 24000, 30, story["end"]
N = int(END * SR); voice = np.zeros(N); k = Kokoro(f"{TTS}/kokoro-v1.0.onnx", f"{TTS}/voices-v1.0.bin")
out, t = [], 0.0
for ln in story["lines"]:
    t = ln.get("at", t + ln.get("gap", 0.4)); start = t; words = []
    name, speed = story["voices"][ln["who"]]
    for text, pause in ln["phrases"]:
        s, _ = k.create(text, voice=perform.get_voice(k, name), speed=speed, lang="en-us")
        s = perform._trim(s, SR); s = s / np.abs(s).max() * 0.75; i = int(t * SR)
        assert i + len(s) <= N, "voice is longer than 'end'"
        voice[i:i + len(s)] += s; dur = len(s) / SR
        ws = text.split(); w = np.array([len(x.strip(".,?!")) + 1.5 for x in ws]); st = np.concatenate([[0], np.cumsum(w / w.sum())])
        words += [[x, round(t + dur * st[n], 3)] for n, x in enumerate(ws)]
        t += dur + pause
    t -= ln["phrases"][-1][1]
    out.append({"who": ln["who"], "start": round(start, 3), "end": round(t, 3), "words": words})
F = int(round(END * FPS)); hop = SR // FPS
env = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) for i in range(F)])
env = np.clip(env / (np.percentile(env[env > .01], 90)), 0, 1) ** .8
json.dump({"end": END, "place": story["place"], "lines": out, "mouth": [round(float(x), 3) for x in env]}, open(os.path.join(proj, "data.json"), "w"))

# soundtrack: soft pad, evening breeze, a small warm bell when the hand lands
T = np.arange(N) / SR; hz = lambda m: 440 * 2 ** ((m - 69) / 12); rng = np.random.default_rng(4); L = np.zeros(N); R = np.zeros(N)
chords = [(0, [45, 57, 60, 64]), (3.4, [41, 57, 60, 65]), (6.8, [48, 55, 64, 67, 72])]
for n, (a, notes) in enumerate(chords):
    b = chords[n + 1][0] if n + 1 < len(chords) else END + 1
    e = np.clip((T - a + .6) / 1.2, 0, 1) * np.clip((b + .8 - T) / 1.4, 0, 1)
    for j, m in enumerate(notes):
        for det, bus in ((.998, L), (1.002, R)):
            bus += e * .05 * (np.sin(2 * np.pi * hz(m) * det * T) + .25 * np.sin(4 * np.pi * hz(m) * det * T + j))
wind = np.convolve(rng.normal(size=N), np.ones(60) / 60, "same") * (.6 + .4 * np.sin(T * .9)); L += wind * .05; R += np.roll(wind, 900) * .05
bell_at = out[-1]["end"] + story.get("touch", 1.55)
for m, d in ((72, 0), (76, .12), (79, .24)):
    q = np.clip(T - bell_at - d, 0, None); b = np.sin(2 * np.pi * hz(m) * q) * np.exp(-q * 2.2) * np.clip(q / .01, 0, 1) * .10; L += b; R += b * .8
talk = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same"); duck = 1 - .45 * np.clip(talk / .06, 0, 1)
fade = np.clip(T / .4, 0, 1) * np.clip((END - T) / 1.0, 0, 1)
mix = np.stack([voice + L * duck * fade, voice + R * duck * fade], 1); mix *= .89 / np.abs(mix).max()
sf.write(os.path.join(proj, "audio.wav"), mix, SR)
for l in out: print(l["who"], l["start"], l["end"])
