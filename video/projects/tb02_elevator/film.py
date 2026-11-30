"""TaleBros #2 - "The Elevator" (9:16, ~22 s).

python3 projects/tb02_elevator/voices.py     # once: record the voice lines (free Kokoro)
python3 projects/tb02_elevator/film.py        # render + mix -> output/TaleBros_02_The_Elevator_9x16.mp4
python3 projects/tb02_elevator/film.py --sheet 1.0,5.0,9.0 /tmp/sheet.jpg
"""
import json, math, os, subprocess, sys, tempfile
from multiprocessing import Pool

import cairo
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import talebros as tb  # noqa: E402
from talebros import rgb, fs, rrect, ellipse, poly, ease, back_out, INK  # noqa: E402

W, H, FPS = 1080, 1920, 30
END = 22.0
OUT = os.path.join(ROOT, "output", "TaleBros_02_The_Elevator_9x16.mp4")

# ------------------------------------------------------------------ timeline (seconds)
VO = {"n1": 0.2, "jax1": 9.75, "theo1": 13.45, "n2": 18.0}
DUR = json.load(open(os.path.join(HERE, "vo", "durations.json")))
SPEAKER = {"jax1": "jax", "theo1": "theo"}
TEXT = {"n1": "They entered an elevator with only one button... labeled DOWN.",
        "jax1": "Bro... is this normal?", "theo1": "We need to leave. Now.",
        "n2": "Turns out... they hadn't reached the bottom."}
T_CLOSE1 = 2.15    # doors close behind them
T_PRESS1 = 4.0     # Rex presses DOWN
T_FALL = 4.15      # elevator drops
SHAFT = (5.25, 6.2)  # cutaway: the car falling down the shaft
T_JOLT = 7.0       # it slams to a stop
T_DING = 7.25      # doors open: supermarket
STORE = (7.9, 9.5)   # wide over-the-shoulder shot of the store
T_GLITCH = 12.35   # button label turns into DOWN 999 FLOORS
T_PRESS2 = 17.25   # Rex presses again
T_CLOSE2, T_OPEN2 = 17.4, 17.85  # doors shut and reopen: tiny room with another elevator
T_FAINT = 19.55
T_PUSH = 20.3     # dramatic push to the new DOWN button
T_LOGO = 21.15

# set layout (world px)
BACK = (150, 420, 930, 1560)     # back wall: x0, y0, x1, y1 (y1 = floor line)
DOOR = (300, 600, 780, 1560)     # door opening on the back wall
PANEL = (828, 1130, 918, 1370)   # button panel on the back wall
BTN = (873, 1268)
FEET = 1650
POS = {"theo": 330, "jax": 520, "rex": 705}
S = 0.92

ENV = {}
for k in VO:
    a, sr = sf.read(os.path.join(HERE, "vo", k + ".wav"), dtype="float32")
    hop = sr // FPS
    rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
    ENV[k] = np.clip(rms / (rms.max() + 1e-6) * 1.4, 0, 1)


def talk(who, t):
    for k, sp in SPEAKER.items():
        if sp == who and VO[k] <= t < VO[k] + DUR[k]:
            return float(ENV[k][min(int((t - VO[k]) * FPS), len(ENV[k]) - 1)])
    return 0.0


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


# ------------------------------------------------------------------ camera: keyframes (t, cx, cy, zoom); a repeated t = hard cut
KEYS = [
    (0.0, 540, 1110, 2.6), (2.1, 540, 1000, 1.04), (2.45, 540, 1000, 1.04), (3.55, 872, 1240, 3.0),
    (3.55, 640, 1180, 1.45), (4.15, 690, 1220, 1.6),
    (4.15, 540, 1100, 1.12), (5.25, 540, 1110, 1.2),
    (6.2, 540, 1090, 1.15), (7.25, 540, 1060, 1.05),
    (7.25, 540, 1000, 1.0), (7.9, 540, 980, 1.06),
    (9.5, 540, 1180, 1.35), (12.0, 540, 1170, 1.45),
    (12.0, 875, 1240, 3.9), (13.1, 875, 1242, 4.3),
    (13.1, 560, 1190, 1.3), (17.0, 600, 1180, 1.42),
    (17.0, 620, 1150, 1.25), (17.85, 560, 1080, 1.12),
    (20.3, 540, 1050, 1.0), (21.1, 540, 980, 2.3), (END, 540, 975, 2.4),
]


def camera(t):
    if SHAFT[0] <= t < SHAFT[1] or STORE[0] <= t < STORE[1]:
        return (540, 960, 1.0)
    for i in range(len(KEYS) - 1):
        a, b = KEYS[i], KEYS[i + 1]
        if a[0] <= t < b[0]:
            u = ease((t - a[0]) / (b[0] - a[0]))
            cx, cy, z = (a[j] + (b[j] - a[j]) * u for j in (1, 2, 3))
            break
    else:
        cx, cy, z = KEYS[-1][1:]
    sh = 0.0
    if T_FALL <= t < T_JOLT:
        sh = 9 + 14 * math.exp(-(t - T_FALL) * 3)
    if T_JOLT <= t < T_JOLT + 0.4:
        sh = 34 * (1 - (t - T_JOLT) / 0.4)
    if T_GLITCH <= t < T_GLITCH + 0.45:
        sh = 6
    if T_PUSH <= t < T_PUSH + 0.35:
        sh = 18 * (1 - (t - T_PUSH) / 0.35)
    sx = sh * math.sin(t * 91.0) * math.cos(t * 13.0)
    sy = sh * math.cos(t * 77.0)
    return cx + sx / z, cy + sy / z, z


def to_screen(cam, x, y):
    cx, cy, z = cam
    return (x - cx) * z + W / 2, (y - cy) * z + H / 2


