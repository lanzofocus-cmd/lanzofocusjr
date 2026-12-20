"""Word-by-word versions of a quote picture for edits (user's request, Dec 2026).

    python3 -I edits/erase_words.py <picture> <out_dir> "Line one words|line two words|..."

The text argument is the words of each printed row (rows split by |), only to know how many words each row has.
Writes 00_full.jpg (the picture as given), then 01_minus1.jpg (last word gone), 02_minus2.jpg ... down to every word
gone. Words disappear from the LAST one backwards (bottom row first, right to left). The highlight under each removed word goes
with it (LF_KEEP_BAR=1 keeps the bars); everything else stays pixel-identical, so the versions line up exactly when cut on the beat.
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
            words.append((int(x0), int(y0 - h * 0.25), int(x1), int(y1 + h * 0.25)))  # same y = same row
    return words


# The user's rule (Dec 2026): the highlight under a removed word goes too (LF_KEEP_BAR=1 keeps the bars)
ERASE_BAR = os.environ.get("LF_KEEP_BAR") != "1"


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
    disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    fringe = ((a[..., 1] - a[..., 2]) > 18).astype(np.uint8)
    bard = cv2.dilate(bar, disk(2 * rr))  # bar + its soft edge
    bard = np.maximum(bard, cv2.dilate(bard, disk(3 * rr)) * fringe)  # + the faint yellow fringe
    bard = cv2.dilate(bard, disk(rr))  # + the slightly dark rim around it
    blab = cv2.connectedComponents(bar, connectivity=4)[1]  # one label per bar (undilated: bars stay apart)
    # every ink blob (letter, dot, serif) and every red underline belongs to ONE word: the one it sits in
    # (lines can be so close that one row's ascenders reach into the row above's box)
    nW = len(words)
    owner_ink = [np.zeros_like(bar) for _ in range(nW)]
    owner_red = [np.zeros_like(bar) for _ in range(nW)]
    cen = [((x0 + x1) / 2, (y0 + y1) / 2) for x0, y0, x1, y1 in words]
    ex = int(lh * 0.15)
    for src, dest, below in (((mx < mbg * 0.6) & ~red, owner_ink, False), (red, owner_red, True)):
        n_, lab, st, cxy = cv2.connectedComponentsWithStats(src.astype(np.uint8), 8)
        for j in range(1, n_):
            cx, cy = cxy[j]
            if st[j, cv2.CC_STAT_AREA] < 4:
                continue
            best, bd = None, 1e9
            for wi, (x0, y0, x1, y1) in enumerate(words):
                if not (x0 - ex <= cx <= x1 + ex) or not (y0 - lh * 0.6 <= cy <= y1 + lh * 0.6):
                    continue
                d = cy - cen[wi][1]
                if below and d < 0:  # an underline belongs to the word ABOVE it
                    continue
                if abs(d) < bd:
                    best, bd = wi, abs(d)
            if best is not None:
                x, y, w, h_ = st[j, :4]
                dest[best][y:y + h_, x:x + w] |= (lab[y:y + h_, x:x + w] == j).astype(np.uint8)
    inkraw = [cv2.dilate(m, disk(max(1, rr // 2))) for m in owner_ink]  # to protect words still shown
    inkw = [cv2.dilate(np.maximum(m, r_), disk(max(2, int(lh * 0.11)))) for m, r_ in zip(owner_ink, owner_red)]
    # each word's piece of highlighter: from the gap before it (if that word is highlighted too) to the bar's end
    piece = []
    split = [False] * len(words)  # True: the bar goes on to the left (word before is highlighted too)
    for wi, (x0, y0, x1, y1) in enumerate(words):
        p_ = np.zeros_like(bar)
        if ERASE_BAR:
            yc = (y0 + y1) // 2
            ids = np.unique(blab[yc - lh // 3:yc + lh // 3 + 1, x0:x1 + 1])
            ids = ids[ids > 0]
            if len(ids):
                comp = np.isin(blab, ids)
                rws, cls = np.where(comp.any(1))[0], np.where(comp.any(0))[0]
                # everything bar-ish in this bar's box (catches thin slivers along its ends too)
                mine = np.zeros_like(bard)
                r0, r1 = max(0, rws[0] - 2 * rr), rws[-1] + 2 * rr + 1
                c0, c1 = max(0, cls[0] - 8 * rr), cls[-1] + 8 * rr + 1
                mine[r0:r1, c0:c1] = bard[r0:r1, c0:c1]
                others = ((blab > 0) & ~comp).astype(np.uint8)
                if others.any():  # lines close together: a pixel belongs to the NEAREST bar only
                    d_self = cv2.distanceTransform((~comp).astype(np.uint8), cv2.DIST_L2, 3)
                    d_oth = cv2.distanceTransform(1 - others, cv2.DIST_L2, 3)
                    mine *= (d_self <= d_oth).astype(np.uint8)
                cols = np.where(mine.any(0))[0]
                prev = words[wi - 1] if wi > 0 and words[wi - 1][1] == y0 else None
                bx0 = (prev[2] + x0) // 2 if prev and cls[0] < prev[2] else 0
                split[wi] = bx0 > 0
                p_[:, bx0:] = mine[:, bx0:]
        piece.append(p_)
    # ONE blank page for the whole text area: every version takes its erased pixels from this same plate
    allm = np.maximum.reduce(inkw + piece + [inkall])
    hole = cv2.dilate(allm, disk(rr))
    if ERASE_BAR:  # include the thin paper gaps between bars, so the empty page has no seams
        hole = np.maximum(hole, cv2.morphologyEx(hole, cv2.MORPH_CLOSE, np.ones((int(lh * 0.8) | 1, 1), np.uint8)))
    ok = (cv2.dilate(hole, disk(2 * rr)) == 0).astype(np.float32)
    if not ERASE_BAR:
        ok = ok * (1 - bard)
    sig = max(2.0, lh * 0.35)
    low, got = np.zeros_like(a), np.zeros(lum.shape + (1,), np.float32)
    for sg in (sig, sig * 2.5, sig * 6, sig * 15):
        num = cv2.GaussianBlur(a * ok[..., None], (0, 0), sg)
        den = cv2.GaussianBlur(ok, (0, 0), sg)[..., None]
        take = np.clip(den / 0.05, 0, 1) * (1 - got)
        low += num / np.maximum(den, 1e-6) * take
        got += take
    low /= np.maximum(got, 1e-6)
    top = max(8, text_top - lh)
    ys = (top - 1 - (np.arange(H) - top) % (top - 1)).clip(0, H - 1)  # paper above the text, mirrored
    donor = a[ys]
    dl = cv2.GaussianBlur(donor, (0, 0), max(2.0, lh * 0.2))
    paper_plate = low * (1 + (donor - dl) / (dl + 1))
    plate = paper_plate
    if not ERASE_BAR:  # keep-bar mode: inside bars, refill with the bar colour instead
        okb = (bar * (1 - np.maximum.reduce(inkw)) * yel).astype(np.float32)
        nb = cv2.GaussianBlur(a * okb[..., None], (0, 0), sig)
        db = cv2.GaussianBlur(okb, (0, 0), sig)[..., None]
        barfill = (nb / np.maximum(db, 1e-6)) * (1 + (donor - dl) / (dl + 1))
        plate = np.where(bar[..., None] > 0, barfill, paper_plate)
    Image.fromarray(img).save(os.path.join(out_dir, "00_full.jpg"), quality=97, subsampling=0)
    soft = lambda m: cv2.GaussianBlur(m.astype(np.float32), (0, 0), max(1.0, rr * 0.6))[..., None].clip(0, 1)
    for i in range(1, len(words) + 1):
        keep = len(words) - i  # words still printed
        gone = np.maximum.reduce(inkw[keep:] + piece[keep:])
        for pc, sp in zip(piece[keep:], split[keep:]):  # yellow left in a removed bar's box goes too (end slivers)
            rws, cls = np.where(pc.any(1))[0], np.where(pc.any(0))[0]
            if len(rws):
                r0, r1, c0, c1 = rws[0], rws[-1] + 1, (cls[0] if sp else max(0, cls[0] - 10 * rr)), cls[-1] + 10 * rr + 1
                gone[r0:r1, c0:c1] = np.maximum(gone[r0:r1, c0:c1], cv2.dilate(fringe, disk(rr))[r0:r1, c0:c1])
        if keep == 0:
            gone = hole  # nothing left: the whole text area is clean paper
        else:
            protect = np.maximum.reduce(inkraw[:keep])
            # and the highlight of every word still shown (its own piece, up to where the next word's starts)
            for k in range(keep):
                own = piece[k] if k + 1 >= len(words) or not split[k + 1] else piece[k] * (1 - piece[k + 1])
                protect = np.maximum(protect, cv2.erode(own, disk(max(1, rr // 2))))
            gone = gone * (1 - protect)
        mm = soft(gone)
        out = a * (1 - mm) + plate * mm
        Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(
            os.path.join(out_dir, f"{i:02d}_minus{i}.jpg"), quality=97, subsampling=0)
    print(f"{len(words)} words -> {len(words) + 1} pictures in {out_dir}")


if __name__ == "__main__":
    main()
