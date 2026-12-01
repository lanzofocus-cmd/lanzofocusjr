"""TaleBros #4 (hybrid): the 2D performance of Rex, Theo and Jax.

Each bro is a flat pycairo cartoon (talebros.py) standing on a camera-facing card in the 3D room.
`state(who, t)` gives his world position on the floor (metres) and his 2D pose; `draw(ctx, who, t)` draws him
in card units (feet at 0,0, 1 m = PX_PER_M units); `sprite(who, t, scale)` renders the card as a PIL RGBA image
(used by Blender for the card's alpha, shadow and floor reflection).
"""
import math, os, sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, adir  # noqa: E402

FPS = 30
F_PRESS = 198
F_ALARM = 201
T_PRESS, T_ALARM = F_PRESS / FPS, F_ALARM / FPS
PX_PER_M = 280.0                    # card units per metre: the bros are ~1.95 m tall
CARD_L, CARD_R, CARD_T, CARD_B = -230, 230, -600, 40   # card extent in units (feet at 0,0)
JAX_BTN = (2.10, 1.93)              # where Jax stands beside the button
WHO = ("theo", "rex", "jax")


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def lerp(a, b, u):
    return a + (b - a) * u


def lerp2(p, q, u):
    return (lerp(p[0], q[0], u), lerp(p[1], q[1], u))


def blink(t, *times):
    return any(0 <= t - x < 0.12 for x in times)


def shake(t, k=1.0):
    """Room-shake jitter (deg) between the alarm and 9.2 s."""
    if not (T_ALARM <= t < 9.2):
        return 0.0
    a = 1.0 if t < 8.6 else max(0.0, 1 - (t - 8.6) / 0.6)
    return k * a * (math.sin(t * 61.0) * 3.2 + math.sin(t * 23.0 + 1.0) * 1.8)