# ------------------------------------------------------------------ elevator interior
def draw_interior(c, t):
    x0, y0, x1, y1 = BACK
    dark = 0.0
    # ceiling
    poly(c, [(-400, -400), (1480, -400), (x1, y0), (x0, y0)])
    c.set_source_rgb(*rgb("#2b2a30"))
    c.fill()
    flick = 1.0
    if T_FALL <= t < T_JOLT and int(t * 13) % 5 == 0:
        flick = 0.35
    if T_GLITCH <= t < T_GLITCH + 0.5 and int(t * 20) % 2:
        flick = 0.3
    rrect(c, 380, 386, 320, 24, 10)
    fs(c, tuple(v * flick + 0.15 * (1 - flick) for v in rgb("#fff4cf")), 6)
    # side walls + floor
    for pts, col in (([(-400, -400), (x0, y0), (x0, y1), (-400, 2600)], "#7a5a3c"),
                     ([(1480, -400), (x1, y0), (x1, y1), (1480, 2600)], "#6b4e34")):
        poly(c, pts)
        c.set_source_rgb(*rgb(col))
        c.fill()
    for k in range(1, 6):  # wood panel seams in perspective
        f = k / 6
        for side, xe in ((x0, -400), (x1, 1480)):
            xa = side + (xe - side) * f
            c.move_to(xa, y0 + (-400 - y0) * f)
            c.line_to(xa, y1 + (2600 - y1) * f)
            c.set_source_rgba(0, 0, 0, 0.25)
            c.set_line_width(4)
            c.stroke()
    poly(c, [(x0, y1), (x1, y1), (1480, 2600), (-400, 2600)])
    c.set_source_rgb(*rgb("#3b3436"))
    c.fill()
    for k in range(-8, 9):  # floor tile lines
        c.move_to(540 + k * 60, y1)
        c.line_to(540 + k * 260, 2600)
        c.set_source_rgba(1, 1, 1, 0.06)
        c.set_line_width(4)
        c.stroke()
    # handrails on the side walls
    for pts in (([(-400, 1500), (x0, 1260)]), ([(1480, 1500), (x1, 1260)])):
        tb.limb(c, pts, 16, rgb("#c9a75a"), 8)
    # back wall
    c.rectangle(x0, y0, x1 - x0, y1 - y0)
    fs(c, rgb("#8a6a48"), 6)
    for xx in (x0 + 75, x1 - 75):
        c.move_to(xx, y0)
        c.line_to(xx, y1)
        c.set_source_rgba(0, 0, 0, 0.2)
        c.set_line_width(4)
        c.stroke()
    # floor indicator above the door
    rrect(c, 450, 470, 180, 92, 14)
    fs(c, rgb("#151416"), 6)
    if t < T_FALL:
        lab = "G"
    elif t < T_JOLT:
        lab = "-%d" % min(99, int((t - T_FALL) ** 2 * 14) + 1)
    elif t < T_OPEN2:
        lab = "B1"
    else:
        lab = "B1?"
    c.select_font_face(tb.FONT)
    c.set_font_size(60)
    w = c.text_extents(lab).x_advance
    c.move_to(540 - w / 2, 540)
    c.set_source_rgb(*rgb("#ff4a3a"))
    c.show_text(lab)
    if T_FALL <= t < T_JOLT:
        poly(c, [(468, 500), (488, 500), (478, 520)])
        c.fill()
    # door contents
    dx0, dy0, dx1, dy1 = DOOR
    c.save()
    c.rectangle(dx0, dy0, dx1 - dx0, dy1 - dy0)
    c.clip()
    if t < T_CLOSE1 + 0.5:
        draw_hallway(c)
    elif t < T_OPEN2 - 0.05:
        c.save()
        c.translate(dx0, dy0)
        c.scale((dx1 - dx0) / W, (dy1 - dy0) / 1800)
        draw_store_img(c)
        c.restore()
    else:
        draw_tiny_room(c, t)
    c.restore()
    # door panels
    op = door_open(t)
    half = (dx1 - dx0) / 2
    for sgn in (-1, 1):
        if sgn < 0:
            px0, px1 = dx0, dx0 + half * (1 - op)
        else:
            px0, px1 = dx1 - half * (1 - op), dx1
        if px1 - px0 < 1:
            continue
        c.rectangle(px0, dy0, px1 - px0, dy1 - dy0)
        fs(c, rgb("#a9b0b8"), 6)
        c.rectangle(px0 + 14, dy0 + 14, max(0, px1 - px0 - 28), dy1 - dy0 - 28)
        c.set_source_rgba(1, 1, 1, 0.12)
        c.fill()
    # door frame
    c.rectangle(dx0 - 18, dy0 - 18, dx1 - dx0 + 36, dy1 - dy0 + 18)
    c.set_source_rgb(*rgb("#4a4f57"))
    c.set_line_width(22)
    c.stroke()
    c.rectangle(dx0 - 29, dy0 - 29, dx1 - dx0 + 58, dy1 - dy0 + 29)
    c.set_source_rgb(*INK)
    c.set_line_width(5)
    c.stroke()
    draw_panel(c, t)
    if dark:
        c.set_source_rgba(0, 0, 0, dark)
        c.paint()


def door_open(t):
    if t < T_CLOSE1:
        return 1.0
    if t < T_CLOSE1 + 0.4:
        return 1 - ease(seg(t, T_CLOSE1, T_CLOSE1 + 0.4))
    if t < T_DING + 0.05:
        return 0.0
    if t < T_CLOSE2:
        return ease(seg(t, T_DING + 0.05, T_DING + 0.45))
    if t < T_OPEN2:
        return 1 - ease(seg(t, T_CLOSE2, T_CLOSE2 + 0.2))
    return ease(seg(t, T_OPEN2, T_OPEN2 + 0.35))


