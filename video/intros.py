"""Attention-grabbing intros for song edits (first ~1.5 s, before the lyrics take over).

INTRO = "sparkle" | "scribble" in edit.py (the user only wants these two; others were removed on request).
The intro runs from 0 until the first lyric (or INTRO_DUR seconds). Use PREROLL to give it room before the vocals.

  sparkle     4-point sparkle grows and spins until it fills the frame (purple reference)
  scribble    hand-drawn skull, constantly re-scribbled, zooms from tiny until it engulfs the screen (skull reference)
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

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


# ------------------------------------------------------------------ biting skull (skull reference)
_SKULL = []


def _in_cranium(x, y):
    head = (x / 150) ** 2 + ((y + 50) / 145) ** 2 < 1 or (abs(x) < 108 and 20 < y < 88)
    eye = (abs(x) - 60) ** 2 + (y + 35) ** 2 < 47 ** 2
    nose = 12 < y < 62 and abs(x) < (y - 12) * 0.42
    return head and not eye and not nose


def _in_jaw(x, y):  # lower jaw band, origin at the lower gum line
    return abs(x) < 112 and 0 < y < 40 + 34 * (1 - (x / 112) ** 2)


def skull_sets(n_sets=4):
    """Boiled versions of the skull: claw-like near-vertical scratches, split into cranium / teeth / jaw."""
    if _SKULL:
        return _SKULL
    for k in range(n_sets):
        rng = random.Random(100 + k)
        def scratches(test, box, n):
            out = []
            while len(out) < n:
                x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
                if test(x, y):
                    a = math.pi / 2 + rng.gauss(0, 0.22)
                    ln = rng.uniform(24, 62)
                    dx, dy = math.cos(a) * ln / 2, math.sin(a) * ln / 2
                    out.append((x - dx, y - dy, x + dx, y + dy))
            return out
        cran = scratches(_in_cranium, (-155, -200, 155, 90), 820)
        jaw = scratches(_in_jaw, (-115, 0, 115, 76), 330)
        up = [(x + rng.uniform(-3, 3), rng.uniform(-2, 4), rng.uniform(-3, 3), rng.uniform(0.85, 1.15))
              for x in np.arange(-96, 97, 12) for _ in range(3)]
        lo = [(x + rng.uniform(-3, 3), rng.uniform(-4, 2), rng.uniform(-3, 3), rng.uniform(0.85, 1.15))
              for x in np.arange(-90, 91, 12) for _ in range(3)]
        _SKULL.append((cran, jaw, up, lo))
    return _SKULL


def skull_bite(T, d):
    """Scratchy glowing skull grows, the jaw drops open with long teeth, then the camera dives into the mouth."""
    p = T / d
    cran, jaw, up, lo = skull_sets()[int(T * 12) % 4]  # re-scribble 12x a second
    o = ease_out((p - 0.45) / 0.3)                    # jaw opening 0..1
    gap = 300 * o                                     # how far the lower jaw drops
    jw = 1 + 0.35 * o                                 # and widens
    tooth = 18 + 26 * o                               # teeth grow as it opens
    s = 0.08 + 1.55 * ease_out(min(1, p / 0.55))      # growing in
    dive = max(0.0, (p - 0.7) / 0.3)
    s *= math.exp(3.0 * dive ** 1.6)                  # dive into the mouth (~x20)
    mouth_y = 88 + gap * 0.5
    cy = 10 + (mouth_y - 10) * ease_out((p - 0.55) / 0.3)
    jx = 3 * math.sin(T * 41)

    def P(x, y):
        return W / 2 + (x * 1.0) * s + jx, H / 2 + (y - cy) * s

    lines = []
    for x0, y0, x1, y1 in cran:
        lines.append(P(x0, y0) + P(x1, y1))
    def drop(x):  # the jaw drops most in the middle, stays hinged at the sides: a round, U-shaped mouth
        return gap * math.sqrt(max(0.0, 1 - (x / 118) ** 2)) ** 0.7
    for x0, y0, x1, y1 in jaw:
        lines.append(P(x0 * jw, y0 + 88 + drop(x0)) + P(x1 * jw, y1 + 88 + drop(x0)))
    if o > 0.02:  # cheeks: scratches joining skull and jaw down the sides of the open mouth
        rr = random.Random(int(T * 12))
        for _ in range(int(70 * o)):
            side = rr.choice([-1, 1])
            x = side * rr.uniform(98, 128)
            y = 88 + rr.uniform(-10, drop(abs(x) * 0.8) + 40)
            ln = rr.uniform(26, 60)
            lines.append(P(x * (1 + 0.15 * o), y - ln / 2) + P(x * (1 + 0.15 * o) + rr.uniform(-6, 6), y + ln / 2))
    for x, y, dx, f in up:  # upper teeth hang down from the gum line
        lines.append(P(x, 86 + y) + P(x + dx, 86 + tooth * f))
    for x, y, dx, f in lo:  # lower teeth point up from the jaw
        lines.append(P(x * jw, 90 + drop(x) + y) + P(x * jw + dx, 90 + drop(x) - tooth * f))
    mask = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(mask)
    wdt = max(2, int(3.4 * s ** 0.8))
    for a, b, c, e in lines:
        if max(a, c) < -60 or min(a, c) > W + 60 or max(b, e) < -60 or min(b, e) > H + 60:
            continue
        dr.line([(a, b), (c, e)], fill=255, width=wdt)
    glow = mask.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    im = Image.new("RGBA", (W, H), BURG + (255,))
    im.paste(Image.new("RGBA", (W, H), CREAM + (255,)), (0, 0), glow.point(lambda v: min(255, int(v * 0.9))))
    im.paste(Image.new("RGBA", (W, H), CREAM + (255,)), (0, 0), mask)
    return im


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
        return skull_bite(T, d), BURG
    raise ValueError(f"unknown intro {name!r}: use one of {NAMES}")


NAMES = ["sparkle", "scribble"]