def state(who, t):
    """-> (x, y) world floor position, pose dict, map amount (theo only: 0 none, 1 open, <0 closed)."""
    p = dict(expr=tb.LOOKS[who]["expr"], la=8, le=6, ra=8, re=6)
    m = 0.0
    if who == "rex":
        pos = (0.0, 0.0)
        p.update(expr="smirk", arms="cross", tilt=-3, blink=blink(t, 2.2, 7.9, 10.9))
        if t >= 3.1:  # confident stride towards the camera, chin up
            u = seg(t, 3.1, 5.4)
            pos = lerp2((0.0, 0.0), (-0.45, -1.9), ease(u))
            if u < 1:
                p.update(arms=None, walk=(t - 3.1) * 2 * math.pi * 2.0, la=12 + 22 * math.sin((t - 3.1) * 12.6),
                         ra=12 - 22 * math.sin((t - 3.1) * 12.6), le=10, re=10,
                         bob=abs(math.sin((t - 3.1) * 12.6)) * 10)
            else:
                p.update(arms=None, la=10, ra=10, le=8, re=8)
            p["tilt"] = -6
        if t >= T_ALARM:  # braces as the room shakes
            k = seg(t, T_ALARM, T_ALARM + 0.15)
            p.update(arms=None, expr="shock", la=10 + 60 * k, ra=10 + 60 * k, le=20, re=20, sweat=2,
                     lean=shake(t), tilt=0, legs="stand")
            p.pop("walk", None)
        if t >= 9.2:  # the slow turn towards Jax
            u = ease(seg(t, 9.2, 10.1))
            p.update(expr="shock" if t < 9.75 else "deadpan", look=18 * u, looky=2 * u, tilt=8 * u,
                     lean=3 * u, sweat=0)
            if t >= 9.6:
                p.update(arms="cross")
            else:
                p.update(la=70, ra=70)
            if t > 11.0:
                p.update(look=18, tilt=8 + 2 * math.sin((t - 11) * 3))
        return pos, p, m

    if who == "theo":
        pos = (-1.3, 0.0)
        p.update(expr="skeptical", la=10, ra=10, look=4, blink=blink(t, 1.3, 6.2, 11.3))
        if t >= 3.0:  # pulls out the map and reads while he walks
            m = ease(seg(t, 3.0, 3.35))
            u = seg(t, 3.5, 5.6)
            pos = lerp2((-1.3, 0.0), (-1.35, -1.15), ease(u))
            p.update(expr="neutral", looky=10 * m, look=0, tilt=-6 * m)
            if 0 < u < 1:
                ph = (t - 3.5) * 2 * math.pi * 1.6
                p.update(walk=ph, bob=abs(math.sin(ph)) * 6)
        if t >= T_ALARM:
            p.update(expr="shock", looky=0, tilt=0, sweat=3, lean=shake(t, 0.8))
        if t >= 9.3:
            c = ease(seg(t, 9.55, 9.85))     # snaps the map shut ...
            m = 1.0 - 2.0 * c                # 1 open -> -1 closed
            p.update(expr="shock" if t < 9.95 else "deadpan", sweat=0, lean=0, look=14 * seg(t, 9.9, 10.2),
                     looky=5)
            if t >= 10.0:  # ... and slowly shakes his head, disappointed
                p["tilt"] = 7 * math.sin((t - 10.0) * 4.2) * (1 - 0.4 * seg(t, 10, 12))
        if m:
            u = abs(m) if m > 0 else 1.0
            if m > 0:   # arms forward holding the open map
                p.update(la=lerp(10, 45, u), ra=lerp(10, 45, u), le=0, re=0)
            else:       # closed map held low
                p.update(la=20, ra=20, le=-30, re=-30)
        return pos, p, m

    # jax
    pos = (1.3, 0.0)
    p.update(expr="grin", la=12, ra=12, blink=blink(t, 2.0, 5.2, 10.6))
    if t < 3.0:  # can't stand still: bounces and looks around
        p.update(bob=abs(math.sin(t * 2 * math.pi * 1.9)) * 12, look=16 * math.sin(t * 2.4), looky=-2)
    elif t < 4.9:  # *ting* - spots the shiny button
        u = ease(seg(t, 3.6, 4.1))
        p.update(look=-6 + 26 * u, looky=4 * u, tilt=10 * u)
        if t >= 4.15:
            p.update(expr="shock" if t < 4.5 else "grin", look=22, tilt=12, sweat=0)
            if t >= 4.5:
                p.update(bob=abs(math.sin((t - 4.5) * 14)) * 10)
    elif t < 6.2:  # walks over to it (away from the camera)
        u = seg(t, 4.9, 6.2)
        pos = lerp2((1.3, 0.0), JAX_BTN, ease(u))
        ph = (t - 4.9) * 2 * math.pi * 1.9
        p.update(back=t < 6.0, walk=ph if u < 1 else None, bob=abs(math.sin(ph)) * 8,
                 la=12 + 18 * math.sin(ph), ra=12 - 18 * math.sin(ph))
    elif t < 8.25:  # the press
        pos = JAX_BTN
        p.update(expr="happy", look=-14, looky=6, tilt=-6)
        r = seg(t, T_PRESS - 0.4, T_PRESS - 0.17)   # arm goes up ...
        d = seg(t, T_PRESS - 0.17, T_PRESS)         # ... and slams down on the button
        p.update(la=lerp(lerp(12, 150, ease(r)), 100, ease(d)), le=lerp(lerp(6, -20, r), -5, d))
        if t >= T_PRESS + 0.1:
            p.update(expr="grin", la=100 - 18 * seg(t, T_PRESS + 0.6, 7.6), le=-5 - 20 * seg(t, T_PRESS + 0.6, 7.6),
                     look=-4, tilt=0, lean=shake(t, 0.6))
        if t >= 7.6:
            p.update(la=lerp(82, 12, seg(t, 7.6, 8.0)), le=6)
    else:  # trots back to the others, beaming
        u = seg(t, 8.25, 9.05)
        pos = lerp2(JAX_BTN, (1.25, -0.45), ease(u))
        p.update(expr="grin", look=-10)
        if u < 1:
            ph = (t - 8.25) * 2 * math.pi * 2.2
            p.update(walk=ph, bob=abs(math.sin(ph)) * 8, la=12 + 18 * math.sin(ph), ra=12 - 18 * math.sin(ph),
                     lean=shake(t, 0.5))
        if t >= 9.3:  # the innocent smile + little sway
            p.update(expr="happy", look=-16, looky=2, lean=2.5 * math.sin((t - 9.3) * 3.2),
                     tilt=-6 + 4 * math.sin((t - 9.3) * 3.2), la=14, ra=14, le=-12, re=-12)
    return pos, p, m