def draw_panel(c, t):
    x0, y0, x1, y1 = PANEL
    rrect(c, x0, y0, x1 - x0, y1 - y0, 10)
    fs(c, rgb("#c9a75a"), 5)
    rrect(c, x0 + 8, y0 + 8, x1 - x0 - 16, y1 - y0 - 16, 6)
    c.set_source_rgba(1, 1, 1, 0.18)
    c.fill()
    for sx, sy in ((x0 + 12, y0 + 12), (x1 - 12, y0 + 12), (x0 + 12, y1 - 12), (x1 - 12, y1 - 12)):
        c.arc(sx, sy, 3.5, 0, 2 * math.pi)
        c.set_source_rgb(*INK)
        c.fill()
    # label plate
    glitch = T_GLITCH <= t < T_GLITCH + 0.45
    after = t >= T_GLITCH + 0.2
    rrect(c, x0 + 10, y0 + 22, x1 - x0 - 20, 84, 6)
    fs(c, rgb("#1a1a1e"), 3)
    c.select_font_face(tb.FONT)
    lines = [("DOWN", 22)] if not after else [("DOWN", 15), ("999", 26), ("FLOORS", 13)]
    total = sum(s_ * 1.05 for _, s_ in lines)
    yy = y0 + 64 - total / 2 + lines[0][1] * 0.82
    for li, (txt, size) in enumerate(lines):
        if li:
            yy += size * 0.95 + 2 - lines[li - 1][1] * 1.05
        c.set_font_size(size)
        w = c.text_extents(txt).x_advance
        if glitch:
            for off, col in ((-3, (0.2, 1, 1)), (3, (1, 0.2, 0.4))):
                c.move_to(873 - w / 2 + off + 4 * math.sin(t * 90), yy)
                c.set_source_rgba(*col, 0.8)
                c.show_text(txt)
        c.move_to(873 - w / 2, yy)
        c.set_source_rgb(*(rgb("#ff4a3a") if after else rgb("#f3efe6")))
        c.show_text(txt)
        yy += size * 1.05
    # the one button
    pressed = (T_PRESS1 <= t < T_PRESS1 + 0.2) or (T_PRESS2 <= t < T_PRESS2 + 0.2)
    glow = 0.5 + 0.5 * math.sin(t * 6)
    bx, by = BTN[0], BTN[1] + (4 if pressed else 0)
    c.arc(bx, by, 34 + 8 * glow, 0, 2 * math.pi)
    c.set_source_rgba(1, 0.75, 0.3, 0.25 + 0.2 * glow)
    c.fill()
    c.arc(bx, by, 30, 0, 2 * math.pi)
    fs(c, rgb("#7a6230"), 5)
    c.arc(bx, by, 22, 0, 2 * math.pi)
    fs(c, rgb("#fff1b8") if pressed else rgb("#ffd25a"), 4)
    poly(c, [(bx - 11, by - 6), (bx + 11, by - 6), (bx, by + 10)])
    c.set_source_rgb(*INK)
    c.fill()


def draw_hallway(c):
    dx0, dy0, dx1, dy1 = DOOR
    cx, cy = 540, 1000
    c.set_source_rgb(*rgb("#2c3a3a"))
    c.paint()
    # corridor in one-point perspective
    for k in range(10, 0, -1):
        f = k / 10
        w, h = 520 * f, 1000 * f
        c.rectangle(cx - w / 2, cy - h * 0.45, w, h)
        shade = 0.16 + 0.18 * (1 - f)
        c.set_source_rgb(shade * 1.0, shade * 1.25, shade * 1.2)
        c.fill()
    c.rectangle(cx - 40, cy - 40, 80, 120)
    c.set_source_rgb(*rgb("#0d1414"))
    c.fill()
    for k in range(2, 10):
        f = k / 10
        rrect(c, cx - 70 * f, cy - 440 * f, 140 * f, 14 * f, 5 * f)
        c.set_source_rgba(0.85, 1, 0.9, 0.5 + 0.5 * f)
        c.fill()
    c.move_to(dx0, dy1)
    c.line_to(cx - 30, cy + 70)
    c.line_to(cx + 30, cy + 70)
    c.line_to(dx1, dy1)
    c.close_path()
    c.set_source_rgb(*rgb("#1e2626"))
    c.fill()


# ------------------------------------------------------------------ the underground supermarket
_store = None
SW, SH = 1620, 2700  # prerender size (1.5x of 1080x1800)


