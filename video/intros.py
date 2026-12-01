"""Attention-grabbing intros for song edits (first ~1.5 s, before the lyrics take over).

INTRO = "sparkle" | "scribble" in edit.py (the user only wants these two; others were removed on request).
The intro runs from 0 until the first lyric (or INTRO_DUR seconds). Use PREROLL to give it room before the vocals.

  sparkle     4-point sparkle grows and spins until it fills the frame (purple reference)
  scribble    hand-drawn skull, constantly re-scribbled, zooms from tiny until it engulfs the screen (skull reference)
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw

W, H = 1920, 1080
BURG = (0x4B, 0x0D, 0x0D)
CREAM = (0xF5, 0xDC, 0xAB)


def ease_in(x):
    x = max(0.0, min(1.0, x))
    return x ** 2.6


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def star_pts(cx, cy, r, rot=0.0, inner=0.45, n=5):
    pts = []
    for i in range(n * 2):
        a = rot - math.pi / 2 + i * math.pi / n
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def sparkle_pts(cx, cy, r, rot=0.0, n=48):
    """4-point sparkle with concave sides (astroid-like)."""
    pts = []
    for i in range(n * 4):
        t = i / (n * 4) * 2 * math.pi
        x, y = math.cos(t) ** 3, math.sin(t) ** 3
        xr = x * math.cos(rot) - y * math.sin(rot)
        yr = x * math.sin(rot) + y * math.cos(rot)
        pts.append((cx + r * xr, cy + r * yr))
    return pts


# ------------------------------------------------------------------ scribble motifs
_MOTIF = {}


def motif_mask(name, S=600):
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    if name == "skull":
        d.ellipse([140, 70, 460, 390], fill=255)
        d.rounded_rectangle([205, 300, 395, 480], 40, fill=255)
        d.ellipse([190, 215, 285, 310], fill=0)
        d.ellipse([315, 215, 410, 310], fill=0)
        d.polygon([(300, 315), (275, 370), (325, 370)], fill=0)
        for x in range(232, 380, 34):
            d.line([(x, 410), (x, 482)], fill=0, width=9)
        d.line([(215, 405), (385, 405)], fill=0, width=8)
    elif name == "heart":
        d.ellipse([110, 120, 310, 320], fill=255)
        d.ellipse([290, 120, 490, 320], fill=255)
        d.polygon([(118, 260), (482, 260), (300, 500)], fill=255)
    elif name == "eye":
        top = [(80 + i * 4.4, 300 - 150 * math.sin(math.pi * i / 100)) for i in range(101)]
        bot = [(520 - i * 4.4, 300 + 150 * math.sin(math.pi * i / 100)) for i in range(101)]
        d.polygon(top + bot, fill=255)
        d.ellipse([215, 215, 385, 385], fill=0)
        d.ellipse([240, 240, 360, 360], fill=255)
        d.ellipse([272, 272, 328, 328], fill=0)
    elif name == "lips":
        up = [(90 + i * 4.2, 300 - 110 * abs(math.sin(math.pi * i / 50)) ** 0.8 - 10) for i in range(101)]
        lo = [(510 - i * 4.2, 300 + 140 * math.sin(math.pi * i / 100)) for i in range(101)]
        d.polygon(up + lo, fill=255)
        d.line([(100, 300), (500, 300)], fill=0, width=10)
    elif name == "moon":
        d.ellipse([110, 90, 490, 470], fill=255)
        d.ellipse([210, 50, 560, 400], fill=0)
    else:  # star
        d.polygon(star_pts(300, 315, 250, 0, 0.42), fill=255)
    return np.asarray(im) > 0


def motif_strokes(name, sets=4, n=1700, S=600):
    """Several boiled versions of the hatching: short jittery strokes inside the mask plus a scratchy outline."""
    if name in _MOTIF:
        return _MOTIF[name]
    m = motif_mask(name, S)
    ys, xs = np.nonzero(m)
    edge = m & ~(np.roll(m, 3, 0) & np.roll(m, -3, 0) & np.roll(m, 3, 1) & np.roll(m, -3, 1))
    ey, ex = np.nonzero(edge)
    out = []
    for k in range(sets):
        rng = random.Random(k * 31 + len(name))
        st = []
        for _ in range(n):
            i = rng.randrange(len(xs))
            ang = rng.choice([0.9, 1.05, 2.3]) + rng.uniform(-0.35, 0.35)
            ln = rng.uniform(10, 30)
            dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
            st.append((xs[i] - dx - S / 2, ys[i] - dy - S / 2, xs[i] + dx - S / 2, ys[i] + dy - S / 2))
        for _ in range(n // 3):
            i = rng.randrange(len(ex))
            ang = rng.uniform(0, math.pi)
            ln = rng.uniform(8, 22)
            dx, dy = math.cos(ang) * ln / 2, math.sin(ang) * ln / 2
            st.append((ex[i] - dx - S / 2, ey[i] - dy - S / 2, ex[i] + dx - S / 2, ey[i] + dy - S / 2))
        out.append(st)
    _MOTIF[name] = out
    return out


# ------------------------------------------------------------------ intros
def frame(name, T, d, mod, font_fn, beats):
    """Full RGBA frame for intro `name` at time T (0..d). Returns (image, fg colour)."""
    p = T / d
    title = getattr(mod, "TITLE", "").upper().split() or ["LISTEN"]
    if name == "sparkle":
        im = Image.new("RGBA", (W, H), BURG + (255,))
        r = 10 + 2900 * ease_in(p)
        ImageDraw.Draw(im).polygon(sparkle_pts(W / 2, H / 2, r, rot=p * 1.6), fill=CREAM + (255,))
        return im, BURG
    if name == "scribble":
        im = Image.new("RGBA", (W, H), BURG + (255,))
        sets = motif_strokes("skull")
        st = sets[int(T * 15) % len(sets)]  # re-scribble 15x a second
        s = 0.12 + 9.0 * ease_in(p)  # tiny -> engulfs the frame
        jx = 4 * math.sin(T * 37)
        dr = ImageDraw.Draw(im)
        wdt = max(2, int(2.4 * s ** 0.85))
        for x0, y0, x1, y1 in st:
            a, b, c, e = W / 2 + x0 * s + jx, H / 2 + y0 * s, W / 2 + x1 * s + jx, H / 2 + y1 * s
            if max(a, c) < -50 or min(a, c) > W + 50 or max(b, e) < -50 or min(b, e) > H + 50:
                continue
            dr.line([(a, b), (c, e)], fill=CREAM + (235,), width=wdt)
        if p > 0.93:  # last frames: the lines have swallowed the screen
            im = Image.blend(im, Image.new("RGBA", (W, H), CREAM + (255,)), (p - 0.93) / 0.07)
        return im, BURG
    raise ValueError(f"unknown intro {name!r}: use one of {NAMES}")


NAMES = ["sparkle", "scribble"]
