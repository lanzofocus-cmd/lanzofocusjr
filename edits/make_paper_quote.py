"""Highlighted quote on a real book page (the user's "Start scared." style), square, very high resolution.

Usage: python3 edits/make_paper_quote.py BLANK_PAPER.png OUT_DIR "Line one|line two" ["Another quote" ...]
  One quote per argument, "|" splits lines (one highlighter bar per line). Writes OUT_DIR/NN_<slug>.jpg, 2160x2160.
BLANK_PAPER: a square photo of the empty page (edits/papers/highlight_blank.png, made from the user's own
"Start scared." photo with the text painted out). Text is drawn natively at full size (TeX Gyre Schola Bold ~
Century Schoolbook, as in the user's photos), the highlighter keeps the paper grain, ink gets a letterpress texture.
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2160
FONT = "/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyreschola-bold.otf"
SIZE = 168            # matches the user's photos (bar ~ 9 % of the page height)
BAR_PAD_X, BAR_PAD_Y = 46, 30
LINE_GAP = 14         # gap between stacked bars
HIGHLIGHT = np.array([0.917, 0.945, 0.035])  # highlighter = paper x this (measured on the user's photo)
INK = np.array([12.0, 8.0, 3.0])


def paper(path):
    p = Image.open(path).convert("RGB").resize((S, S), Image.LANCZOS)
    p = p.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=0))
    a = np.asarray(p).astype(np.float32)
    rng = np.random.default_rng(7)
    grain = np.asarray(Image.fromarray(rng.normal(128, 40, (S, S)).clip(0, 255).astype(np.uint8))
                       .filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32)[..., None] - 128
    return a + grain * 0.06


def rough_rect(w, h, x0, y0, x1, y1, seed):
    """Highlighter stroke: a rectangle with slightly uneven edges."""
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), np.float32)
    ys = np.arange(y0 - 8, y1 + 8)
    xs = np.arange(x0 - 8, x1 + 8)
    jl = np.interp(ys, np.linspace(ys[0], ys[-1], 12), rng.normal(0, 2.2, 12))
    jr = np.interp(ys, np.linspace(ys[0], ys[-1], 12), rng.normal(0, 2.2, 12))
    jt = np.interp(xs, np.linspace(xs[0], xs[-1], 40), rng.normal(0, 1.6, 40))
    jb = np.interp(xs, np.linspace(xs[0], xs[-1], 40), rng.normal(0, 1.6, 40))
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    inside = ((xx >= x0 + jl[:, None]) & (xx <= x1 + jr[:, None]) &
              (yy >= y0 + jt[None, :]) & (yy <= y1 + jb[None, :]))
    m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] = inside
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))).astype(np.float32) / 255


def render(base, lines, seed):
    font = ImageFont.truetype(FONT, SIZE * 2)  # draw text at 2x and shrink: smooth, exact edges
    widths = [font.getbbox(l)[2] - font.getbbox(l)[0] for l in lines]
    asc, desc = font.getmetrics()
    cap = font.getbbox("H")
    cap_top, cap_h = cap[1], cap[3] - cap[1]
    scale = min(1.0, (S * 0.80) / (max(widths) / 2 + 2 * BAR_PAD_X))  # long lines: shrink to fit
    bar_h = int((cap_h / 2 * scale) + 2 * BAR_PAD_Y * scale + 0.30 * cap_h / 2 * scale)
    total = len(lines) * bar_h + (len(lines) - 1) * LINE_GAP
    top = (S - total) // 2
    a = base.copy()
    ink_mask = Image.new("L", (S * 2, S * 2), 0)
    d = ImageDraw.Draw(ink_mask)
    fnt = ImageFont.truetype(FONT, int(SIZE * 2 * scale))
    hl = np.zeros((S, S), np.float32)
    for i, line in enumerate(lines):
        bb = fnt.getbbox(line)
        tw = bb[2] - bb[0]
        y_bar = top + i * (bar_h + LINE_GAP)
        x_text = (S * 2 - tw) // 2 - bb[0]
        capb = fnt.getbbox("H")
        # cap-height centred in the bar, descenders hang a little lower (like the photos)
        y_text = (y_bar + bar_h / 2) * 2 - (capb[1] + (capb[3] - capb[1]) / 2) - 0.04 * (capb[3] - capb[1])
        d.text((x_text, y_text), line, font=fnt, fill=255)
        bx0 = (S * 2 - tw) // 4 - int(BAR_PAD_X * scale)
        bx1 = (S * 2 + tw) // 4 + int(BAR_PAD_X * scale)
        hl = np.maximum(hl, rough_rect(S, S, bx0, y_bar, bx1, y_bar + bar_h, seed * 10 + i))
    # highlighter: tint the paper itself so its grain shows through
    a = a * (1 - hl[..., None]) + (a * HIGHLIGHT) * hl[..., None]
    ink = np.asarray(ink_mask.resize((S, S), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.55))).astype(np.float32) / 255
    # letterpress: ink density follows the paper fibres a little
    lum = base.mean(axis=2)
    fib = (lum - np.asarray(Image.fromarray(lum.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32))
    dens = np.clip(0.95 + fib / 160, 0.82, 1.0)
    al = (ink * dens)[..., None]
    a = a * (1 - al) + INK * al
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def main():
    blank, out_dir, quotes = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    base = paper(blank)
    for k, q in enumerate(quotes, 1):
        lines = [l.strip() for l in q.split("|")]
        img = render(base, lines, k)
        slug = re.sub(r"[^a-z0-9]+", "_", " ".join(lines).lower()).strip("_")[:40]
        dst = os.path.join(out_dir, f"{k:02d}_{slug}.jpg")
        img.save(dst, quality=97, subsampling=0)
        print(dst, flush=True)


if __name__ == "__main__":
    main()