def store_surface():
    global _store
    if _store is not None:
        return _store
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, SW, SH)
    c = cairo.Context(s)
    c.scale(1.5, 1.5)
    w, h = 1080, 1800
    vx, vy = 540, 760
    g = cairo.LinearGradient(0, 0, 0, h)
    g.add_color_stop_rgb(0, *rgb("#1d2433"))
    g.add_color_stop_rgb(0.42, *rgb("#3a4460"))
    g.add_color_stop_rgb(0.43, *rgb("#c9d3d6"))
    g.add_color_stop_rgb(1, *rgb("#8d989c"))
    c.rectangle(0, 0, w, h)
    c.set_source(g)
    c.fill()

    def P(x, y, z):  # x,y in metres (y down), z depth
        return vx + 520 * x / z, vy + 520 * y / z

    # floor tiles
    for k in range(-14, 15):
        a, b = P(k * 0.9, 2.0, 0.6), P(k * 0.9, 2.0, 60)
        c.move_to(*a)
        c.line_to(*b)
        c.set_source_rgba(0, 0, 0, 0.12)
        c.set_line_width(2)
        c.stroke()
    z = 0.8
    while z < 60:
        a, b = P(-14, 2.0, z), P(14, 2.0, z)
        c.move_to(*a)
        c.line_to(*b)
        c.set_source_rgba(0, 0, 0, 0.1)
        c.set_line_width(max(0.5, 3 / z))
        c.stroke()
        z *= 1.25
    # ceiling light strips
    for lx in (-3.2, -1.1, 1.1, 3.2):
        z = 1.0
        while z < 60:
            a, b = P(lx - 0.25, -2.6, z), P(lx + 0.25, -2.6, z + 0.9)
            poly(c, [a, P(lx + 0.25, -2.6, z), b, P(lx - 0.25, -2.6, z + 0.9)])
            c.set_source_rgba(1, 1, 0.92, 0.95)
            c.fill()
            z += 2.2
    # shelving rows on both sides, receding forever
    rng = np.random.default_rng(4)
    cols = ["#e8403a", "#f6bb22", "#3aa0e8", "#5fcf5a", "#c77dff", "#ff8a3d", "#f3efe6", "#ff5aa0"]
    for side in (-1, 1):
        for row in range(6):
            xn = side * (1.3 + row * 2.4)
            xf = xn + side * 0.9
            z0 = 1.2
            while z0 < 60:
                z1 = z0 + 3.0
                # shelf face (the side facing the main aisle)
                quad = [P(xn, -1.6, z0), P(xn, -1.6, z1), P(xn, 2.0, z1), P(xn, 2.0, z0)]
                poly(c, quad)
                c.set_source_rgb(*rgb("#55606e"))
                c.fill()
                for lev in range(5):
                    ya, yb = -1.5 + lev * 0.7, -1.5 + lev * 0.7 + 0.55
                    zz = z0 + 0.05
                    while zz < z1 - 0.1:
                        zw = rng.uniform(0.2, 0.45)
                        col = rgb(cols[int(rng.integers(0, len(cols)))])
                        poly(c, [P(xn, ya + rng.uniform(0, 0.15), zz), P(xn, ya, zz + zw),
                                 P(xn, yb, zz + zw), P(xn, yb, zz)])
                        dim = min(1.0, 2.2 / z0 ** 0.35)
                        c.set_source_rgb(*(v * dim + 0.35 * (1 - dim) for v in col))
                        c.fill()
                        zz += zw + 0.03
                    a, b = P(xn, yb + 0.05, z0), P(xn, yb + 0.05, z1)
                    c.move_to(*a)
                    c.line_to(*b)
                    c.set_source_rgb(*rgb("#2b3038"))
                    c.set_line_width(max(1, 6 / z0))
                    c.stroke()
                # shelf end cap facing the camera
                poly(c, [P(xn, -1.6, z0), P(xf, -1.6, z0), P(xf, 2.0, z0), P(xn, 2.0, z0)])
                fs(c, rgb("#3c4552"), max(1, 6 / z0))
                z0 = z1 + 1.4
            if row > 2:
                break
    # hanging aisle signs
    z = 2.0
    n = 1
    while z < 45:
        for side in (-1, 1):
            x = side * 2.5
            a = P(x - 0.8, -2.3, z)
            b = P(x + 0.8, -1.8, z)
            if b[0] - a[0] < 8:
                continue
            c.move_to(*P(x, -2.6, z))
            c.line_to(*P(x, -2.3, z))
            c.set_source_rgb(*INK)
            c.set_line_width(max(1, 4 / z))
            c.stroke()
            rrect(c, a[0], a[1], b[0] - a[0], b[1] - a[1], 6 / z)
            fs(c, rgb("#1d6fd1"), max(1, 5 / z))
            lab = "AISLE %d" % (n if side < 0 else n + 1)
            c.select_font_face(tb.FONT)
            c.set_font_size((b[1] - a[1]) * 0.62)
            tw = c.text_extents(lab).x_advance
            c.move_to((a[0] + b[0]) / 2 - tw / 2, b[1] - (b[1] - a[1]) * 0.26)
            c.set_source_rgb(1, 1, 1)
            c.show_text(lab)
        n += 2
        z *= 1.55
    # far glow (it never ends)
    rg = cairo.RadialGradient(vx, vy, 5, vx, vy, 160)
    rg.add_color_stop_rgba(0, 1, 1, 0.95, 0.9)
    rg.add_color_stop_rgba(1, 1, 1, 0.95, 0)
    c.set_source(rg)
    c.paint()
    # big banner
    rrect(c, 250, 140, 580, 120, 18)
    fs(c, rgb("#e8403a"), 8)
    c.select_font_face(tb.FONT)
    c.set_font_size(70)
    lab = "MEGA MART"
    tw = c.text_extents(lab).x_advance
    c.move_to(540 - tw / 2, 226)
    c.set_source_rgb(1, 1, 1)
    c.show_text(lab)
    for xx in (300, 780):
        c.move_to(xx, 0)
        c.line_to(xx, 140)
        c.set_source_rgb(*INK)
        c.set_line_width(5)
        c.stroke()
    _store = s
    return s


