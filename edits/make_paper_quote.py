"""Highlighted quote on a real book page (the user's "Start scared." style), square, very high resolution.

Usage: python3 edits/make_paper_quote.py BLANK1.png[,BLANK2.png,...] OUT_DIR "Line one|line two" ["Another quote" ...]
  One quote per argument, "|" splits lines (one highlighter bar per line). Writes OUT_DIR/NN_<slug>.jpg, 2160x2160.
BLANK_PAPER: a square photo of the empty page (edits/papers/highlight_blank.png, made from the user's own
"Start scared." photo with the text painted out). Text is drawn natively at full size (FreeSerif Bold, a Times-style bold that
matched the user's photos best), the highlighter keeps the paper grain (chisel tip, streaks), ink gets a letterpress texture, and photo() makes it look
like a phone photo of the page (tilt, perspective, uneven light, soft corners, sensor noise).
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2160
FONT = "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf"  # Times-style bold: best overlap with the user's photos
CAP = 118             # cap height in px (user's photos: S = 66 px on a 1079 px page, x2)
SQUEEZE = 1.0
TRACK = 0.018         # extra letter spacing (em), like the photos
BAR_PAD_X = 66        # bar beyond the text, like the photos
BAR_H = 196           # bar height (98 px on their 1079 px page)
LINE_GAP = 14         # gap between stacked bars
# The user zooms into these pages in their edits, so text + highlights are drawn smaller than in their photos
# (user, Dec 2026): TEXT_SCALE shrinks everything together (env LF_TEXT_SCALE to change it).
TEXT_SCALE = float(os.environ.get("LF_TEXT_SCALE", "0.6"))
CAP, BAR_PAD_X, BAR_H, LINE_GAP = CAP * TEXT_SCALE, BAR_PAD_X * TEXT_SCALE, BAR_H * TEXT_SCALE, LINE_GAP * TEXT_SCALE
HIGHLIGHT = np.array([0.99, 1.02, 0.035])  # highlighter = paper x this (measured on the user's photo)
INK = np.array([12.0, 8.0, 3.0])


def paper(path):
    p = Image.open(path).convert("RGB").resize((S, S), Image.LANCZOS)
    p = p.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=0))
    a = np.asarray(p).astype(np.float32)
    rng = np.random.default_rng(7)
    grain = np.asarray(Image.fromarray(rng.normal(128, 40, (S, S)).clip(0, 255).astype(np.uint8))
                       .filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[..., None] - 128
    return a * 1.035 + grain * 0.06


def rough_rect(w, h, x0, y0, x1, y1, seed):
    """Highlighter stroke: a rectangle with slightly uneven edges."""
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), np.float32)
    ys = np.arange(y0 - 8, y1 + 8)
    xs = np.arange(x0 - 8, x1 + 8)
    ymid = (y0 + y1) / 2
    tip_l, tip_r = np.tan(np.radians(rng.uniform(-3, 3))), np.tan(np.radians(rng.uniform(-3, 3)))  # chisel tip (small: user wants it straight)
    jl = np.interp(ys, np.linspace(ys[0], ys[-1], 12), rng.normal(0, 1.5, 12)) + (ys - ymid) * tip_l
    jr = np.interp(ys, np.linspace(ys[0], ys[-1], 12), rng.normal(0, 1.5, 12)) + (ys - ymid) * tip_r
    jt = np.interp(xs, np.linspace(xs[0], xs[-1], 40), rng.normal(0, 0.8, 40))
    jb = np.interp(xs, np.linspace(xs[0], xs[-1], 40), rng.normal(0, 0.8, 40))
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    inside = ((xx >= x0 + jl[:, None]) & (xx <= x1 + jr[:, None]) &
              (yy >= y0 + jt[None, :]) & (yy <= y1 + jb[None, :]))
    m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] = inside
    # a real marker leaves horizontal streaks and a slightly denser start and end
    from scipy.ndimage import gaussian_filter
    streak = gaussian_filter(rng.normal(0, 1, (len(ys), len(xs))), (1.6, 70))
    streak = 0.90 + 0.10 * np.tanh(streak / (streak.std() + 1e-6) * 0.8)
    ends = 1 + 0.05 * (np.exp(-((xs - x0) / 30.0) ** 2) + np.exp(-((xs - x1) / 30.0) ** 2))[None, :]
    m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] *= np.clip(streak * ends, 0, 1)
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))).astype(np.float32) / 255


def render(base, lines, seed, keep=None):
    """keep = how many words to print (None = all). Bars and word positions never move, so the
    versions line up exactly for word-by-word reveals in edits."""
    probe = ImageFont.truetype(FONT, 1000)
    cb = probe.getbbox("H")
    widest = max(probe.getlength(l) + TRACK * 1000 * len(l) for l in lines) * SQUEEZE / 1000
    size = CAP * 1000 / (cb[3] - cb[1])
    scale = min(1.0, (S * 0.84 - 2 * BAR_PAD_X) / (widest * size))  # long lines: shrink to fit
    size *= scale
    bar_h = int(BAR_H * scale)
    gap = int(LINE_GAP * scale)
    fnt = ImageFont.truetype(FONT, int(size * 2))  # draw at 2x, shrink: smooth exact edges
    capb = fnt.getbbox("H")
    total = len(lines) * bar_h + (len(lines) - 1) * gap
    top = (S - total) // 2
    a = base.copy()
    ink_mask = Image.new("L", (S * 2, S * 2), 0)
    hl = np.zeros((S, S), np.float32)
    words_before = 0
    for i, line in enumerate(lines):
        y_bar = top + i * (bar_h + gap)
        tw = fnt.getlength(line) + TRACK * fnt.size * len(line)
        li = Image.new("L", (int(tw) + 40, int(size * 3)), 0)
        base_y = int(size * 2)
        lp = li.copy()  # only the words kept; same positions as the full line
        dl, dp, xx, w = ImageDraw.Draw(li), ImageDraw.Draw(lp), 20.0, words_before
        wx = {}  # word number -> [left, right] in the 2x line image
        for j, ch in enumerate(line):
            if ch != " " and (j == 0 or line[j - 1] == " "):
                w += 1
            dl.text((xx, base_y), ch, font=fnt, fill=255, anchor="ls")
            if keep is None or w <= keep:
                dp.text((xx, base_y), ch, font=fnt, fill=255, anchor="ls")
            if ch != " ":
                e = wx.setdefault(w, [xx, xx])
                e[1] = xx + fnt.getlength(ch)
            xx += fnt.getlength(ch) + TRACK * fnt.size
        words_before = w
        li = li.resize((int(li.width * SQUEEZE), li.height), Image.LANCZOS)
        bb = li.getbbox()
        li = lp.resize((int(lp.width * SQUEEZE), lp.height), Image.LANCZOS)
        tw2 = bb[2] - bb[0]
        x = int((S * 2 - tw2) / 2 - bb[0])
        # cap height centred in the bar (descenders hang lower, like the photos)
        y = int((y_bar + bar_h / 2) * 2 + (capb[3] - capb[1]) / 2 - base_y)
        ink_mask.paste(255, (x, y), li)
        bx0 = int((S * 2 - tw2) / 4 - BAR_PAD_X * scale)
        bx1 = int((S * 2 + tw2) / 4 + BAR_PAD_X * scale)
        bar = rough_rect(S, S, bx0, y_bar, bx1, y_bar + bar_h, seed * 10 + i)
        kept = [k for k in wx if keep is None or k <= keep]
        if not kept:
            bar[:] = 0  # every word of this line gone: its highlight goes too
        elif len(kept) < len(wx):
            # the highlight under removed words goes with them: cut the same stroke in the gap after the last
            # kept word (uneven edge like a marker end), so what stays is pixel-identical to the full version
            last = max(kept)
            cut = (x + (wx[last][1] + wx[last + 1][0]) / 2 * SQUEEZE) / 2
            rng = np.random.default_rng(seed * 100 + i * 10 + last)
            ys = np.arange(S)
            edge = cut + np.interp(ys, np.linspace(0, S, 300), rng.normal(0, 1.2, 300)) + (ys - y_bar - bar_h / 2) * np.tan(np.radians(rng.uniform(-3, 3)))
            xs = np.arange(S)[None, :]
            cutb = bar * np.clip(edge[:, None] - xs + 0.5, 0, 1)
            soft = np.asarray(Image.fromarray((cutb * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255
            bar = np.where(xs < cut - 12, bar, soft)  # only the cut edge changes
        hl = np.maximum(hl, bar)
    ink_mask = ink_mask.filter(ImageFilter.MinFilter(3))  # the photos' print is a little lighter than the font
    # highlighter: tint the paper itself so its grain shows through
    a = a * (1 - hl[..., None]) + (a * HIGHLIGHT) * hl[..., None]
    ink = np.asarray(ink_mask.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.85))).astype(np.float32) / 255
    lum = base.mean(axis=2)
    fib = lum - np.asarray(Image.fromarray(lum.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32)
    dens = np.clip(0.95 + fib / 160, 0.82, 1.0)
    al = (ink * dens)[..., None]
    a = a * (1 - al) + INK * al
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def photo(img, seed):
    """Make it look like a phone photo of the page: straight (no tilt), uneven light, soft edges, sensor noise."""
    from scipy.ndimage import gaussian_filter
    rng = np.random.default_rng(seed + 100)
    # No tilt / perspective: the user wants the text perfectly straight (Dec 2026, "some are slanted").
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:S, 0:S] / S - 0.5
    d = rng.normal(0, 1, 2); d /= np.linalg.norm(d)
    r2 = (xx ** 2 + yy ** 2) / 0.5
    light = 1 + 0.045 * (xx * d[0] + yy * d[1]) * 2 - 0.09 * r2 ** 1.3
    a *= light[..., None]
    # focus falls off toward the corners (phone lens, close-up)
    soft = np.stack([gaussian_filter(a[..., k], 3.2) for k in range(3)], -1)
    w = np.clip((np.sqrt(r2) - 0.45) / 0.55, 0, 1)[..., None] ** 1.4
    a = a * (1 - w) + soft * w
    noise = gaussian_filter(rng.normal(0, 2.2, (S, S)), 0.6)[..., None]
    a = a + noise
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=35, threshold=1))


def main():
    blank, out_dir, quotes = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    bases = [paper(b) for b in blank.split(",")]  # several pages: used in turn, so every photo looks different
    for k, q in enumerate(quotes, 1):
        lines = [l.strip() for l in q.split("|")]
        slug = re.sub(r"[^a-z0-9]+", "_", " ".join(lines).lower()).strip("_")[:40]
        n = len(" ".join(lines).split())
        # LF_STEPS=1: a folder per quote: 00_full, 01_minus1 (last word + its highlight gone) ... down to a blank page
        steps = os.environ.get("LF_STEPS") == "1"
        start = int(os.environ.get("LF_START", "1"))
        if steps:
            os.makedirs(os.path.join(out_dir, f"{k + start - 1:03d}_{slug}"), exist_ok=True)
        for keep in (range(n, -1, -1) if steps else [n]):
            g = k + start - 1  # global number: every quote gets its own page, light and highlighter seed
            img = photo(render(bases[(g - 1) % len(bases)], lines, g, None if keep == n else keep), g)
            if steps:
                name = "00_full.jpg" if keep == n else f"{n - keep:02d}_minus{n - keep}.jpg"
                dst = os.path.join(out_dir, f"{k + start - 1:03d}_{slug}", name)
            else:
                dst = os.path.join(out_dir, f"{k:02d}_{slug}.jpg")
            img.save(dst, quality=97, subsampling=0)
            print(dst, flush=True)


if __name__ == "__main__":
    main()
