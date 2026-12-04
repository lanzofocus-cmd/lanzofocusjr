"""tighten.py proj: pins that sit >0.15 s after the nearest earlier vocal onset (<=0.30 s) are moved to onset+0.10."""
import sys, re, numpy as np
sys.path.insert(0, "/home/user/lanzofocusjr/video")
import songedit as se
proj = sys.argv[1]
src = open(proj + "/edit.py").read(); head, body, tail = src.split("'''")
y = se.load(proj + "/song.m4a", 0, None)
env = se.vocal_env(y); on = se.peaks(env, wait=0.06, k=0.4) * se.DT
out = []; prev = -1; moved = 0; skipped = []
def fix(m):
    global prev, moved
    t = float(m.group(1)); word = m.group(2)
    before = [o for o in on if t - 0.35 <= o <= t + 0.005]
    new = t
    if before:
        lag = t - max(before)
        if 0.15 < lag <= 0.30:
            new = max(before) + 0.10; moved += 1
        elif lag > 0.30:
            skipped.append((word, t, round(lag, 2)))
    new = max(new, prev + 0.04); prev = new
    return "{=%.2f}%s" % (new, word)
lines = []
for line in body.split("\n"):
    prev = -1
    lines.append(re.sub(r"\{=([\d.]+)\}(\S*)", fix, line))
open(proj + "/edit.py.pre2", "w").write(src)
open(proj + "/edit.py", "w").write(head + "'''" + "\n".join(lines) + "'''" + tail)
print(proj.split('/')[-1], "moved", moved, "skipped(lag>0.30)", skipped)