def draw_store_img(c):
    """Store drawn into a 1080x1800 box."""
    c.save()
    c.scale(1 / 1.5, 1 / 1.5)
    c.set_source_surface(store_surface(), 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint()
    c.restore()


def draw_store_shot(c, t):
    u = ease(seg(t, STORE[0], STORE[1]))
    z = 1.0 + 0.45 * u
    c.save()
    c.translate(540, 840)
    c.scale(z * 1.07, z * 1.07)
    c.translate(-540, -760)
    draw_store_img(c)
    c.restore()
    # the trio from behind, small in the foreground
    for who, x in (("theo", 300), ("rex", 540), ("jax", 780)):
        tb.draw_bro(c, who, dict(x=x - 18 * u * (1 if x > 540 else -1 if x < 540 else 0), y=2080, s=0.95,
                                 back=True, la=12, ra=12, bob=4 * math.sin(t * 3 + x)))


# ------------------------------------------------------------------ the shaft cutaway
def draw_shaft(c, t):
    dt = t - SHAFT[0]
    c.set_source_rgb(*rgb("#141318"))
    c.paint()
    off = (dt * 4200) % 240
    for side in (0, 1):
        x0 = 0 if side == 0 else 800
        c.rectangle(x0, 0, 280, H)
        c.set_source_rgb(*rgb("#2a2630"))
        c.fill()
        y = -off
        while y < H:
            for k in range(3):
                c.rectangle(x0 + k * 95 + (40 if int((y + off) / 80) % 2 else 0), y, 90, 76)
                c.set_source_rgb(*rgb("#332e3a"))
                c.fill()
            y += 80
    # floor markers whooshing up
    y = -((dt * 4200) % 700)
    n = 40 + int(dt * 4200 / 700)
    while y < H:
        rrect(c, 820, y + 300, 150, 70, 8)
        fs(c, rgb("#e8b35e"), 5)
        c.select_font_face(tb.FONT)
        c.set_font_size(44)
        lab = "B%d" % n
        w = c.text_extents(lab).x_advance
        c.move_to(895 - w / 2, y + 352)
        c.set_source_rgb(*INK)
        c.show_text(lab)
        n += 1
        y += 700
    # cables
    for x in (500, 580):
        c.move_to(x, 0)
        c.line_to(x, 700)
        c.set_source_rgb(*rgb("#777777"))
        c.set_line_width(6)
        c.stroke()
    # speed lines
    rng = np.random.default_rng(int(t * 30))
    for _ in range(26):
        x = rng.uniform(300, 780)
        y = rng.uniform(0, H)
        c.move_to(x, y)
        c.line_to(x, y + rng.uniform(120, 380))
        c.set_source_rgba(1, 1, 1, 0.25)
        c.set_line_width(4)
        c.stroke()
    # the car
    cy = 960 + 20 * math.sin(dt * 40)
    rrect(c, 330, cy - 260, 420, 520, 18)
    fs(c, rgb("#8a6a48"), 8)
    rrect(c, 370, cy - 200, 340, 210, 14)
    fs(c, rgb("#fff4cf"), 6)
    c.save()
    rrect(c, 370, cy - 200, 340, 210, 14)
    c.clip()
    for who, x, ex in (("theo", 440, "panic"), ("rex", 540, "shock"), ("jax", 640, "happy")):
        tb.draw_bro(c, who, dict(x=x, y=cy + 180 - 50 * abs(math.sin(dt * 9 + x)), s=0.42, expr=ex,
                                 la=160, ra=160, re=10))
    c.restore()
    c.move_to(540, cy - 260)
    c.line_to(540, cy - 330)
    c.set_source_rgb(*rgb("#777777"))
    c.set_line_width(8)
    c.stroke()
    # motion streak above the car
    for k in range(4):
        rrect(c, 340 + k * 110, cy - 520 - k * 30, 70, 220, 35)
        c.set_source_rgba(1, 1, 1, 0.08)
        c.fill()


# ------------------------------------------------------------------ the tiny room with another elevator
def draw_tiny_room(c, t):
    dx0, dy0, dx1, dy1 = DOOR
    c.set_source_rgb(*rgb("#4a4744"))
    c.paint()
    # back wall of the closet + floor
    c.rectangle(dx0 + 70, dy0 + 120, dx1 - dx0 - 140, dy1 - dy0 - 220)
    c.set_source_rgb(*rgb("#615c57"))
    c.fill()
    poly(c, [(dx0, dy1), (dx0 + 70, dy1 - 100), (dx1 - 70, dy1 - 100), (dx1, dy1)])
    c.set_source_rgb(*rgb("#35312f"))
    c.fill()
    for (a, b) in (((dx0 + 90, dy0 + 200), (dx0 + 130, dy0 + 280)), ((dx1 - 110, dy0 + 420), (dx1 - 150, dy0 + 470))):
        c.move_to(*a)
        c.line_to(*b)
        c.line_to(b[0] + 20, b[1] + 40)
        c.set_source_rgb(*INK)
        c.set_line_width(3)
        c.stroke()
    # hanging bulb, swinging
    sw = 0.25 * math.sin((t - T_OPEN2) * 3)
    bx, by = 540 + 120 * math.sin(sw), dy0 + 150
    c.move_to(540, dy0)
    c.line_to(bx, by)
    c.set_source_rgb(*INK)
    c.set_line_width(4)
    c.stroke()
    rg = cairo.RadialGradient(bx, by + 20, 5, bx, by + 20, 300)
    rg.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.5)
    rg.add_color_stop_rgba(1, 1, 0.95, 0.7, 0)
    c.set_source(rg)
    c.paint()
    c.arc(bx, by + 18, 16, 0, 2 * math.pi)
    fs(c, rgb("#fff1b8"), 4)
    # another, smaller elevator
    ex0, ey0, ex1, ey1 = 440, dy0 + 330, 640, dy1 - 100
    c.rectangle(ex0 - 12, ey0 - 12, ex1 - ex0 + 24, ey1 - ey0 + 12)
    fs(c, rgb("#4a4f57"), 5)
    for xa, xb in ((ex0, 540), (540, ex1)):
        c.rectangle(xa, ey0, xb - xa, ey1 - ey0)
        fs(c, rgb("#a9b0b8"), 4)
    # its single DOWN button, pulsing
    glow = 0.5 + 0.5 * math.sin(t * 7)
    px, py = ex1 + 45, ey0 + 160
    rrect(c, px - 20, py - 60, 40, 110, 6)
    fs(c, rgb("#c9a75a"), 4)
    c.arc(px, py + 10, 15 + 6 * glow, 0, 2 * math.pi)
    c.set_source_rgba(1, 0.75, 0.3, 0.4)
    c.fill()
    c.arc(px, py + 10, 12, 0, 2 * math.pi)
    fs(c, rgb("#ffd25a"), 3)
    poly(c, [(px - 6, py + 6), (px + 6, py + 6), (px, py + 15)])
    c.set_source_rgb(*INK)
    c.fill()
    c.select_font_face(tb.FONT)
    c.set_font_size(12)
    c.move_to(px - 16, py - 30)
    c.set_source_rgb(*INK)
    c.show_text("DOWN")


