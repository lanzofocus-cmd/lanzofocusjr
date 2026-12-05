"""post.py proj [exact|snap]: normalise pins, choose the 1.5 s intro lead-in (natural lead-in if the clip has one, else a
vocal-free 1.5 s window ending on a beat of the clip's grid), write PREROLL/CLIP."""
import sys, re
sys.path.insert(0, "/home/user/lanzofocusjr/video")
import numpy as np
import songedit as se
proj = sys.argv[1]; mode = sys.argv[2] if len(sys.argv) > 2 else "exact"
import os
s = open(proj + ("/edit.py.pre" if os.path.exists(proj + "/edit.py.pre") else "/edit.py")).read()
head, body, tail = s.split("'''")
body = re.sub(r"\{([\d.]+)\}\*(\S+?)\*", r"*{\1}\2*", body)             # {t}*W* -> *{t}W*
if mode == "exact":
    body = re.sub(r"\{([\d.]+)\}", r"{=\1}", body)
times = [float(x) for x in re.findall(r"\{=?([\d.]+)\}", body)]
t1 = min(times); lastw = max(times)
cend = float(re.search(r"CLIP = \(([\d.]+), ([\d.]+)\)", head).group(2))
y = se.load(proj + "/song.m4a", 0, None); se.vocal_env(y); e = se.VOICE["e"]; t = np.arange(len(e)) * se.DT
full = se.onset_env(y, 30, 8000); beats, bpm = se.beat_grid(full, len(y) / se.SR); per = 60 / bpm
def vocal(a, b):
    m = (t >= a) & (t < b); return float(e[m].mean()) if m.any() else 9
nat = t1 - 1.5
head = re.sub(r"PREROLL = \(.*\)\n|PREROLL_INSTRUMENTAL = True\n", "", head)
if nat >= 0 and vocal(nat, t1 - 0.05) < 0.7:
    c0 = round(nat, 2); pre = None; why = f"natural lead-in (vocal {vocal(nat, t1-0.05):.2f})"
else:
    c0 = round(max(0.0, t1 - 0.02), 2)
    res = []
    for k in range(-int(c0 / per) - 1, int(len(y) / se.SR / per)):
        b = c0 + k * per; a = b - 1.5
        if a < 0.2 or b > min(cend, len(y) / se.SR) - 0.3: continue
        res.append((vocal(a, b), round(a, 2), round(b, 2)))
    res.sort(); v, a, b = res[0]; pre = (a, b); why = f"preroll vocal {v:.2f}"
head = re.sub(r"CLIP = \(([\d.]+), ([\d.]+)\)", lambda m: f"CLIP = ({c0}, {m.group(2)})", head)
if pre:
    head = head.replace("MIN_TOTAL", f"PREROLL = ({pre[0]}, {pre[1]})\nPREROLL_INSTRUMENTAL = True\nMIN_TOTAL", 1)
if mode == "exact" and "SNAP_VOICE" not in head:
    head = head.replace("MIN_TOTAL", "SNAP_VOICE = False\nMIN_TOTAL", 1)
open(proj + "/edit.py.pre", "w").write(s)
open(proj + "/edit.py", "w").write(head + "'''" + body + "'''" + tail)
print(proj.split("/")[-1], f"first {t1:.2f} clip0 {c0}", why, f"preroll {pre}")
