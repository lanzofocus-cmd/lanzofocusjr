#!/usr/bin/env python3
"""One-off repair used on the "to become a star you must burn" edit (Dec 2026): the editor's text animation
drew "must" as scratchy shapes for ~0.5 s. This pastes the clean "must" from the first good frame, rescaled to
the "you" next to it, into every broken frame after erasing the scratches (OpenCV inpaint), and holds the clean
frame over the one cut frame that mixed both layouts.
usage: python3 -I edits/fix_broken_word.py smoothed.mp4 fixed.mp4 debug_dir   (pip install scipy opencv-python-headless)
The pixel windows (you/must/burn positions, frame range 200-290) are specific to that clip: for another broken
word, copy this and adjust the windows after looking at a pixel grid of a broken and a clean frame."""
import subprocess, sys
import numpy as np, cv2
from scipy import ndimage

SRC, DST, DBG = sys.argv[1], sys.argv[2], sys.argv[3]
W = H = 1280
raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).copy()
print(len(F), "frames")
gray = lambda im: im.mean(2)


def bbox(im, x0, x1, y0, y1, minarea=250, thr=110):
    """Union bbox (x0,y0,x1,y1) of big dark components inside a window, plus their mask."""
    g = gray(im[y0:y1, x0:x1])
    lab, n = ndimage.label(g < thr)
    if n == 0:
        return None, None
    areas = ndimage.sum(np.ones_like(g), lab, range(1, n + 1))
    keep = np.isin(lab, [i + 1 for i, a in enumerate(areas) if a >= minarea])
    if not keep.any():
        return None, None
    ys, xs = np.nonzero(keep)
    return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1), keep


def burn_level(im):
    return (gray(im[900:1010, 500:820]) < 110).mean()


def garble_level(im, you):
    x1 = you[2] + 8
    return (gray(im[you[1] - 10:you[3] + 10, x1:x1 + 280]) < 215).sum()


lo, hi = 200, 290  # search window (frames) around 3.3 s - 4.8 s
bl = np.array([burn_level(F[k]) for k in range(lo, hi)])
full = bl.max()
first_clean = lo + int(np.argmax(bl > 0.85 * full))
blends = [k for k in range(lo, first_clean) if bl[k - lo] > 0.02 * full]
print("burn levels", (bl[first_clean - lo - 4:first_clean - lo + 1] / full).round(3))
C = F[first_clean]
you_c, _ = bbox(C, 320, 620, 690, 890)
must_c, mmask = bbox(C, you_c[2] + 10, 975, you_c[1] - 15, you_c[3] + 5)
print("first clean", first_clean, "blend frames", blends, "you", you_c, "must", must_c)

# clean "must" patch: colour + alpha (darkness), limited to the letter shapes
mx0, my0, mx1, my1 = must_c
pad = 4
patch = C[my0 - pad:my1 + pad, mx0 - pad:mx1 + pad].astype(np.float32)
g = gray(patch)
shape = np.zeros(g.shape, bool)
shape[pad:-pad, pad:-pad] = mmask[my0 - (you_c[1] - 15):my1 - (you_c[1] - 15), mx0 - (you_c[2] + 10):mx1 - (you_c[2] + 10)]
shape = ndimage.binary_dilation(shape, iterations=4)
alpha = np.clip((240 - g) / (240 - 25), 0, 1) * shape
alpha = cv2.GaussianBlur(alpha.astype(np.float32), (3, 3), 0.6)
ink = np.full_like(patch, 18.0)  # the text is near-black

# broken frames: "you" is there, and something garbled sits to its right
broken, levels = [], {}
for k in range(lo, first_clean):
    if k in blends:
        continue
    y, _ = bbox(F[k], 320, 620, 690, 890)
    if y is None:
        continue
    lv = garble_level(F[k], y)
    if lv > 600:
        broken.append(k); levels[k] = (lv, y)
ref = np.median([levels[k][0] for k in broken])
print("broken frames", broken[0], "-", broken[-1], len(broken))

for k in broken:
    lv, y = levels[k]
    im = F[k]
    s = ((y[3] - y[1]) / (you_c[3] - you_c[1]) + (y[2] - y[0]) / (you_c[2] - you_c[0])) / 2
    # erase the garbled glyphs right of "you"
    ex0, ex1 = y[2] + 6, min(y[2] + 6 + int(300 * s), 930)
    ey0, ey1 = y[1] - 12, y[3] + 12
    sub = im[ey0:ey1, ex0:ex1]
    dark = gray(sub) < 215
    lab, n = ndimage.label(dark)
    if n:
        areas = ndimage.sum(np.ones(dark.shape), lab, range(1, n + 1))
        dark = np.isin(lab, [i + 1 for i, a in enumerate(areas) if a >= 12])
    m = np.zeros((H, W), np.uint8)
    m[ey0:ey1, ex0:ex1] = ndimage.binary_dilation(dark, iterations=3) * 255
    im = cv2.inpaint(np.ascontiguousarray(im), m, 5, cv2.INPAINT_TELEA)
    # paste the clean "must", scaled to this frame's "you" and placed at the same spacing
    ph, pw = alpha.shape
    nw, nh = max(1, int(round(pw * s))), max(1, int(round(ph * s)))
    a = cv2.resize(alpha, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC).clip(0, 1)
    a *= min(1.0, lv / ref)  # keep the word's own pop-in timing
    px = int(round(y[2] + (mx0 - pad - you_c[2]) * s))
    py = int(round(y[1] + (my0 - pad - you_c[1]) * s))
    reg = im[py:py + nh, px:px + nw].astype(np.float32)
    a = a[:reg.shape[0], :reg.shape[1], None]
    im[py:py + nh, px:px + nw] = (reg * (1 - a) + 18.0 * a + 0.5).astype(np.uint8)
    F[k] = im
for k in blends:  # cut frames that mixed old + new layout: hold the first clean frame
    F[k] = F[first_clean]

for k in [broken[0], broken[len(broken) // 2], broken[-1]]:
    cv2.imwrite(f"{DBG}/fixed_{k}.jpg", cv2.cvtColor(F[k][600:950, 300:1000], cv2.COLOR_RGB2BGR))

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                        "-i", SRC, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "slow", "-crf", "11", "-tune", "animation",
                        "-profile:v", "high", "-g", "120", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", DST], stdin=subprocess.PIPE)
enc.stdin.write(F.tobytes())
enc.stdin.close()
enc.wait()
print("done", DST)
