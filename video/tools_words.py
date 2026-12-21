#!/usr/bin/env python3
"""Word-level timings for single-word captions: python3 tools_words.py projects/<name>

Runs faster-whisper (pip install faster-whisper; the small.en model downloads on first use) with word timestamps on
<project>/voiceover.mp3 and writes <project>/words.json: [[word, start, end, line_index], ...] on the video timeline.
The words are the SCRIPT's words (LINES / SPOKEN in scenes.py), not whisper's spelling: when whisper hears the same
number of words in a line, its times are used one to one; otherwise the line's words are spread over whisper's span
for that line by character length.
"""
import importlib.util, json, os, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

proj = sys.argv[1]
spec = importlib.util.spec_from_file_location("scenes", os.path.join(proj, "scenes.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
lines = getattr(mod, "SPOKEN", mod.LINES)
tim = json.load(open(os.path.join(proj, "timings.json")))
intro, segs = tim["intro"], tim["segments"]

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(proj, "voiceover.mp3"), "-f", "s16le", "-ac", "1",
                      "-ar", "16000", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
model = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"), device="cpu", compute_type="int8")
heard = []
for s in model.transcribe(audio, beam_size=5, word_timestamps=True)[0]:
    heard += [(w.start + intro, w.end + intro) for w in s.words]

out = []
for i, (line, (a, b)) in enumerate(zip(lines, segs)):
    words = line.replace("**", "").split()
    if not words:
        continue
    mine = [h for h in heard if a - 0.15 <= (h[0] + h[1]) / 2 <= b + 0.15]
    if len(mine) == len(words):
        times = [(max(a, s), min(b, e)) for s, e in mine]
    else:
        s0, s1 = (mine[0][0], mine[-1][1]) if mine else (a, b)
        s0, s1 = max(a, s0), min(b, s1)
        w = np.array([len(x) + 2 for x in words], float)
        edges = s0 + (s1 - s0) * np.concatenate([[0], np.cumsum(w) / w.sum()])
        times = list(zip(edges[:-1], edges[1:]))
    out += [[wd, round(float(s), 3), round(float(e), 3), i] for wd, (s, e) in zip(words, times)]
json.dump(out, open(os.path.join(proj, "words.json"), "w"))
print(f"{len(out)} words -> {proj}/words.json")