# ------------------------------------------------------------------ characters
def poses(t):
    P = {}
    blink = lambda off: (t + off) % 2.9 < 0.12  # noqa: E731
    base = {w: dict(x=POS[w], y=FEET, s=S) for w in POS}
    if t < T_CLOSE1 + 0.6:  # walk from the far end of the hallway, through the doors, towards camera
        for w, off in (("rex", 0.0), ("theo", 0.12), ("jax", 0.22)):
            u = seg(t, 0.0, 2.05 - off * 0.3)
            inv = 1 / 0.2 + (1 / S - 1 / 0.2) * (1 - (1 - u) ** 1.3)  # steady walk in depth
            sc = 1 / inv
            ph = (t - off) * 9
            walking = u < 1
            P[w] = dict(x=540 + (POS[w] - 540) * sc / S, y=1000 + 706 * sc - (FEET - 1000 - 706 * S) * 0,
                        s=sc, walk=ph if walking else None, bob=abs(math.sin(ph)) * 8 * sc if walking else 0,
                        la=8 + (16 * math.sin(ph) if walking else 0), ra=8 - (16 * math.sin(ph) if walking else 0))
        # clear, open eyes: looking around the strange elevator, blinking
        P["rex"].update(expr="smile", look=6 * math.sin(t * 1.5), blink=blink(0.9))
        P["theo"].update(expr="neutral", look=-10 if t < 1.0 else 10, looky=-5 if 0.6 < t < 1.4 else 0,
                         blink=blink(0.2))
        P["jax"].update(expr="grin", look=-10 + 20 * math.sin(t * 2), looky=-6 * (math.sin(t * 3) > 0.5),
                        blink=blink(1.6))
        if t > T_CLOSE1:  # doors slam behind them: Theo glances back
            P["theo"].update(expr="shock", looky=-6, tilt=-8)
    elif t < T_FALL:  # Rex presses DOWN
        reach = ease(seg(t, 3.6, T_PRESS1))
        P = base
        P["rex"].update(x=POS["rex"] + 45 * reach, lean=8 * reach, expr="smirk", ra=20 + 112 * reach,
                        re=10 - 30 * reach, la=10, look=10 * reach, tilt=4)
        P["theo"].update(expr="skeptical", arms="cross", look=12)
        P["jax"].update(expr="grin", la=20, ra=20, look=12, bob=6 * abs(math.sin(t * 8)))
    elif t < T_DING:  # the fall
        P = base
        fl = seg(t, 6.2, T_JOLT)
        lift = 70 * math.sin(math.pi * fl) if t >= 6.2 else 0
        P["theo"].update(expr="panic", la=150 + 15 * math.sin(t * 13), ra=150 - 15 * math.sin(t * 13), re=20,
                         bob=lift * 0.8, sweat=2, lean=6 * math.sin(t * 9))
        P["rex"].update(expr="shock" if t < 5.0 else "grin", la=120, le=30, ra=120, re=30, bob=lift,
                        lean=-4 * math.sin(t * 8))
        P["jax"].update(expr="happy", la=170, ra=170, re=0, le=0, bob=lift * 1.3, lean=25 * math.sin(fl * 6.3),
                        legs="jump")
        if t >= T_JOLT:  # slammed flat into the floor
            sq = 1 - seg(t, T_JOLT, T_JOLT + 0.25)
            for w in P:
                P[w].update(bob=-30 * sq, lean=0, legs="stand", expr="shock")
    elif t < 12.0:  # doors open: the store
        P = base
        P["theo"].update(expr="shock", la=10, ra=150, re=40, looky=-8, tilt=-10, blink=blink(1))
        P["rex"].update(expr="happy" if t > 9.6 else "shock", la=30, ra=30, looky=-8, tilt=8)
        P["jax"].update(expr="shock", la=20, ra=40, looky=-6, tilt=-6, talk=talk("jax", t))
        if t > 9.6:
            P["jax"].update(expr="shock", looky=0, look=0, tilt=4)
    elif t < 17.0:  # Theo notices the button
        P = base
        shake = 6 * math.sin(t * 40)
        P["theo"].update(x=POS["theo"] + shake, expr="panic", la=150 + 20 * math.sin(t * 11), le=20,
                         ra=150 - 20 * math.sin(t * 11), re=20, look=10, sweat=3, talk=talk("theo", t))
        P["rex"].update(expr="smirk", la=10, ra=25, re=15, look=14, lean=3, tilt=6)
        P["jax"].update(expr="grin", la=20, ra=20, look=14, lean=8, tilt=8, blink=blink(0.7))
    else:  # Rex presses again -> tiny room -> Theo faints
        P = base
        reach = ease(seg(t, 17.0, T_PRESS2))
        back = ease(seg(t, T_PRESS2 + 0.2, T_PRESS2 + 0.5))
        r = reach * (1 - back)
        P["rex"].update(x=POS["rex"] + 45 * r, lean=8 * r, expr="smirk", ra=20 + 112 * r, re=10 - 30 * r, look=10)
        P["theo"].update(expr="shock", la=95, le=0, ra=20, look=12, sweat=2)
        P["jax"].update(expr="grin", la=20, ra=20, look=12)
        if t > T_OPEN2 + 0.2:  # they look back at the tiny room
            P["rex"].update(expr="shock", looky=-8, tilt=8, look=0, ra=30, re=60)
            P["jax"].update(expr="shock", looky=-8, tilt=-6, look=0)
            P["theo"].update(expr="shock", looky=-8, tilt=-10, la=10, look=0)
        if t > T_FAINT:  # Theo faints against the wall, Jax is thrilled, Rex is... into it
            f = back_out(seg(t, T_FAINT, T_FAINT + 0.4), 1.2)
            P["theo"].update(expr="dizzy", lean=-30 * f, bob=-70 * f, looky=0, tilt=-10, la=40, ra=40, sweat=0)
            P["jax"].update(expr="happy", la=165, ra=165, le=0, re=0, bob=50 * abs(math.sin((t - T_FAINT) * 7)),
                            legs="jump", looky=0)
            P["rex"].update(expr="smirk", looky=0, look=0, tilt=-6, arms="cross")
    return P


# ------------------------------------------------------------------ UI
def narr_caption(c, key, t):
    t0, d = VO[key], DUR[key]
    if not (t0 - 0.1 <= t < min(T_LOGO, t0 + d + 0.6)):
        return
    words = TEXT[key].upper().split()
    size = 76
    lines = tb.wrap(c, words, size, 940)
    total = sum(len(w) for w in words)
    acc, starts = 0, []
    for w in words:
        starts.append(t0 + d * 0.95 * acc / total)
        acc += len(w)
    y, n = 215, 0
    for line in lines:
        widths = [tb.text_size(c, w + " ", size)[0] for w in line]
        x = W / 2 - (sum(widths) - tb.text_size(c, " ", size)[0]) / 2
        for w, ww in zip(line, widths):
            st = starts[n]
            n += 1
            if t >= st:
                pop = max(0.01, back_out((t - st) / 0.18, 2.5))
                hot = w.strip(".,").startswith(("DOWN", "BOTTOM"))
                c.save()
                c.translate(x + ww / 2, y - 28)
                c.scale(pop, pop)
                tb.outlined_text(c, w, 0, 28, size, rgb("#ffd23a") if hot else (1, 1, 1), INK, 16)
                c.restore()
            x += ww
        y += 86


