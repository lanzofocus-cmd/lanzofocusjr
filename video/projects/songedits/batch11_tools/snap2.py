"""snap2.py proj : set every exact pin to the strongest vocal onset within +-0.12 s, minus 0.02 s (text starts on/just before the sound).
Report the average shift. Keeps order (>=0.04 s apart)."""
import sys, re
sys.path.insert(0, "/home/user/lanzofocusjr/video")
import numpy as np
import songedit as se
proj = sys.argv[1]
W = float(sys.argv[2]) if len(sys.argv) > 2 else 0.12
OFF = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
src = open(proj + "/edit.py").read()
if not __import__('os').path.exists(proj + "/edit.py.pre3"):
    open(proj + "/edit.py.pre3", "w").write(src)
src = open(proj + "/edit.py.pre3").read()
head, body, tail = src.split("'''")
y = se.load(proj + "/song.m4a", 0, None)
env = se.vocal_env(y); pk = se.peaks(env, wait=0.05, k=0.3)
ot = pk * se.DT; os_ = env[pk]
prev = -1; shifts = []
def fix(m):
    global prev
    t = float(m.group(1)); rest = m.group(2)
    c = [(os_[i], ot[i]) for i in range(len(ot)) if t - W <= ot[i] <= t + W]
    new = (max(c)[1] - OFF) if c else t
    new = max(new, prev + 0.04, 0.0); prev = new; shifts.append(new - t)
    return "{=%.2f}%s" % (new, rest)
out = []
for line in body.split("\n"):
    prev = -1
    out.append(re.sub(r"\{=([\d.]+)\}(\S*)", fix, line))
open(proj + "/edit.py", "w").write(head + "'''" + "\n".join(out) + "'''" + tail)
a = np.array(shifts)
print(proj.split('/')[-1], "pins", len(a), "mean shift %+.3f" % a.mean(), "median %+.3f" % np.median(a), "min %+.2f max %+.2f" % (a.min(), a.max()))
