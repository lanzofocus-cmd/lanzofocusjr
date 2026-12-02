#!/usr/bin/env python3
"""Check a song edit's word timing against Whisper, one lyric line at a time.

Usage (after `DRY=1 python3 songedit.py proj`): python3 tools_whispercheck.py proj
For each LYRICS line: Whisper (tts/whisper small.en) transcribes a window around it, prompted with that line's words,
on the full mix; words are matched in order and the difference ours - whisper is printed (+ = our text is late).
Whisper is only trusted where its words match the lyric; lines where it mishears are marked '?'.
"""
import difflib, json, os, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

HERE = os.path.dirname(os.path.abspath(__file__))
proj = sys.argv[1].rstrip("/")
src = open(os.path.join(proj, "edit.py")).read()
ns = {}
exec(src.split("LYRICS")[0], ns)
clip0 = ns["CLIP"][0]
pre = (ns["PREROLL"][1] - ns["PREROLL"][0]) if "PREROLL" in ns else 0.0
SR = 16000
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(proj, ns["SONG"]), "-ac", "1", "-ar",
                                  str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
cards = json.load(open(os.path.join(proj, "cards.json")))["cards"]
shown = [(w, t - pre + clip0) for c in sorted(cards, key=lambda c: c[3]) if c[0] in "pxb" for w, t in zip(c[1], c[2])]
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("*", ""))
lines = [l for l in src.split("'''")[1].strip().splitlines() if l.strip() and l.strip() != "~" and not l.strip().startswith("[") or re.sub(r"^\[[^\]]*\]\s*", "", l.strip()) not in ("", "~")]
m = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=os.path.join(HERE, "tts", "whisper"))
k = 0
allres = []
for line in lines:
    words = [w for w in re.sub(r"\{=?[\d.]+\}|\[[^\]]*\]", "", line).replace("/", " ").replace("!", " ").split() if w != "~"]
    if not words:
        continue
    ours = shown[k:k + len(words)]
    k += len(words)
    a, b = max(0.0, ours[0][1] - 1.0), ours[-1][1] + 1.0
    prompt = " ".join(w.replace("*", "").lower() for w in words)
    seg, _ = m.transcribe(y[int(a * SR):int(b * SR)], word_timestamps=True, initial_prompt=prompt, beam_size=5,
                          condition_on_previous_text=False, vad_filter=False, temperature=0)
    ww = [(w.word.strip(), a + w.start) for s in seg for w in s.words]
    sm = difflib.SequenceMatcher(None, [norm(w) for w, _ in ours], [norm(w) for w, _ in ww], autojunk=False)
    match = {}
    for blk in sm.get_matching_blocks():
        for i in range(blk.size):
            match[blk.a + i] = ww[blk.b + i][1]
    out = []
    for i, (w, t) in enumerate(ours):
        if i in match and match[i] > a + 0.05:   # whisper's first word often sticks to the window start
            d = t - match[i]
            allres.append(d)
            out.append(f"{w}{d:+.2f}")
        else:
            out.append(f"{w}?")
    print(f"{ours[0][1]:6.2f}  " + "  ".join(out))
r = np.array(allres)
print(f"matched {len(r)} words: median {np.median(r):+.3f}s, late >0.15 s: {(r > 0.15).sum()}, early <-0.15 s: {(r < -0.15).sum()}")
