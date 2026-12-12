"""Find the beat drop and every kick after it, from no_vocals.wav.

usage: python3 tools/kicks.py <project_dir> [--drop S] [--show]
Writes DROP and KICKS into <project_dir>/spec.py (replacing old values).
Kick = onset of the 30-130 Hz band (backtracked peak, >= 0.22 s apart, loud enough
against the band's level). Drop = the biggest sustained jump in low-band energy;
if the beat runs from the start, the drop is where steady kicks begin.
"""
import os, re, sys
import numpy as np, librosa
from scipy.signal import butter, sosfiltfilt

P = sys.argv[1]
SR = 22050
HOP = 128
y, _ = librosa.load(os.path.join(P, "no_vocals.wav"), sr=SR)
low = sosfiltfilt(butter(4, [30, 130], btype="band", fs=SR, output="sos"), y)

sys.path.insert(0, P)
import importlib.util
_s = importlib.util.spec_from_file_location("spec", os.path.join(P, "spec.py"))
spec = importlib.util.module_from_spec(_s); _s.loader.exec_module(spec)
LIMIT = spec.END_CARD - 0.05          # ignore the end-card sound effect

env = librosa.feature.rms(y=low, frame_length=512, hop_length=HOP)[0]
tt = librosa.frames_to_time(np.arange(len(env)), sr=SR, hop_length=HOP)
inr = tt < LIMIT
ref = np.percentile(env[inr], 99) + 1e-9
envn = np.where(inr, env / ref, 0)

fr = SR / HOP
RISE = float(sys.argv[sys.argv.index("--rise") + 1]) if "--rise" in sys.argv else 2.2
LVL = float(sys.argv[sys.argv.index("--lvl") + 1]) if "--lvl" in sys.argv else 0.4
kicks, last = [], -9
n1, n2 = int(0.035 * fr), int(0.06 * fr)
for i in range(n1, len(envn) - n2):
    pre = envn[i - n1:i + 1].min() + 0.01
    post = envn[i:i + n2].max()
    if post / pre > RISE and post > LVL and tt[i] - last > 0.2:
        # start of the hit: frame of steepest rise inside the window
        j = i + int(np.argmax(np.diff(envn[i:i + n2 + 1])))
        kicks.append(float(tt[j])); last = tt[j]

# drop: biggest rise of 2 s mean low energy, after/before
w = int(2.0 * fr)
best, drop = 0, None
for i in range(w, len(envn) - w, 8):
    r = envn[i:i + w].mean() / (envn[i - w:i].mean() + 0.05)
    if r > best:
        best, drop = r, tt[i]
if "--drop" in sys.argv:
    drop = float(sys.argv[sys.argv.index("--drop") + 1])
elif best < 1.8:
    # no clear drop: start where kicks run steadily (4 kicks within 3 s)
    drop = None
    for i in range(len(kicks) - 3):
        if kicks[i + 3] - kicks[i] < 3.0:
            drop = kicks[i]; break
else:
    # snap to first kick at/after drop - 0.15
    nxt = [k for k in kicks if k >= drop - 0.15]
    drop = nxt[0] if nxt else drop
KICKS = [round(k, 3) for k in kicks if drop is not None and k >= drop - 1e-6]
print(f"{os.path.basename(P.rstrip('/'))}: ratio {best:.2f} drop {drop if drop is None else round(drop,2)} "
      f"kicks {len(KICKS)} (all {len(kicks)}) med gap {np.median(np.diff(KICKS)) if len(KICKS)>1 else 0:.2f}")
if "--show" in sys.argv:
    print(KICKS)

sp = os.path.join(P, "spec.py")
src = open(sp).read()
src = re.sub(r"\n# kick colour flips.*?\nKICKS = \[.*?\]\n", "\n", src, flags=re.S)
src = src.rstrip("\n") + "\n\n# kick colour flips (tools/kicks.py)\n" + \
      f"DROP = {None if drop is None else round(drop, 3)!r}\nKICKS = {KICKS!r}\n"
open(sp, "w").write(src)