def hand(p, sgn):
    a, e = p.get("la" if sgn < 0 else "ra", 8), p.get("le" if sgn < 0 else "re", 6)
    d1, d2 = adir(a, sgn), adir(a + e, sgn)
    ex, ey = sgn * 50 + 72 * d1[0], -304 + 72 * d1[1]
    return ex + 68 * d2[0], ey + 68 * d2[1]


def draw_map(c, p, m):
    (lx, ly), (rx, ry) = hand(p, -1), hand(p, 1)
    cy = (ly + ry) / 2
    if m > 0:
        w, h = (rx - lx) + 30, 190 * m
    else:
        w, h = max(90, (rx - lx) * 0.75), 170
    if h < 4:
        return
    x0, y0 = (lx + rx) / 2 - w / 2, cy - h * 0.55
    tb.rrect(c, x0, y0, w, h, 8)
    tb.fs(c, rgb("#ead6a8"), 6)
    if m > 0 and m > 0.6:  # route + X
        c.save()
        c.rectangle(x0, y0, w, h)
        c.clip()
        c.move_to(x0 + 0.12 * w, y0 + 0.8 * h)
        for fx, fy in ((0.3, 0.6), (0.42, 0.72), (0.62, 0.42), (0.82, 0.3)):
            c.line_to(x0 + fx * w, y0 + fy * h)
        c.set_source_rgb(*rgb("#9a3c28"))
        c.set_dash([14, 10])
        c.set_line_width(6)
        c.stroke()
        c.set_dash([])
        xx, yy = x0 + 0.84 * w, y0 + 0.26 * h
        c.set_source_rgb(*rgb("#d8322a"))
        c.set_line_width(9)
        for dx in (-1, 1):
            c.move_to(xx - 14 * dx, yy - 14)
            c.line_to(xx + 14 * dx, yy + 14)
            c.stroke()
        tb.poly(c, [(x0 + 0.15 * w, y0 + 0.15 * h), (x0 + 0.3 * w, y0 + 0.1 * h), (x0 + 0.33 * w, y0 + 0.32 * h),
                    (x0 + 0.18 * w, y0 + 0.36 * h)])
        c.set_source_rgb(*rgb("#7f9a52"))
        c.fill()
        c.restore()
    for fx in ((0.5,) if m > 0 else (0.5,)):  # fold crease
        c.move_to(x0 + fx * w, y0 + 6)
        c.line_to(x0 + fx * w, y0 + h - 6)
        c.set_source_rgba(0.45, 0.32, 0.18, 0.6)
        c.set_line_width(3)
        c.stroke()
    for sgn, (hx, hy) in ((-1, (lx, ly)), (1, (rx, ry))):
        tb.draw_hand(c, hx, hy)


def draw(c, who, t):
    """Draw the bro in card units (feet at 0,0)."""
    _, p, m = state(who, t)
    tb.draw_bro(c, who, p)
    if who == "theo" and m and not p.get("back"):
        c.save()
        c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
        c.rotate(math.radians(p.get("lean", 0)))
        draw_map(c, p, m)
        c.restore()


def sprite(who, t, scale=1.0):
    from PIL import Image
    w, h = int((CARD_R - CARD_L) * scale), int((CARD_B - CARD_T) * scale)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surf)
    c.scale(scale, scale)
    c.translate(-CARD_L, -CARD_T)
    draw(c, who, t)
    surf.flush()
    return Image.frombuffer("RGBA", (w, h), bytes(surf.get_data()), "raw", "BGRA", 0, 1)


if __name__ == "__main__":  # pose sheet: python3 chars2d.py T1,T2,... out.jpg
    from PIL import Image
    ts = [float(x) for x in sys.argv[1].split(",")]
    tiles = []
    for t in ts:
        row = Image.new("RGBA", (3 * 230, 320), (70, 80, 90, 255))
        for i, who in enumerate(WHO):
            im = sprite(who, t, 0.5)
            row.alpha_composite(im, (i * 230, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (4 * 690, ((len(tiles) + 3) // 4) * 320))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 4) * 690, (i // 4) * 320))
    sheet.save(sys.argv[2], quality=85)
