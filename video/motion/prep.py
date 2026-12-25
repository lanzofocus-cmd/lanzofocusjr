#!/usr/bin/env python3
"""Build projects/<name>/motion/data.json for motion/render.js: word times, the drop and the song's beats.
  python3 motion/prep.py projects/<name>        (run from video/)"""
import importlib.util, json, os, sys

VID = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, VID)
import wordtimes

proj = sys.argv[1]
spec = importlib.util.spec_from_file_location("scenes", os.path.join(proj, "scenes.py"))
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
tm = json.load(open(os.path.join(proj, "timings.json")))
segs = tm["segments"]
words = wordtimes.line_word_times(proj, mod.LINES, segs, tm["intro"])
lines = [[[w, round(segs[i][0] + t, 3)] for w, t in ws] for i, ws in enumerate(words)]
drop = round(segs[mod.DROP_LINE][0] - getattr(mod, "DROP_LEAD", 0.5), 3)

# the kicks of the user's song after its drop (measured once: 76 BPM, first one 0.465 s after the drop)
BEAT0, BEAT = 0.465, 0.789
if getattr(mod, "MUSIC", "") == "twofaced":
    BEAT0, BEAT = 0.0, 60 / 73.7
beats = [round(drop + BEAT0 + k * BEAT, 3) for k in range(int((tm["end"] - drop - BEAT0) / BEAT) + 1)]

os.makedirs(os.path.join(proj, "motion"), exist_ok=True)
json.dump({"lines": lines, "drop": drop, "end": tm["end"], "beats": beats,
           "fromStart": getattr(mod, "MOTION_FROM_START", False)}, open(os.path.join(proj, "motion", "data.json"), "w"))
print("motion data: drop", drop, "beats", len(beats))
