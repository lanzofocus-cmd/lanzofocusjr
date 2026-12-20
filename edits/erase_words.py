"""Word-by-word versions of a quote picture for edits (user's request, Dec 2026).

    python3 -I edits/erase_words.py <picture> <out_dir> "Line one words|line two words|..."

The text argument is the words of each printed row (rows split by |), only to know how many words each row has.
Writes 00_full.jpg (the picture as given), then 01_minus1.jpg (last word gone), 02_minus2.jpg ... down to every word
gone. Words disappear from the LAST one backwards (bottom row first, right to left). Highlighter bars and
everything else stay pixel-identical, so the versions line up exactly when cut on the beat.
Run it on the upscaled square (edits/upscale_picture.py) so every version shares the same pixels.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def runs(idx, gap):
    out, s, p = [], idx[0], idx[0]
    for v in idx[1:]:
        if v > p + gap:
            out.append((s, p))
            s = v
        p = v
    out.append((s, p))
    return out


def find_words(lum, ink, counts):
    # drop paper specks: keep only blobs at least the size of a small full stop
    n_, lab, st, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), 8)
    ink = np.isin(lab, np.where(st[:, cv2.CC_STAT_AREA] >= max(12, (ink.shape[0] // 160) ** 2))[0][1:])
    rows = np.where(ink.sum(1) > max(3, ink.shape[1] // 400))[0]
    lines = [r for r in runs(rows, max(4, lum.shape[0] // 300)) if r[1] - r[0] > lum.shape[0] // 120]
    tall = max(r[1] - r[0] for r in lines)
    lines = [r for r in lines if r[1] - r[0] > tall * 0.45]  # specks / page edges are not text rows
    if len(lines) != len(counts):
        sys.exit(f"found {len(lines)} text rows, expected {len(counts)}: {lines}")
    words = []
    for (y0, y1), n in zip(lines, counts):
        cols = np.where(ink[y0:y1 + 1].any(0))[0]
        h = y1 - y0
        seg = [list(r) for r in runs(cols, max(2, int(h * 0.06)))]  # letters / letter groups
        while len(seg) > n:
            # punctuation (a lone "." or ",") always joins the word before it; otherwise close the smallest gap
            def low_dot(g):  # ink only near the baseline: . or ,
                ys = np.where(ink[y0:y1 + 1, g[0]:g[1] + 1].any(1))[0]
                return g[1] - g[0] < h * 0.3 and ys.max() - ys.min() < h * 0.35
            small = [i for i in range(1, len(seg)) if low_dot(seg[i])]
            i = small[0] if small else min(range(1, len(seg)), key=lambda j: seg[j][0] - seg[j - 1][1])
            seg[i - 1][1] = seg[i][1]
            del seg[i]
        starts, ends = [g[0] for g in seg], [g[1] for g in seg]
        for x0, x1 in zip(starts, ends):
            words.append((int(x0), int(y0 - h * 0.25), int(x1), int(y1 + h * 0.25)))
    return words


def main():
    src, out_dir, text = sys.argv[1], sys.argv[2], sys.argv[3]
    counts = [len(r.split()) for r in text.split("|")]
    os.makedirs(out_dir, exist_ok=True)
    img = np.asarray(Image.open(src).convert("RGB"))
    a = img.astype(np.float32)
    lum = a.mean(2)
    k = max(9, img.shape[0] // 90) | 1
    bg = cv2.GaussianBlur(cv2.dilate(lum, np.ones((k, k), np.uint8)), (0, 0), k / 3)  # local paper/highlight level
    # ink is dark in EVERY channel; the highlighter is dark only in blue, so compare the brightest channel
    mx = a.max(2)
    mbg = cv2.GaussianBlur(cv2.dilate(mx, np.ones((k, k), np.uint8)), (0, 0), k / 3)
    words = find_words(lum, (mx < mbg * 0.5), counts)
    H, W = lum.shape
    text_top = min(w[1] for w in words)
    text_bot = max(w[3] for w in words)
    red = (a[..., 0] - a[..., 1:].max(2)) > 35  # red pen underlines stay
    yel = ((a[..., 1] - a[..., 2]) > 50).astype(np.float32)  # highlighter
    lh = int(np.median([(w[3] - w[1]) / 1.5 for w in words]))
    # the bars, letters included: close along rows only, so descenders hanging below a bar don't turn yellow
    bar = cv2.morphologyEx(yel.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, int(lh * 1.6) | 1), np.uint8))
    bar = cv2.morphologyEx(bar, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    rr = max(2, int(lh * 0.07))
    inkall = cv2.dilate(((mx < mbg * 0.72) & ~red).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4 * rr + 1,) * 2))
    inbox = np.zeros_like(inkall)  # only real letters count as ink (grey paper texture must stay in the average)
    for x0, y0, x1, y1 in words:
        inbox[max(0, y0):y1 + 1, max(0, x0 - lh // 3):x1 + lh // 3 + 1] = 1
    inkall *= inbox
    rng = np.random.default_rng(1)
    cur = a.copy()
    Image.fromarray(img).save(os.path.join(out_dir, "00_full.jpg"), quality=97, subsampling=0)
    for i, (x0, y0, x1, y1) in enumerate(reversed(words), 1):
        x0, y0 = max(0, x0 - 6), max(0, y0)
        x1, y1 = min(img.shape[1] - 1, x1 + 6), min(img.shape[0] - 1, y1)
        h = (y1 - y0) / 1.5  # letter height
        pad = int(h * 0.6)
        Y0, Y1, X0, X1 = max(0, y0 - pad), min(H, y1 + pad + 1), max(0, x0 - pad), min(W, x1 + pad + 1)
        crop = cur[Y0:Y1, X0:X1]
        # ink = clearly darker than the paper/highlight around it; red underlines are kept (not ink)
        m = np.zeros(crop.shape[:2], np.uint8)
        sl = (slice(y0 - Y0, y1 - Y0 + 1), slice(x0 - X0, x1 - X0 + 1))
        m[sl] = ((mx < mbg * 0.6) & ~red)[Y0:Y1, X0:X1][sl]
        r = max(2, int(h * 0.11))
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        # smooth colour underneath, from the SAME surface only (highlighter pixels fill the bar, paper the paper),
        # so bar edges stay straight even where tall letters touch them
        okp = ((m == 0) & (inkall[Y0:Y1, X0:X1] == 0)).astype(np.float32)  # never average in other letters
        bc = bar[Y0:Y1, X0:X1].astype(np.float32)
        sig = max(2.0, h * 0.25)
        low = np.zeros_like(crop)
        for surf in (bc, 1 - bc):
            w = okp * surf * (yel[Y0:Y1, X0:X1] if surf is bc else 1)
            est, got = np.zeros_like(crop), np.zeros(w.shape + (1,), np.float32)
            for sg in (sig, sig * 2.5, sig * 6):  # wider where the nearest clean pixels are far away
                num = cv2.GaussianBlur(crop * w[..., None], (0, 0), sg)
                den = cv2.GaussianBlur(w, (0, 0), sg)[..., None]
                take = np.clip(den / 0.05, 0, 1) * (1 - got)
                est += num / np.maximum(den, 1e-6) * take
                got += take
            low += est / np.maximum(got, 1e-6) * surf[..., None]
        # texture: the real paper grain from just above the text block (same paper), as a relative pattern
        dy = (text_top - pad - (Y1 - Y0)) - Y0  # paper just above the whole text block
        if Y0 + dy < 0:
            dy = text_bot + pad - Y0
        donor = a[Y0 + dy:Y1 + dy, X0:X1]
        if donor.shape != crop.shape:
            donor = a[0:Y1 - Y0, X0:X1]
        dl = cv2.GaussianBlur(donor, (0, 0), max(2.0, h * 0.2))  # keep the coarse paper grain too
        tex = (donor - dl) / (dl + 1)
        fill = low * (1 + tex)
        mm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(1.0, r * 0.5))[..., None].clip(0, 1)
        cur[Y0:Y1, X0:X1] = crop * (1 - mm) + fill * mm
        Image.fromarray(cur.clip(0, 255).astype(np.uint8)).save(
            os.path.join(out_dir, f"{i:02d}_minus{i}.jpg"), quality=97, subsampling=0)
    print(f"{len(words)} words -> {len(words) + 1} pictures in {out_dir}")


if __name__ == "__main__":
    main()
