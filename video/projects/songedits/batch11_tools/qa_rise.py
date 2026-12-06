"""qa_rise.py proj : for each pin, find when the isolated-vocal energy first reaches 30% of its local rise (within +-0.25 s) and report visual start (pin - WORD_LEAD) minus that time."""
import sys, re
sys.path.insert(0, "/home/user/lanzofocusjr/video")
import numpy as np
import songedit as se
proj = sys.argv[1]; lead = 0.04
src = open(proj + "/edit.py").read(); body = src.split("'''")[1]
pins = [float(x) for x in re.findall(r"\{=([\d.]+)\}", body)]
y = se.load(proj + "/song.m4a", 0, None)
se.vocal_env(y); e = se.VOICE["e"]; t = np.arange(len(e)) * se.DT
e = np.convolve(e, np.ones(3) / 3, mode="same")
d = []
for p in pins:
    m = (t >= p - 0.25) & (t <= p + 0.25)
    if not m.any(): continue
    ee = e[m]; tt = t[m]
    lo = ee[: max(1, len(ee) // 3)].min(); hi = ee.max()
    if hi - lo < 0.25: continue
    thr = lo + 0.3 * (hi - lo)
    k = int(np.argmax(ee > thr)); d.append((p - lead) - tt[k])
d = np.array(d)
print(proj.split('/')[-1], "n", len(d), "visual-start minus 30%%-rise: median %+.3f  p25 %+.3f  p75 %+.3f" % (np.median(d), np.percentile(d, 25), np.percentile(d, 75)))
