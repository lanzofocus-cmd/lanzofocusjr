#!/usr/bin/env python3
"""Turn phrase-timed lyrics ("[s.ss] words..." per line, times from a fading reference) into word-pinned lyrics.

Usage: python3 tools_autopin.py proj   (rewrites LYRICS in proj/edit.py in place; keeps a backup edit.py.bak)
Each line is transcribed by Whisper (tts/whisper small.en) in a window from 0.7 s before its start to the next line,
prompted with the line's own words; matched words get Whisper's start time, the rest are interpolated.
"""
import difflib, os, re, shutil, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))
proj = sys.argv[1].rstrip("/")
path = os.path.join(proj, "edit.py")
src = open(path).read()
ns = {}
exec(src.split("LYRICS")[0], ns)
SR = 16000
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(proj, ns["SONG"]), "-ac", "1", "-ar",
                                  str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
body = src.split("'''")[1]
rows = [re.match(r"\[([\d.]+)\]\s*(.*)", l.strip()) for l in body.strip().splitlines() if l.strip()]
rows = [(float(m.group(1)), m.group(2)) for m in rows]
m = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=os.path.join(HERE, "tts", "whisper"))
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
out = []
for i, (t, text) in enumerate(rows):
    words = text.split()
    a = max(0.0, t - 0.7)
    b = rows[i + 1][0] - 0.05 if i + 1 < len(rows) else t + 4.0
    seg, _ = m.transcribe(y[int(a * SR):int(b * SR)], word_timestamps=True, initial_prompt=text.lower(), beam_size=5,
                          condition_on_previous_text=False, vad_filter=False, temperature=0)
    ww = [(w.word.strip(), a + w.start) for s in seg for w in s.words]
    sm = difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(w) for w, _ in ww], autojunk=False)
    tt = [None] * len(words)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ts = ww[blk.b + k][1]
            if ts > a + 0.05:
                tt[blk.a + k] = ts
    # interpolate the rest; first word defaults to just before the reference's phrase start
    if tt[0] is None:
        nxt = next((x for x in tt if x is not None), None)
        tt[0] = max(0.02, min(t - 0.15, nxt - 0.25) if nxt else t - 0.15)
    for k in range(1, len(tt)):
        if tt[k] is None:
            j = next((j for j in range(k + 1, len(tt)) if tt[j] is not None), None)
            tt[k] = tt[k - 1] + (min(0.3, (tt[j] - tt[k - 1]) / (j - k + 1)) if j else 0.3)
        tt[k] = max(tt[k], tt[k - 1] + 0.08)
    matched = sum(1 for blk in sm.get_matching_blocks() for _ in range(blk.size))
    print(f"{t:6.2f} {matched}/{len(words)} matched: " + " ".join(f"{w}@{x:.2f}" for w, x in zip(words, tt)))
    out.append(" ".join(f"{{{x:.2f}}}{w}" for w, x in zip(words, tt)))
shutil.copy(path, path + ".bak")
open(path, "w").write(src.replace(body, "\n" + "\n".join(out) + "\n"))