def ui(c, t, cam, P):
    narr_caption(c, "n1", t)
    narr_caption(c, "n2", t)
    for k, who in SPEAKER.items():
        t0, d = VO[k], DUR[k]
        if t0 - 0.05 <= t < t0 + d + 0.6 and who in P:
            hx, hy = tb.to_world(P[who], (0, -480))
            sx, sy = to_screen(cam, hx, hy)
            tb.speech_bubble(c, TEXT[k], sx, sy, 1 if sx < W / 2 else -1, (t - t0 + 0.05) / 0.25,
                             size=64, maxw=620, above=110)
    if T_DING <= t < T_DING + 0.15:
        c.set_source_rgba(1, 1, 0.9, 0.5 * (1 - (t - T_DING) / 0.15))
        c.paint()
    if T_PUSH <= t < T_PUSH + 0.25:
        c.set_source_rgba(1, 1, 1, 0.6 * (1 - (t - T_PUSH) / 0.25))
        c.paint()
    if T_LOGO <= t:
        k = (t - T_LOGO) / 0.45
        c.set_source_rgba(0, 0, 0, 0.45 * min(1, k))
        c.paint()
        tb.ribbon(c, "TaleBros", W / 2, 760, rgb("#d8322a"), 132, k)
        if t > T_LOGO + 0.35:
            tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 930, 60, rgb("#ffd23a"), INK, 12)


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    cam = camera(t)
    P = {}
    if SHAFT[0] <= t < SHAFT[1]:
        draw_shaft(c, t)
    elif STORE[0] <= t < STORE[1]:
        draw_store_shot(c, t)
    else:
        cx, cy, z = cam
        c.save()
        c.translate(W / 2, H / 2)
        c.scale(z, z)
        c.translate(-cx, -cy)
        draw_interior(c, t)
        P = poses(t)
        order = ["theo", "jax", "rex"] if t < T_FAINT else ["jax", "rex", "theo"]
        for who in order:
            p = dict(P[who])
            p.setdefault("talk", talk(who, t))
            tb.draw_bro(c, who, p)
        c.restore()
        if T_GLITCH <= t < 13.1:  # red emergency tint while the button changes
            c.set_source_rgba(1, 0.1, 0.05, 0.12 + 0.1 * math.sin(t * 20))
            c.paint()
    ui(c, t, cam, P)
    rg = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0, 0, 0, 0.5)
    c.set_source(rg)
    c.paint()
    return surf


def render_range(args):
    a, b, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(bytes(frame(f / FPS).get_data()))
    p.stdin.close()
    p.wait()
    return path


# ------------------------------------------------------------------ audio
SR = 44100


def load(path):
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(SR), "-ac", "1", tmp.name], check=True)
        a, _ = sf.read(tmp.name, dtype="float32")
    return a


def tt(d):
    return np.arange(int(d * SR)) / SR


def muzak(d):
    """Cheesy elevator music: soft electric-piano chords + a lazy melody."""
    out = np.zeros(int(d * SR), np.float32)
    chords = [[65.41 * 2 ** (k / 12) * 2 for k in c] for c in ([5, 9, 12, 16], [4, 7, 11, 14], [2, 5, 9, 12], [7, 11, 14, 17])]
    melody = [16, 14, 12, 14, 16, 16, 16, None, 14, 14, 14, None, 16, 19, 19, None]
    beat = 0.36
    for i in range(int(d / (beat * 4)) + 1):
        ch = chords[i % 4]
        a = int(i * beat * 4 * SR)
        x = tt(beat * 4)
        sig = sum(np.sin(2 * np.pi * f * x) + 0.3 * np.sin(4 * np.pi * f * x) for f in ch) * np.exp(-x * 1.2) * 0.06
        out[a:a + len(sig)] += sig[:max(0, len(out) - a)].astype(np.float32)
    for j in range(int(d / beat) + 1):
        n = melody[j % len(melody)]
        if n is None:
            continue
        f = 261.63 * 2 ** (n / 12)
        a = int(j * beat * SR)
        x = tt(beat * 0.95)
        sig = np.sin(2 * np.pi * f * x + 0.4 * np.sin(2 * np.pi * 5 * x)) * np.exp(-x * 4) * 0.09
        out[a:a + len(sig)] += sig[:max(0, len(out) - a)].astype(np.float32)
    return out


