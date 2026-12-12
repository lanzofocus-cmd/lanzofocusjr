"""Find the TikTok outro jingle at the end of a reference's audio and write AUDIO_CUT into spec.py.

The jingle is the last sound of a TikTok download: a short silent gap, then a loud burst (~0.8 s) over the
TikTok end screen. The renderer cuts the audio at AUDIO_CUT (short fade) and keeps silence after it, so the
jingle never plays over our end card.

usage: python3 tools/outro_cut.py <project_dir> [--show]
"""
import os, re, sys
import numpy as np, librosa

P = sys.argv[1]
y, sr = librosa.load(os.path.join(P, "audio.wav"), sr=16000)
hop = 160                                    # 10 ms
r = librosa.feature.rms(y=y, frame_length=400, hop_length=hop)[0]
t = np.arange(len(r)) * hop / sr
dur = len(y) / sr
cut = None
peak = r.max()
# the jingle ends in digital silence that lasts to the end of the file
alive = np.nonzero(r > 0.02 * peak)[0]
if len(alive) and dur - t[alive[-1]] > 0.4:
    tend = t[alive[-1]]
    # the jingle starts ~0.6-1.4 s before that, with the sharpest rise in the clip's final seconds
    i0, i1 = np.searchsorted(t, tend - 1.4), np.searchsorted(t, tend - 0.55)
    rise = r[i0 + 3:i1] - r[i0:i1 - 3]
    if len(rise):
        k = i0 + 3 + int(np.argmax(rise))
        while k > i0 and r[k - 1] < r[k] and r[k - 1] > 0.25 * r[k]:
            k -= 1
        burst = r[k:k + 25].max()
        if burst > 0.45 * peak and rise.max() > 0.3 * peak:
            cut = float(t[k]) - 0.02
print(f"{os.path.basename(P.rstrip('/'))}: audio {dur:.2f}s jingle cut at {cut}")
if "--show" in sys.argv:
    print(" ".join(f"{a:.2f}:{b / peak:.2f}" for a, b in zip(t[::5], r[::5]) if a > dur - 6))
sp = os.path.join(P, "spec.py")
if os.path.exists(sp) and cut is not None:
    src = open(sp).read()
    src = re.sub(r"\nAUDIO_CUT = [0-9.]+\n", "\n", src)
    src = src.rstrip("\n") + f"\nAUDIO_CUT = {cut:.3f}\n"
    open(sp, "w").write(src)
