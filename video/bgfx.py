"""Lyric-driven background animations for song edits (BGFX in edit.py).

BGFX = [(song_t0, song_t1, "kind", {options}), ...]   times in song time (converted to output time by typo.py)
Kinds: snow, eye, ripples, clock, stars, gift, envelope, heartbreak, hearts.
Everything is drawn as soft glowing line art in the text colour at low opacity, behind the words, on a half-size
canvas (anti-aliased by the upscale) and follows the beat a little. Each motif has its own timeline u = 0..1 over its
window, so the picture illustrates the line (an eye that blinks over "catch my eye", a gift that gets wrapped and
sent over "wrapped it up and sent it", a heart that cracks over "fool").
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
HW, HH = W // 2, H // 2


def _c(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _e(x):  # ease out cubic
    x = _c(x)
    return 1 - (1 - x) ** 3


def _io(x):  # smoothstep
    x = _c(x)
    return x * x * (3 - 2 * x)


class Pen:
    def __init__(self, col, alpha, scale=1.0):
        self.S = scale
        self.im = Image.new("RGBA", (HW, HH), col + (0,))
        self.d = ImageDraw.Draw(self.im)
        self.col = col
        self.a = alpha

    def _fill(self, a=1.0):
        return self.col + (int(255 * _c(self.a * a)),)

    def _t(self, x, y):
        return ((960 + (x - 960) * self.S) * 0.5, (540 + (y - 540) * self.S) * 0.5)

    def line(self, pts, w=10, a=1.0, closed=False):
        p = [self._t(x, y) for x, y in pts]
        if closed:
            p = p + [p[0]]
        self.d.line(p, fill=self._fill(a), width=max(1, int(w * 0.5 * (1 + (self.S - 1) * 0.6))), joint="curve")

    def poly(self, pts, a=1.0):
        self.d.polygon([self._t(x, y) for x, y in pts], fill=self._fill(a))

    def circle(self, cx, cy, r, w=10, a=1.0, fill=False):
        x0, y0 = self._t(cx, cy)
        r = r * 0.5 * self.S
        box = [x0 - r, y0 - r, x0 + r, y0 + r]
        if fill:
            self.d.ellipse(box, fill=self._fill(a))
        else:
            self.d.ellipse(box, outline=self._fill(a), width=max(1, int(w * 0.5 * (1 + (self.S - 1) * 0.6))))


def heart_pts(cx, cy, s, n=80):
    out = []
    for i in range(n + 1):
        t = i / n * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        out.append((cx + x * s, cy + y * s))
    return out


def sparkle_pts(cx, cy, r, rot=0.0, n=24):
    pts = []
    for i in range(n * 4):
        t = i / (n * 4) * 2 * math.pi
        x, y = math.cos(t) ** 3, math.sin(t) ** 3
        pts.append((cx + r * (x * math.cos(rot) - y * math.sin(rot)), cy + r * (x * math.sin(rot) + y * math.cos(rot))))
    return pts


_rng = np.random.default_rng(11)
SNOW = [(_rng.uniform(0, W), _rng.uniform(0, H), _rng.uniform(55, 190), _rng.uniform(3, 12), _rng.uniform(10, 45),
         _rng.uniform(0, 6.3)) for _ in range(80)]
STARS = [(_rng.uniform(160, W - 160), _rng.uniform(120, H - 160), _rng.uniform(22, 62), _rng.uniform(0, 6.3),
          _rng.uniform(1.5, 3.5)) for _ in range(22)]
HEARTS = [(_rng.uniform(200, W - 200), _rng.uniform(0, 1), _rng.uniform(0.7, 1.6), _rng.uniform(5, 14),
           _rng.uniform(0, 6.3)) for _ in range(9)]


def m_snow(p, tt, u, kick, o):
    for x0, y0, vy, sz, amp, ph in SNOW:
        x = x0 + math.sin(tt * 0.8 + ph) * amp
        y = (y0 + vy * tt) % (H + 60) - 30
        if sz < 7:
            p.circle(x, y, sz * 0.55, fill=True, a=0.9)
        else:
            r = sz * 1.5
            for k in range(3):
                an = k * math.pi / 3 + tt * 0.3 + ph
                p.line([(x - r * math.cos(an), y - r * math.sin(an)), (x + r * math.cos(an), y + r * math.sin(an))], w=4, a=0.9)


def m_eye(p, tt, u, kick, o):
    cx, cy = 960, 520
    grow = _e(tt / 0.5)
    Wd = 760 * grow * (1 + 0.03 * kick)
    blink = max(0.0, 1 - abs(((tt + 0.6) % 2.4) - 2.2) / 0.1)
    k = 0.36 * (1 - 0.92 * _c(blink))
    up = [(cx + x * Wd / 2, cy - k * (1 - x * x) ** 0.9 * Wd / 2 * 0.85) for x in np.linspace(-1, 1, 60)]
    lo = [(cx + x * Wd / 2, cy + k * (1 - x * x) ** 0.9 * Wd / 2 * 0.85) for x in np.linspace(-1, 1, 60)]
    p.line(up, w=14)
    p.line(lo, w=14)
    look = math.sin(tt * 1.6) * 0.5 + math.sin(tt * 0.7 + 1) * 0.2
    ix = cx + look * Wd * 0.2
    r = 105 * grow * (1 - 0.7 * _c(blink))
    if r > 6:
        p.circle(ix, cy, r, w=12)
        p.circle(ix, cy, r * 0.45, fill=True, a=1.0)
        p.circle(ix - r * 0.3, cy - r * 0.3, r * 0.14, fill=True, a=0.5)
    for i in range(9):  # lashes
        a = -math.pi * (0.12 + 0.76 * i / 8)
        x1, y1 = cx + math.cos(a) * Wd * 0.42 * 1.0, cy + math.sin(a) * Wd * 0.2
        p.line([(x1, y1 - 6), (x1 + math.cos(a) * 40, y1 + math.sin(a) * 60 - 6)], w=8, a=0.7 * grow)


def m_ripples(p, tt, u, kick, o):
    cx, cy = o.get("cx", 960), o.get("cy", 520)
    for j in range(5):
        ph = (tt * 0.42 + j * 0.2) % 1.0
        p.circle(cx, cy, 40 + ph * 980, w=9, a=(1 - ph) ** 1.3)
    p.circle(cx, cy, 24 + 8 * kick * 3, fill=True, a=0.8)


def m_clock(p, tt, u, kick, o):
    cx, cy, R = 960, 520, 300 * _e(tt / 0.5) * (1 + 0.02 * kick)
    p.circle(cx, cy, R, w=14)
    for i in range(12):
        a = i / 12 * 2 * math.pi
        r0 = R * (0.84 if i % 3 else 0.76)
        p.line([(cx + math.sin(a) * r0, cy - math.cos(a) * r0), (cx + math.sin(a) * R * 0.94, cy - math.cos(a) * R * 0.94)], w=10)
    ang_m = tt * 2.4
    ang_h = tt * 0.2
    p.line([(cx, cy), (cx + math.sin(ang_m) * R * 0.82, cy - math.cos(ang_m) * R * 0.82)], w=12)
    p.line([(cx, cy), (cx + math.sin(ang_h) * R * 0.52, cy - math.cos(ang_h) * R * 0.52)], w=16)
    p.circle(cx, cy, 16, fill=True)


def m_stars(p, tt, u, kick, o):
    for x, y, r, ph, sp in STARS:
        tw = 0.5 + 0.5 * math.sin(tt * sp + ph)
        rr = r * (0.25 + 0.95 * tw) * _e(tt / 0.4)
        if rr > 3:
            p.poly(sparkle_pts(x, y, rr, rot=0.2 * math.sin(tt + ph)), a=0.4 + 0.6 * tw)


def m_gift(p, tt, u, kick, o):
    wrap = _io((u - 0.05) / 0.38)       # ribbons wrap the box
    bow = _e((u - 0.40) / 0.12)
    send = _io((u - 0.58) / 0.38)       # then it is sent off
    ox = 640 * send * send + 0
    oy = -420 * send - 40 * math.sin(tt * 3) * (1 - send)
    rot = 0.0
    fade = 1 - _c((u - 0.88) / 0.1)
    s = 1.0 + 0.03 * kick
    cx, cy = 960 + ox, 600 + oy
    bw, bh = 440 * s, 300 * s

    def pt(x, y):
        return (cx + x * s, cy + y * s)

    pa = p.a
    p.a = pa * fade
    p.line([pt(-220, -80), pt(220, -80), pt(220, 220), pt(-220, 220)], w=14, closed=True)          # box
    p.line([pt(-250, -170), pt(250, -170), pt(250, -80), pt(-250, -80)], w=14, closed=True)         # lid
    vx = 30
    n = int(40 * wrap) + 1
    p.line([pt(-vx, 220 - 390 * wrap), pt(-vx, 220)], w=12)
    p.line([pt(vx, 220 - 390 * wrap), pt(vx, 220)], w=12)
    p.line([pt(-220, 70), pt(-220 + 440 * wrap, 70)], w=12)
    p.line([pt(-220, 130), pt(-220 + 440 * wrap, 130)], w=12)
    if bow > 0:
        for sg in (-1, 1):
            loop = [pt(sg * (10 + 120 * math.sin(t) * bow), -170 - 120 * math.sin(t) * math.cos(t * 0.5) * bow - 20 * (1 - bow))
                    for t in np.linspace(0, math.pi, 30)]
            p.line(loop, w=12)
        p.circle(cx, cy - 170 * s, 22 * bow, fill=True)
    p.a = pa


def m_envelope(p, tt, u, kick, o):
    arrive = _e(u / 0.22)
    cx, cy = 960 - (1 - arrive) * 1300, 600
    s = 1.0 + 0.02 * kick
    def pt(x, y):
        return (cx + x * s, cy + y * s)
    p.line([pt(-320, -200), pt(320, -200), pt(320, 200), pt(-320, 200)], w=14, closed=True)
    open_ = _io((u - 0.25) / 0.2)
    ty = -200 - open_ * 0
    tip = -200 + 230 * (1 - open_) - 40 * open_
    flap = [pt(-320, -200), pt(0, tip), pt(320, -200)]
    p.line(flap, w=14)
    p.line([pt(-320, 200), pt(-30, -10)], w=10, a=0.7)
    p.line([pt(320, 200), pt(30, -10)], w=10, a=0.7)
    if u > 0.3:  # the note rises out with a heart
        rise = _e((u - 0.3) / 0.35)
        hy = cy - 120 - rise * 330
        p.line(heart_pts(cx, hy, 9.5 * (0.6 + 0.4 * rise) * (1 + 0.06 * math.sin(tt * 7)) , 70), w=14)
        for i in range(7):
            ph = (tt * 0.5 + i * 0.37) % 1.0
            hx = cx + math.sin(i * 2.1 + tt) * 380
            p.line(heart_pts(hx, cy - 100 - ph * 700, 2.6 + (i % 3), 40), w=7, a=(1 - ph))


def m_heartbreak(p, tt, u, kick, o):
    cx, cy, s = 960, 520, 19.0 * _e(tt / 0.4) * (1 + 0.02 * kick)
    pts = heart_pts(0, 0, s, 140)
    crack = _e((u - 0.1) / 0.25)
    sep = _io((u - 0.38) / 0.5) * 140
    drop = _io((u - 0.5) / 0.5) * 70
    zz = [(0, -8 * s)]
    for i in range(1, 9):
        zz.append(((-1) ** i * 26, -8 * s + i * (17.5 * s / 8) * 0.95))
    zz.append((0, 8.5 * s))
    nz = max(2, int(len(zz) * crack))
    left = [q for q in pts if q[0] <= 0.1]
    right = [q for q in pts if q[0] >= -0.1]
    if crack < 1 and sep < 1:
        p.line([(cx + x, cy + y) for x, y in pts], w=14)
        p.line([(cx + x, cy + y) for x, y in zz[:nz]], w=12)
    else:
        p.line([(cx - sep + x, cy + drop + y) for x, y in left], w=14)
        p.line([(cx + sep + x, cy + drop * 0.6 + y) for x, y in right], w=14)
        p.line([(cx - sep + x, cy + drop + y) for x, y in zz], w=12)
        p.line([(cx + sep + x, cy + drop * 0.6 + y) for x, y in zz], w=12)


def m_hearts(p, tt, u, kick, o):
    for x, off, sc, sp, ph in HEARTS:
        y = H + 80 - ((off * 1000 + tt * 60 * sc) % (H + 200))
        p.line(heart_pts(x + math.sin(tt + ph) * 40, y, sp * sc * 0.55, 50), w=8)


KINDS = {"snow": m_snow, "eye": m_eye, "ripples": m_ripples, "clock": m_clock, "stars": m_stars, "gift": m_gift,
         "envelope": m_envelope, "heartbreak": m_heartbreak, "hearts": m_hearts}


def draw(T, windows, fg, kick=0.0):
    """RGBA full-size layer with every motif active at output time T (or None)."""
    active = [w for w in windows if w[0] <= T < w[1]]
    if not active:
        return None
    base = Image.new("RGBA", (HW, HH), fg + (0,))
    for t0, t1, kind, o in active:
        tt, dur = T - t0, t1 - t0
        edge = min(_c(tt / 0.35), _c((t1 - T) / 0.35))
        sc = o.get("scale", {"snow": 1.0, "ripples": 1.0, "stars": 1.0}.get(kind, 1.5))
        p = Pen(fg, o.get("alpha", 0.36) * edge, sc)
        KINDS[kind](p, tt, tt / dur, kick, o)
        base.alpha_composite(p.im)
    glow = base.filter(ImageFilter.GaussianBlur(5))
    glow.putalpha(glow.getchannel("A").point(lambda v: int(v * 0.6)))
    base.alpha_composite(glow)
    return base.resize((W, H), Image.BILINEAR)