def sfx_track(n):
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(2)

    def put(t0, sig, g=1.0):
        a = int(t0 * SR)
        s_ = out[a:a + len(sig)]
        s_ += sig[:len(s_)].astype(np.float32) * g

    def noise(d):
        return rng.standard_normal(int(d * SR)).astype(np.float32)

    def lp(x, k):
        return np.convolve(x, np.ones(k) / k, mode="same").astype(np.float32)

    def ding(t0, g=0.3):
        x = tt(1.2)
        put(t0, (np.sin(2 * np.pi * 1318.5 * x) + 0.4 * np.sin(2 * np.pi * 2637 * x)) * np.exp(-x * 3.5), g)

    def doors(t0):
        d = 0.4
        put(t0, lp(noise(d), 40) * np.sin(np.pi * tt(d) / d) * 0.35)
        put(t0 + d, lp(noise(0.06), 10) * np.exp(-tt(0.06) * 60) * 0.5)

    def click(t0, g=0.6):
        x = tt(0.06)
        put(t0, np.sin(2 * np.pi * 1800 * x) * np.exp(-x * 110), g)

    def boom(t0, g=0.9, f0=60):
        x = tt(1.2)
        put(t0, np.sin(2 * np.pi * (f0 - 25 * x) * x) * np.exp(-x * 3), g)
        put(t0, lp(noise(0.4), 8) * np.exp(-tt(0.4) * 9), g * 0.5)

    def whoosh(t0, d=0.4, g=0.25):
        put(t0, lp(noise(d), 20) * np.sin(np.pi * tt(d) / d), g)

    for k in range(9):  # footsteps
        put(0.12 + k * 0.21, lp(noise(0.08), 30) * np.exp(-tt(0.08) * 60), 0.45)
    doors(T_CLOSE1)
    click(T_PRESS1)
    # the drop: lurch + rattling rumble + wind
    boom(T_FALL, 0.6, 50)
    d = T_JOLT - T_FALL
    x = tt(d)
    rumble = lp(noise(d), 60) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * x)) * np.clip(x / 0.2, 0, 1)
    put(T_FALL, rumble, 0.9)
    put(T_FALL, lp(noise(d), 6) * np.clip(x / d, 0, 1) ** 2, 0.12)
    whoosh(SHAFT[0] - 0.1, 1.0, 0.5)
    whoosh(SHAFT[1] - 0.1, 0.4, 0.3)
    boom(T_JOLT, 1.0, 70)
    ding(T_DING)
    doors(T_DING + 0.05)
    whoosh(STORE[0] - 0.15, 0.5, 0.3)
    whoosh(STORE[1] - 0.1, 0.4, 0.2)
    # glitch: bit-crushed bursts + low drone
    for k in range(6):
        g = np.sign(np.sin(2 * np.pi * rng.uniform(200, 900) * tt(0.05))) * 0.25
        put(T_GLITCH + k * 0.07, g)
    x = tt(4.2)
    put(12.8, np.sin(2 * np.pi * 55 * x) * np.clip(x / 0.5, 0, 1) * np.clip((4.2 - x) / 0.5, 0, 1), 0.25)
    for k in range(7):  # heartbeat under Theo's panic
        tk = 13.0 + k * 0.55
        put(tk, np.sin(2 * np.pi * 50 * tt(0.15)) * np.exp(-tt(0.15) * 25), 0.6)
        put(tk + 0.18, np.sin(2 * np.pi * 45 * tt(0.15)) * np.exp(-tt(0.15) * 25), 0.4)
    click(T_PRESS2)
    doors(T_CLOSE2 - 0.1)
    ding(T_OPEN2 - 0.05, 0.35)
    # "dun dun DUNNN"
    for k, (t0, f, d) in enumerate(((18.05, 110, 0.35), (18.5, 104, 0.35), (19.0, 82, 1.3))):
        x = tt(d)
        saw = sum(np.sin(2 * np.pi * f * h * x) / h for h in range(1, 7))
        put(t0, saw * np.exp(-x * (1.5 if k == 2 else 5)) * np.clip(x / 0.02, 0, 1), 0.22)
    put(T_FAINT + 0.35, lp(noise(0.25), 25) * np.exp(-tt(0.25) * 14), 0.9)  # Theo hits the wall
    x = tt(0.5)
    put(T_FAINT + 0.4, np.sin(2 * np.pi * (900 - 600 * x) * x) * np.exp(-x * 5), 0.12)  # cartoon slide whistle
    boom(T_PUSH, 0.8, 55)
    whoosh(T_LOGO - 0.2, 0.5, 0.3)
    x = tt(0.8)
    put(T_LOGO + 0.1, np.sin(2 * np.pi * 1318 * x) * np.exp(-x * 4), 0.15)
    return out


def mix(path):
    n = int((END + 0.2) * SR)
    voice = np.zeros(n, np.float32)
    for k, t0 in VO.items():
        a = load(os.path.join(HERE, "vo", k + ".wav"))
        s_ = voice[int(t0 * SR):int(t0 * SR) + len(a)]
        s_ += a[:len(s_)] * (1.0 if k.startswith("n") else 1.08)
    t_ = np.arange(n) / SR
    # elevator muzak until the doors open, wobbling while they fall
    mz = muzak(T_DING)
    mz *= np.where(np.arange(len(mz)) / SR > T_FALL, 0.6, 1.0).astype(np.float32)
    music = np.zeros(n, np.float32)
    music[:len(mz)] += mz * 1.6
    # then VYZEE kicks in on its first beat when the store is revealed; drops out for the twist
    song = load(os.path.join(ROOT, "assets", "music.m4a"))
    a = int((4.41 - 0.0) * SR)
    seg_ = song[a:a + n - int(T_DING * SR)]
    music[int(T_DING * SR):int(T_DING * SR) + len(seg_)] += seg_ * 0.5
    mask = np.ones(n, np.float32)
    mask *= np.clip((T_CLOSE2 + 0.1 - t_) / 0.15, 0, 1) + np.clip((t_ - T_PUSH) / 0.05, 0, 1)
    mask = np.clip(mask, 0, 1)
    act = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(int(0.25 * SR)) / (0.25 * SR), "same")
    duck = 1.0 - 0.6 * np.clip(act * 3, 0, 1)
    fade = np.clip((END - t_) / 1.2, 0, 1)
    out = voice + music * mask * duck * fade + sfx_track(n)
    out = np.tanh(out * 1.1) * 0.9
    sf.write(path, out, SR)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        frame(float(sys.argv[2])).write_to_png(sys.argv[3])
        sys.exit()
    if len(sys.argv) > 2 and sys.argv[1] == "--sheet":
        from PIL import Image
        ims = []
        for t in [float(x) for x in sys.argv[2].split(",")]:
            s_ = frame(t)
            im = Image.frombuffer("RGBA", (W, H), bytes(s_.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
            ims.append(im.resize((W // 3, H // 3)))
        cols = 4
        sheet = Image.new("RGB", (cols * W // 3, ((len(ims) + cols - 1) // cols) * H // 3))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * W // 3, (i // cols) * H // 3))
        sheet.save(sys.argv[3], quality=85)
        sys.exit()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    nf = int(END * FPS)
    tmp = tempfile.mkdtemp()
    parts = 4
    ranges = [(nf * i // parts, nf * (i + 1) // parts, os.path.join(tmp, f"p{i}.mp4")) for i in range(parts)]
    with Pool(parts) as pool:
        files = pool.map(render_range, ranges)
    with open(os.path.join(tmp, "list.txt"), "w") as f:
        for p in files:
            f.write(f"file '{p}'\n")
    wav = os.path.join(tmp, "mix.wav")
    mix(wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", OUT], check=True)
    print("wrote", OUT)
