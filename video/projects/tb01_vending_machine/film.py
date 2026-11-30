"""TaleBros #1 - "The Anything Machine" (9:16, ~23 s).

python3 projects/tb01_vending_machine/voices.py      # once: record the voice lines (free Kokoro)
python3 projects/tb01_vending_machine/film.py         # render frames + mix audio -> output/TaleBros_01_Anything_Machine_9x16.mp4
python3 projects/tb01_vending_machine/film.py --still 5.6 /tmp/f.png   # one frame for checking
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
END = 23.0
OUT = os.path.join(ROOT, "output", "TaleBros_01_Anything_Machine_9x16.mp4")

# ------------------------------------------------------------------ timeline (seconds)
VO = {  # line id -> start time (durations come from vo/durations.json)
    "n1": 0.25, "rex1": 4.0, "jax1": 5.95, "theo1": 8.25, "jax2": 11.2, "theo2": 12.75, "n2": 16.45,
}
DUR = json.load(open(os.path.join(HERE, "vo", "durations.json")))
SPEAKER = {"rex1": "rex", "jax1": "jax", "theo1": "theo", "jax2": "jax", "theo2": "theo"}
TEXT = {"rex1": "Watch this.", "jax1": "We're rich!", "theo1": "Whatever you do... don't press that.",
        "jax2": "Already did.", "theo2": "JAX!",
        "n1": "Three bros found a vending machine that can give you anything.",
        "n2": "They got unlimited money. Unfortunately... they also got unlimited problems."}
SHOTS = [0.0, 3.9, 5.35, 8.0, 10.85, 12.0, 16.2, END]
T_MONEY = 5.0      # Rex presses MONEY
T_CASH = 5.35      # cash bursts out
T_PRESS = 10.98    # Jax slams UNLIMITED MONEY
T_DROP = 12.0      # machine erupts (music drop)
T_THUMB = 20.9     # Jax's thumbs-up pops out of the pile
T_LOGO = 21.75

GROUND = 1510      # feet line
SLOT = (215, 1385)
BTN_MONEY = (405, 1052)
BTN_UNL = (405, 1192)


def shot(t):
    for i in range(len(SHOTS) - 1):
        if t < SHOTS[i + 1]:
            return i, (t - SHOTS[i]) / (SHOTS[i + 1] - SHOTS[i])
    return len(SHOTS) - 2, 1.0


# ------------------------------------------------------------------ mouth sync from the voice wavs
ENV = {}
for k in VO:
    a, sr = sf.read(os.path.join(HERE, "vo", k + ".wav"), dtype="float32")
    hop = sr // FPS
    rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
    ENV[k] = np.clip(rms / (rms.max() + 1e-6) * 1.4, 0, 1)


def talk(who, t):
    for k, sp in SPEAKER.items():
        if sp == who and VO[k] <= t < VO[k] + DUR[k]:
            i = int((t - VO[k]) * FPS)
            return float(ENV[k][min(i, len(ENV[k]) - 1)])
    return 0.0


# ------------------------------------------------------------------ camera
CAMS = [  # per shot: (cx, cy, zoom) at start and end
    ((300, 900, 1.45), (575, 1070, 0.97)),
    ((440, 1080, 1.5), (420, 1070, 1.85)),
    ((560, 1150, 1.08), (600, 1130, 1.18)),
    ((520, 1110, 1.45), (450, 1150, 2.05)),
    ((520, 1150, 1.62), (530, 1140, 1.78)),
    ((560, 1170, 1.05), (560, 1130, 1.15)),
    ((800, 1130, 1.8), (700, 1060, 1.22)),
]


def camera(t):
    i, u = shot(t)
    (x0, y0, z0), (x1, y1, z1) = CAMS[i]
    if i == 6:
        u = ease(min(1.0, (t - SHOTS[6]) / 4.3))
    else:
        u = ease(u) * 0.85 + u * 0.15
    cx, cy, z = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u
    sh = 0.0
    if T_CASH <= t < T_CASH + 0.35:
        sh = 10 * (1 - (t - T_CASH) / 0.35)
    if T_DROP <= t < 16.2:
        sh = max(sh, 26 * math.exp(-(t - T_DROP) * 2.2) + 5)
    if 16.2 <= t:
        sh = 3.5
    sx = sh * math.sin(t * 91.0) * math.cos(t * 13.0)
    sy = sh * math.cos(t * 77.0)
    return cx + sx / z, cy + sy / z, z


def to_screen(cam, x, y):
    cx, cy, z = cam
    return (x - cx) * z + W / 2, (y - cy) * z + H / 2


# ------------------------------------------------------------------ static background (prerendered)
BG_X0, BG_Y0, BG_W, BG_H, BG_S = -700, -300, 2500, 3100, 1.4
_bg = None


def background():
    global _bg
    if _bg is not None:
        return _bg
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, int(BG_W * BG_S), int(BG_H * BG_S))
    c = cairo.Context(s)
    c.scale(BG_S, BG_S)
    c.translate(-BG_X0, -BG_Y0)
    hz = 1215
    g = cairo.LinearGradient(0, BG_Y0, 0, hz)
    for o, col in ((0, "#2a1d45"), (0.38, "#5b3a6e"), (0.68, "#b4566a"), (0.86, "#e7824e"), (1, "#f4b25e")):
        g.add_color_stop_rgb(o, *rgb(col))
    c.rectangle(BG_X0, BG_Y0, BG_W, hz - BG_Y0 + 2)
    c.set_source(g)
    c.fill()
    # sun glow
    rg = cairo.RadialGradient(820, hz - 30, 10, 820, hz - 30, 520)
    rg.add_color_stop_rgba(0, 1, 0.86, 0.55, 0.95)
    rg.add_color_stop_rgba(0.25, 1, 0.7, 0.4, 0.45)
    rg.add_color_stop_rgba(1, 1, 0.6, 0.4, 0)
    c.set_source(rg)
    c.paint()
    c.arc(820, hz - 10, 70, math.pi, 2 * math.pi)
    c.set_source_rgb(*rgb("#ffd88a"))
    c.fill()
    # streaky clouds
    rng = np.random.default_rng(3)
    for _ in range(26):
        x, y = rng.uniform(BG_X0, BG_X0 + BG_W), rng.uniform(150, 1000)
        w, h = rng.uniform(140, 420), rng.uniform(16, 34)
        col = "#e98a6a" if y > 650 else "#8a5a8a"
        rrect(c, x, y, w, h, h / 2)
        c.set_source_rgba(*rgb(col), 0.55)
        c.fill()
        rrect(c, x + w * 0.2, y + h * 0.6, w * 0.7, h * 0.45, h / 4)
        c.set_source_rgba(*rgb("#ffb27a" if y > 650 else "#b0709a"), 0.4)
        c.fill()
    # far mesas
    for layer, (col, base, amp, seed) in enumerate((("#7a3f5c", hz + 4, 150, 1), ("#55304c", hz + 8, 90, 2))):
        r = np.random.default_rng(seed)
        c.move_to(BG_X0, base)
        x = BG_X0
        while x < BG_X0 + BG_W:
            w = r.uniform(120, 340)
            h = r.uniform(0.2, 1.0) * amp if r.random() < 0.55 else r.uniform(5, 25)
            c.line_to(x + 30, base - h)
            c.line_to(x + w - 30, base - h)
            c.line_to(x + w, base)
            x += w
        c.line_to(BG_X0 + BG_W, base + 10)
        c.line_to(BG_X0, base + 10)
        c.close_path()
        c.set_source_rgb(*rgb(col))
        c.fill()
    # ground
    g = cairo.LinearGradient(0, hz, 0, BG_Y0 + BG_H)
    for o, col in ((0, "#8a4c3a"), (0.12, "#6e3d30"), (0.4, "#4a2a24"), (1, "#2a1816")):
        g.add_color_stop_rgb(o, *rgb(col))
    c.rectangle(BG_X0, hz, BG_W, BG_Y0 + BG_H - hz)
    c.set_source(g)
    c.fill()
    # road
    c.move_to(BG_X0, 1440)
    c.line_to(BG_X0 + BG_W, 1440)
    c.line_to(BG_X0 + BG_W, 1660)
    c.line_to(BG_X0, 1660)
    c.close_path()
    c.set_source_rgb(*rgb("#3c2522"))
    c.fill()
    for x in range(BG_X0, BG_X0 + BG_W, 170):
        rrect(c, x, 1546, 90, 10, 5)
        c.set_source_rgba(*rgb("#e8b35e"), 0.55)
        c.fill()
    # cacti + rocks silhouettes
    for (x, y, sc) in ((-260, hz + 40, 0.9), (980, hz + 30, 0.7), (1350, hz + 60, 1.1), (-520, hz + 70, 1.2)):
        c.save()
        c.translate(x, y)
        c.scale(sc, sc)
        c.set_source_rgb(*rgb("#2e1a22"))
        rrect(c, -16, -170, 32, 175, 16)
        c.fill()
        rrect(c, -62, -120, 22, 70, 11)
        c.fill()
        rrect(c, -62, -62, 60, 20, 10)
        c.fill()
        rrect(c, 40, -140, 22, 80, 11)
        c.fill()
        rrect(c, 4, -80, 58, 20, 10)
        c.fill()
        c.restore()
    for (x, y, rx) in ((-120, 1745, 60), (1030, 1790, 90), (640, 1880, 50), (1500, 1720, 70)):
        ellipse(c, x, y, rx, rx * 0.45)
        c.set_source_rgb(*rgb("#2a1716"))
        c.fill()
    for _ in range(120):
        x, y = rng.uniform(BG_X0, BG_X0 + BG_W), rng.uniform(hz + 20, BG_Y0 + BG_H)
        ellipse(c, x, y, rng.uniform(2, 6), rng.uniform(1, 3))
        c.set_source_rgba(0.1, 0.05, 0.05, 0.35)
        c.fill()
    _bg = s
    return s


# ------------------------------------------------------------------ the pile of money
_pile = None


def pile_texture():
    global _pile
    if _pile is not None:
        return _pile
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, BG_W, BG_H)
    c = cairo.Context(s)
    c.translate(-BG_X0, -BG_Y0)
    c.set_source_rgb(*rgb("#3f8a39"))
    c.paint()
    rng = np.random.default_rng(7)
    for _ in range(5200):
        x, y = rng.uniform(BG_X0, BG_X0 + BG_W), rng.uniform(560, BG_Y0 + BG_H)
        tb.draw_bill(c, x, y, rng.uniform(-0.9, 0.9), rng.uniform(0.9, 1.2), int(rng.integers(0, 3)))
    _pile = s
    return s


def pile_final(x):
    y = 1042 - 165 * math.exp(-((x - 230) / 330) ** 2)
    y += 140 * math.exp(-((x - 760) / 62) ** 4)         # hollow where Theo's face pokes out
    y += 95 * math.exp(-((x - 930) / 55) ** 4)          # ...and Rex's
    y += 230 / (1 + math.exp(-(x - 1300) / 110))        # slope down on the far right
    y += 230 / (1 + math.exp((x + 380) / 110))          # and on the far left
    return y


def pile_surface(x, t):
    if t < T_DROP + 0.25:
        return None
    p = ease((t - T_DROP - 0.25) / 3.7)
    base = GROUND + 30
    y = base + (pile_final(x) - base) * p
    if t > 16.2:  # keeps growing near the machine
        y -= 210 * ease((t - 16.2) / 5.0) * math.exp(-((x - 230) / 240) ** 2)
    calm = 1 - 0.8 * (math.exp(-((x - 760) / 70) ** 2) + math.exp(-((x - 930) / 60) ** 2))
    return y + (9 * math.sin(x / 31.0 + t * 3) + 6 * math.sin(x / 13.0)) * p * calm


def draw_pile(c, t):
    xs = np.arange(BG_X0, BG_X0 + BG_W + 1, 12)
    ys = [pile_surface(float(x), t) for x in xs]
    if ys[0] is None:
        return
    c.move_to(xs[0], ys[0])
    for x, y in zip(xs[1:], ys[1:]):
        c.line_to(x, y)
    c.line_to(xs[-1], BG_Y0 + BG_H)
    c.line_to(xs[0], BG_Y0 + BG_H)
    c.close_path()
    path = c.copy_path()
    c.save()
    c.clip()
    c.set_source_surface(pile_texture(), BG_X0, BG_Y0)
    c.paint()
    c.restore()
    c.new_path()
    c.move_to(xs[0], ys[0])
    for x, y in zip(xs[1:], ys[1:]):
        c.line_to(x, y)
    c.set_source_rgb(*INK)
    c.set_line_width(6)
    c.stroke()
    # loose bills lying on the surface
    rng = np.random.default_rng(11)
    for i in range(70):
        x = rng.uniform(BG_X0, BG_X0 + BG_W)
        y = pile_surface(x, t)
        if t > 14 and (abs(x - 760) < 80 or abs(x - 930) < 70):
            continue
        tb.draw_bill(c, x, y + 16, rng.uniform(-0.6, 0.6) + 0.1 * math.sin(t * 4 + i), 1.05, i % 3)


# ------------------------------------------------------------------ the vending machine
def draw_machine(c, t):
    alarm = t >= T_DROP
    jit = (6 * math.sin(t * 83) if alarm else 0, 4 * math.cos(t * 71) if alarm else 0)
    c.save()
    c.translate(*jit)
    # glow halo
    pulse = 0.8 + 0.2 * math.sin(t * 6)
    rg = cairo.RadialGradient(260, 1080, 60, 260, 1080, 520)
    col = (1, 0.2, 0.2) if alarm and int(t * 6) % 2 else (0.35, 0.95, 1.0)
    rg.add_color_stop_rgba(0, *col, 0.55 * pulse)
    rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg)
    c.arc(260, 1080, 520, 0, 2 * math.pi)
    c.fill()
    # shadow
    ellipse(c, 265, 1515, 240, 26)
    c.set_source_rgba(0, 0, 0, 0.4)
    c.fill()
    # siren on top
    if alarm:
        rrect(c, 215, 705, 90, 26, 8)
        fs(c, rgb("#3a3a40"), 5)
        c.arc(260, 705, 40, math.pi, 2 * math.pi)
        c.close_path()
        fs(c, rgb("#ff3b2f") if int(t * 8) % 2 else rgb("#b0201a"), 5)
        a = t * 9
        for k in (0, math.pi):
            c.move_to(260, 690)
            c.arc(260, 690, 420, a + k - 0.25, a + k + 0.25)
            c.close_path()
            c.set_source_rgba(1, 0.25, 0.2, 0.28)
            c.fill()
    # body
    rrect(c, 60, 735, 420, 780, 26)
    fs(c, rgb("#1c6874"), 8)
    rrect(c, 410, 745, 60, 760, 18)
    c.set_source_rgb(*rgb("#14505a"))
    c.fill()
    # header sign
    flick = 1.0 if t > 0.5 or int(t * 20) % 3 else 0.3
    rrect(c, 82, 755, 376, 112, 18)
    fs(c, rgb("#10363d"), 6)
    c.select_font_face(tb.FONT)
    c.set_font_size(74)
    tw = c.text_extents("ANYTHING").x_advance
    for lw, a in ((22, 0.25), (12, 0.45)):
        c.move_to(270 - tw / 2, 838)
        c.text_path("ANYTHING")
        c.set_source_rgba(1, 0.85, 0.3, a * flick)
        c.set_line_width(lw)
        c.stroke()
    c.move_to(270 - tw / 2, 838)
    c.set_source_rgba(1, 0.93, 0.55, flick)
    c.show_text("ANYTHING")
    # window with odd items
    rrect(c, 88, 890, 252, 420, 14)
    fs(c, rgb("#9fd8e0"), 6)
    for sy in (1030, 1170, 1300):
        c.move_to(92, sy)
        c.line_to(336, sy)
        c.set_source_rgb(*INK)
        c.set_line_width(5)
        c.stroke()
    items(c)
    c.move_to(110, 905)
    c.line_to(170, 905)
    c.line_to(110, 1000)
    c.close_path()
    c.set_source_rgba(1, 1, 1, 0.35)
    c.fill()
    # button panel
    rrect(c, 352, 890, 106, 420, 12)
    fs(c, rgb("#2d3238"), 6)
    for i, (lab, colr) in enumerate((("PIZZA", "#f0a63a"), ("FAME", "#c77dff"), ("MONEY", "#5fcf5a"))):
        y = 935 + i * 58
        lit = lab == "MONEY" and T_MONEY <= t < T_MONEY + 0.5
        pressed = lab == "MONEY" and T_MONEY <= t < T_MONEY + 0.15
        rrect(c, 362, y - 18 + (3 if pressed else 0), 86, 40, 9)
        fs(c, rgb("#ffffff") if lit else rgb(colr), 4.5)
        c.set_font_size(19)
        w = c.text_extents(lab).x_advance
        c.move_to(405 - w / 2, y + 9 + (3 if pressed else 0))
        c.set_source_rgb(*INK)
        c.show_text(lab)
    # UNLIMITED MONEY: hazard frame, red dome under a glass cover
    rrect(c, 360, 1112, 90, 130, 10)
    fs(c, rgb("#f6c42a"), 4.5)
    c.save()
    rrect(c, 360, 1112, 90, 130, 10)
    c.clip()
    for k in range(-6, 12):
        c.move_to(360 + k * 18, 1112)
        c.line_to(360 + k * 18 + 9, 1112)
        c.line_to(360 + k * 18 - 121, 1242)
        c.line_to(360 + k * 18 - 130, 1242)
        c.close_path()
        c.set_source_rgb(*INK)
        c.fill()
    c.restore()
    rrect(c, 368, 1120, 74, 114, 8)
    fs(c, rgb("#2d3238"), 3)
    c.set_font_size(15)
    for j, lab in enumerate(("UNLIMITED", "MONEY")):
        w = c.text_extents(lab).x_advance
        c.move_to(405 - w / 2, 1140 + j * 17)
        c.set_source_rgb(*rgb("#ff5a4a"))
        c.show_text(lab)
    pressed = T_PRESS <= t < T_PRESS + 0.25
    glow = 0.5 + 0.5 * math.sin(t * 7)
    c.arc(405, BTN_UNL[1] + 8 + (5 if pressed else 0), 25 + 10 * glow, 0, 2 * math.pi)
    c.set_source_rgba(1, 0.2, 0.15, 0.25 * glow)
    c.fill()
    c.arc(405, BTN_UNL[1] + 14 + (5 if pressed else 0), 24, math.pi, 2 * math.pi)
    c.close_path()
    fs(c, rgb("#e8281e"), 4.5)
    ellipse(c, 397, BTN_UNL[1] + 2 + (5 if pressed else 0), 7, 4, -20)
    c.set_source_rgba(1, 1, 1, 0.7)
    c.fill()
    # glass cover: closed, then flipped up by Jax
    opened = ease((t - (T_PRESS - 0.25)) / 0.15) if t > T_PRESS - 0.25 else 0.0
    c.save()
    c.translate(405, 1170)
    c.scale(1, 1 - 1.6 * opened)
    rrect(c, -34, 0, 68, 50, 8)
    c.set_source_rgba(0.75, 0.95, 1, 0.35)
    c.fill_preserve()
    c.set_source_rgb(*INK)
    c.set_line_width(4)
    c.stroke()
    c.restore()
    # coin slot + dispenser flap
    rrect(c, 382, 1262, 46, 26, 6)
    fs(c, rgb("#555b63"), 4)
    rrect(c, 100, 1345, 230, 90, 14)
    fs(c, rgb("#0b1f24"), 6)
    flap = 0.0
    if T_CASH <= t < T_CASH + 0.8 or t >= T_DROP:
        flap = 1.0
    c.save()
    c.translate(215, 1345)
    c.scale(1, 1 - 0.75 * flap)
    rrect(c, -110, 0, 220, 60, 10)
    fs(c, rgb("#2a7d89"), 5)
    c.restore()
    c.restore()


def items(c):
    def duck(x, y):
        ellipse(c, x, y, 26, 18)
        fs(c, rgb("#f6d32a"), 4)
        c.arc(x + 16, y - 20, 13, 0, 2 * math.pi)
        fs(c, rgb("#f6d32a"), 4)
        poly(c, [(x + 27, y - 22), (x + 40, y - 18), (x + 27, y - 15)])
        fs(c, rgb("#f08a2a"), 3)

    def crown(x, y):
        poly(c, [(x - 30, y + 14), (x - 32, y - 18), (x - 16, y - 2), (x, y - 24), (x + 16, y - 2),
                 (x + 32, y - 18), (x + 30, y + 14)])
        fs(c, rgb("#f6c42a"), 4)

    def rocket(x, y):
        ellipse(c, x, y - 4, 14, 32)
        fs(c, rgb("#eeeeee"), 4)
        c.arc(x, y - 10, 6, 0, 2 * math.pi)
        fs(c, rgb("#5ab4ff"), 3)
        poly(c, [(x - 14, y + 14), (x - 24, y + 30), (x - 8, y + 24)])
        fs(c, rgb("#e8281e"), 3)
        poly(c, [(x + 14, y + 14), (x + 24, y + 30), (x + 8, y + 24)])
        fs(c, rgb("#e8281e"), 3)

    def burger(x, y):
        c.arc(x, y - 4, 26, math.pi, 2 * math.pi)
        c.close_path()
        fs(c, rgb("#e2a04a"), 4)
        rrect(c, x - 28, y - 2, 56, 10, 4)
        fs(c, rgb("#6b3a1e"), 3)
        rrect(c, x - 26, y + 9, 52, 10, 4)
        fs(c, rgb("#e2a04a"), 3)

    def gem(x, y):
        poly(c, [(x - 22, y - 8), (x - 10, y - 22), (x + 10, y - 22), (x + 22, y - 8), (x, y + 20)])
        fs(c, rgb("#7ef0ff"), 4)

    def cashbag(x, y):
        ellipse(c, x, y + 4, 24, 22)
        fs(c, rgb("#c9a46a"), 4)
        c.select_font_face(tb.FONT)
        c.set_font_size(24)
        c.move_to(x - 7, y + 14)
        c.set_source_rgb(*rgb("#3f8a39"))
        c.show_text("$")

    for f, x, y in ((duck, 140, 1005), (crown, 225, 1010), (rocket, 300, 1000), (burger, 140, 1145),
                    (gem, 220, 1145), (cashbag, 295, 1142), (crown, 150, 1282), (duck, 225, 1280),
                    (gem, 300, 1280)):
        f(x, y)


# ------------------------------------------------------------------ flying money
RNG = np.random.default_rng(5)
BURST = [dict(vx=RNG.uniform(120, 760), vy=RNG.uniform(-1250, -500), r0=RNG.uniform(0, 6),
              w=RNG.uniform(-8, 8), land=GROUND + RNG.uniform(-30, 30), sh=int(RNG.integers(0, 3)),
              d=RNG.uniform(0, 0.35)) for _ in range(46)]
RAIN = [dict(x=RNG.uniform(380, 1080), d=RNG.uniform(0, 2.2), sp=RNG.uniform(260, 420),
             ph=RNG.uniform(0, 6), sh=int(RNG.integers(0, 3))) for _ in range(36)]
GEYSER = [dict(t0=T_DROP + i * 0.011, vx=RNG.uniform(-260, 980), vy=RNG.uniform(-1900, -900),
               r0=RNG.uniform(0, 6), w=RNG.uniform(-12, 12), sh=int(RNG.integers(0, 3)))
          for i in range(int((END - T_DROP) / 0.011))]
G = 1900.0


def burst_pos(b, t):
    dt = t - T_CASH - b["d"]
    if dt < 0:
        return None
    x = SLOT[0] + b["vx"] * dt
    y = SLOT[1] + b["vy"] * dt + 0.5 * G * dt * dt
    if y >= b["land"] and b["vy"] + G * dt > 0:  # landed: rest where it hit
        tl = (-b["vy"] + math.sqrt(b["vy"] ** 2 + 2 * G * (b["land"] - SLOT[1]))) / G
        return SLOT[0] + b["vx"] * tl, b["land"], b["r0"] * 0.1, True
    return x, y, b["r0"] + b["w"] * dt, False


def draw_money_fx(c, t):
    if T_CASH <= t < T_DROP + 0.6:
        for b in BURST:
            p = burst_pos(b, t)
            if p:
                tb.draw_bill(c, p[0], p[1], p[2], 1.0, b["sh"], 1 if p[3] else math.cos(t * 9 + b["r0"]))
    if T_CASH + 0.6 <= t < 8.2:  # Rex throws cash in the air: it rains down
        for r in RAIN:
            dt = t - T_CASH - 0.6 - r["d"]
            if dt < 0:
                continue
            y = 880 + r["sp"] * dt
            if y > GROUND + 40:
                continue
            x = r["x"] + 40 * math.sin(dt * 3 + r["ph"])
            tb.draw_bill(c, x, y, 0.6 * math.sin(dt * 4 + r["ph"]), 0.95, r["sh"], math.cos(dt * 6 + r["ph"]))
    if t >= T_DROP:
        for g in GEYSER:
            dt = t - g["t0"]
            if dt < 0:
                break
            if dt > 2.2:
                continue
            s0 = pile_surface(SLOT[0], g["t0"])
            ey = SLOT[1] if s0 is None else min(SLOT[1], s0 - 10)
            x = SLOT[0] + g["vx"] * dt
            y = ey + g["vy"] * dt + 0.5 * G * dt * dt
            if g["vy"] + G * dt > 0:
                s = pile_surface(x, t)
                if (s is not None and y > s + 10) or y > GROUND + 60:
                    continue
            tb.draw_bill(c, x, y, g["r0"] + g["w"] * dt, 1.0, g["sh"], math.cos(dt * 10 + g["r0"]))


# ------------------------------------------------------------------ characters per shot
def poses(t):
    i, u = shot(t)
    P = {}
    blink = lambda off: (t + off) % 3.1 < 0.12  # noqa: E731
    if i == 0:  # walk in from the right, stop, stare
        k = ease(min(1.0, t / 1.9))
        walking = t < 1.9
        for who, x1, off in (("rex", 590, 0.0), ("theo", 775, 0.12), ("jax", 950, 0.25)):
            ph = (t - off) * 10
            P[who] = dict(x=x1 + 560 * (1 - k) + 40 * (1 - k) * (off * 4), y=GROUND,
                          walk=ph if walking else None, bob=abs(math.sin(ph)) * 10 if walking else 0,
                          la=8 + (14 * math.sin(ph) if walking else 0), ra=8 - (14 * math.sin(ph) if walking else 0),
                          look=-12)
        if t > 2.15:
            P["rex"].update(expr="shock", la=40, le=60, ra=30, re=70, look=-14)
            P["theo"].update(expr="shock", ra=150, re=30, la=10, look=-14)  # hand up to glasses
            P["jax"].update(expr="shock", la=120, le=20, ra=120, re=20, look=-14, bob=12 * abs(math.sin(t * 9)))
        P["jax"]["blink"] = blink(0.4)
    elif i == 1:  # Rex: "Watch this." and presses MONEY
        reach = ease((t - 4.55) / 0.4)
        P["rex"] = dict(x=560, y=GROUND, expr="smirk", la=60 + 66 * reach, le=40 * (1 - reach) - 8 * reach,
                        ra=20, re=60, look=-10 * reach, talk=talk("rex", t), tilt=-4)
        P["theo"] = dict(x=760, y=GROUND, expr="skeptical", arms="cross", look=-12)
        P["jax"] = dict(x=935, y=GROUND, expr="grin", la=20, ra=20, look=-14, bob=6 * abs(math.sin(t * 8)))
    elif i == 2:  # cash! celebration
        j = abs(math.sin((t - T_CASH) * 7.5))
        P["rex"] = dict(x=600, y=GROUND, expr="happy", la=150 + 20 * math.sin(t * 9), le=10, ra=150 - 20 * math.sin(t * 9),
                        re=10, hold_l="bill", hold_r="bill", bob=30 * abs(math.sin((t - T_CASH) * 6)), legs="jump")
        P["theo"] = dict(x=790, y=GROUND, expr="smile", la=40, le=90, hold_l="bill", ra=15, re=30, look=-6,
                         blink=blink(0))
        P["jax"] = dict(x=960, y=GROUND, expr="happy", la=165, le=0, ra=165, re=0, bob=70 * j,
                        legs="jump" if j > 0.2 else "stand", talk=talk("jax", t), lean=8 * math.sin(t * 7))
        if t < T_CASH + 0.35:  # first beat: jaws drop
            for w in P:
                P[w].update(expr="shock", bob=0, legs="stand")
    elif i == 3:  # Theo spots the button
        P["theo"] = dict(x=600, y=GROUND, expr="skeptical", la=100, le=6, ra=150, re=40, look=-14,
                         talk=talk("theo", t), tilt=-5)
        if t > 9.4:
            P["theo"].update(expr="angry", la=110)
        P["rex"] = dict(x=800, y=GROUND, expr="happy", la=60, le=80, hold_l="fan", ra=20, look=-8)
        P["jax"] = dict(x=965, y=GROUND, expr="grin", la=20, ra=60, re=80, hold_r="fan", look=-14)
    elif i == 4:  # Jax already pressed it
        slam = ease((t - (T_PRESS - 0.18)) / 0.18)
        P["jax"] = dict(x=520, y=GROUND, expr="grin", la=175 - 50 * slam, le=-20 * (1 - slam), ra=20,
                        talk=talk("jax", t), look=10 if t > 11.15 else -10, tilt=6)
        P["theo"] = dict(x=735, y=GROUND, expr="shock" if t > T_PRESS else "angry", la=20, ra=150, re=40,
                         look=-14, tilt=-4)
        P["rex"] = dict(x=920, y=GROUND, expr="shock", la=40, ra=40, look=-14)
    else:  # eruption, burial, aftermath
        ph = t - T_DROP
        P["jax"] = dict(x=560, y=GROUND, expr="happy" if ph > 1.5 else "grin", la=150 + 25 * math.sin(t * 8),
                        ra=150 - 25 * math.sin(t * 8), re=20, hold_l="bill", bob=8 * abs(math.sin(t * 7)))
        theo_exp = "angry" if ph < 2.2 else "panic"
        P["theo"] = dict(x=760, y=GROUND, expr=theo_exp, la=110, le=10, ra=40 + 30 * math.sin(t * 11), re=40,
                         look=-14, talk=talk("theo", t), tilt=-6)
        rex_exp = "happy" if ph < 1.6 else "panic"
        P["rex"] = dict(x=930, y=GROUND, expr=rex_exp, la=160 + 15 * math.sin(t * 10), ra=160 - 15 * math.sin(t * 10),
                        re=15, look=-8)
        if i == 6:  # buried: only faces left
            P["theo"] = dict(x=760, y=GROUND, expr="deadpan", la=0, ra=0, look=-6 if t < 19 else 6,
                             blink=18.9 < t < 19.05 or 20.4 < t < 20.55)
            P["rex"] = dict(x=930, y=GROUND, expr="shock", la=0, ra=0)
    return P


def draw_thumb(c, t):
    """Jax's hand pops out of the pile and waves a fistful of cash."""
    k = back_out((t - T_THUMB) / 0.35, 2.4)
    if t < T_THUMB:
        return
    base = pile_surface(650, t) + 30
    c.save()
    c.translate(650, base)
    c.scale(1.7, 1.7)
    c.rotate(0.28 * math.sin((t - T_THUMB) * 7))  # waving
    top = -80 * k
    tb.limb(c, [(0, 0), (0, top + 20)], 34, tb.LOOKS["jax"]["top"])
    tb.limb(c, [(0, top + 40), (0, top + 32)], 36, tb.LOOKS["jax"]["top_sh"], 8)
    wave = math.sin((t - T_THUMB) * 14)  # one big bill flapping like a flag
    tb.draw_bill(c, 40, top - 8, -0.15 + 0.2 * wave, 1.35, 2, 0.75 + 0.25 * wave)
    tb.draw_hand(c, 0, top)
    c.restore()


# ------------------------------------------------------------------ UI layer (screen space)
def narr_caption(c, key, t):
    t0, d = VO[key], DUR[key]
    if not (t0 - 0.1 <= t < min(T_LOGO, t0 + d + (0.35 if key == "n1" else 0.9))):
        return
    words = TEXT[key].upper().split()
    lines = tb.wrap(c, words, 84, 920)
    total = sum(len(w) for w in words)
    acc, starts = 0, []
    for w in words:  # word reveal timed by characters
        starts.append(t0 + d * 0.95 * acc / total)
        acc += len(w)
    y = 330 if key == "n1" else 300
    n = 0
    for line in lines:
        widths = [tb.text_size(c, w + " ", 84)[0] for w in line]
        x = W / 2 - (sum(widths) - tb.text_size(c, " ", 84)[0]) / 2
        for w, ww in zip(line, widths):
            st = starts[n]
            n += 1
            if t < st:
                x += ww
                continue
            pop = max(0.01, back_out((t - st) / 0.18, 2.5))
            hot = w.strip(".,").startswith(("ANYTHING", "UNLIMITED", "PROBLEMS"))
            col = rgb("#ffd23a") if hot else (1, 1, 1)
            c.save()
            c.translate(x + ww / 2, y - 28)
            c.scale(pop, pop)
            tb.outlined_text(c, w, 0, 28, 84, col, INK, 16)
            c.restore()
            x += ww
        y += 96


def ui(c, t, cam, P):
    narr_caption(c, "n1", t)
    narr_caption(c, "n2", t)
    for k, who in SPEAKER.items():
        t0, d = VO[k], DUR[k]
        if t0 - 0.05 <= t < t0 + d + 0.55 and who in P:
            hx, hy = tb.to_world(P[who], (0, -480))
            sx, sy = to_screen(cam, hx, hy)
            side = 1 if sx < W / 2 else -1
            size = 92 if k == "theo2" else 62
            tb.speech_bubble(c, TEXT[k], sx, sy, side, (t - t0 + 0.05) / 0.25, size=size, maxw=600, above=120)
    if T_LOGO <= t:
        k = (t - T_LOGO) / 0.45
        c.set_source_rgba(0, 0, 0, 0.35 * min(1, k))
        c.paint()
        tb.ribbon(c, "TaleBros", W / 2, 760, rgb("#d8322a"), 132, k)
        if t > T_LOGO + 0.35:
            tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 930, 60, rgb("#ffd23a"), INK, 12)
    # flash on the drop
    if T_DROP <= t < T_DROP + 0.3:
        c.set_source_rgba(1, 1, 1, 0.85 * (1 - (t - T_DROP) / 0.3))
        c.paint()
    if T_CASH <= t < T_CASH + 0.18:
        c.set_source_rgba(1, 1, 0.8, 0.5 * (1 - (t - T_CASH) / 0.18))
        c.paint()
    # cut flash between shots (tiny white frame)
    for s in SHOTS[1:-1]:
        if s <= t < s + 1 / FPS and s not in (T_DROP,):
            c.set_source_rgba(1, 1, 1, 0.18)
            c.paint()


# ------------------------------------------------------------------ frame
def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    cam = camera(t)
    cx, cy, z = cam
    c.save()
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-cx, -cy)
    c.save()
    c.translate(BG_X0, BG_Y0)
    c.scale(1 / BG_S, 1 / BG_S)
    c.set_source_surface(background(), 0, 0)
    c.get_source().set_filter(cairo.FILTER_GOOD)
    c.paint()
    c.restore()
    draw_machine(c, t)
    P = poses(t)
    # resting bills from the first burst sit behind the characters
    if T_CASH + 0.8 <= t < T_DROP + 0.6:
        for b in BURST:
            p = burst_pos(b, t)
            if p and p[3]:
                tb.draw_bill(c, p[0], p[1], p[2], 1.0, b["sh"])
    order = ["rex", "theo", "jax"] if shot(t)[0] != 4 else ["rex", "theo", "jax"]
    for who in order:
        if who in P:
            p = dict(P[who])
            p.setdefault("talk", talk(who, t))
            tb.draw_bro(c, who, p)
    draw_money_fx(c, t)
    draw_pile(c, t)
    draw_thumb(c, t)
    c.restore()
    ui(c, t, cam, P)
    # soft vignette
    rg = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0, 0, 0, 0.45)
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


def load(path, sr=SR):
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(sr), "-ac", "1", tmp.name], check=True)
        a, _ = sf.read(tmp.name, dtype="float32")
    return a


def sfx_track(n):
    out = np.zeros(n, np.float32)
    rng = np.random.default_rng(2)
    tt = lambda d: np.arange(int(d * SR)) / SR  # noqa: E731

    def put(t0, sig, g=1.0):
        a = int(t0 * SR)
        seg = out[a:a + len(sig)]
        seg += sig[:len(seg)] * g

    def noise(d):
        return rng.standard_normal(int(d * SR)).astype(np.float32)

    def lp(x, k):
        return np.convolve(x, np.ones(k) / k, mode="same").astype(np.float32)

    # machine powers on
    x = tt(0.7)
    put(0.05, (np.sin(2 * np.pi * (180 + 500 * x) * x) * np.exp(-x * 3) * 0.25).astype(np.float32))
    # footsteps
    for k in range(9):
        x = tt(0.08)
        put(0.15 + k * 0.2, lp(noise(0.08), 30) * np.exp(-x * 60) * 0.5)
    # cartoon "huh" sting when they see it
    x = tt(0.35)
    put(2.15, (np.sin(2 * np.pi * 880 * x) * np.exp(-x * 9) * 0.18).astype(np.float32))
    # button clicks
    for t0, g in ((T_MONEY, 0.6), (T_PRESS, 1.0)):
        x = tt(0.06)
        put(t0, (np.sin(2 * np.pi * 1900 * x) * np.exp(-x * 120) * g).astype(np.float32))
        put(t0, lp(noise(0.05), 4) * np.exp(-tt(0.05) * 90) * 0.4 * g)
    # cha-ching
    x = tt(0.9)
    bell = (np.sin(2 * np.pi * 1568 * x) + 0.6 * np.sin(2 * np.pi * 2093 * x)) * np.exp(-x * 5)
    put(T_CASH + 0.05, bell.astype(np.float32) * 0.22)
    put(T_CASH - 0.04, lp(noise(0.12), 6) * np.exp(-tt(0.12) * 30) * 0.5)
    # paper flutter (bills flying)
    def flutter(t0, d, g):
        x = tt(d)
        f = lp(noise(d), 3) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * x)) * np.sin(np.pi * x / d)
        put(t0, f.astype(np.float32), g)
    flutter(T_CASH, 1.4, 0.18)
    flutter(T_CASH + 0.6, 2.0, 0.08)
    # dramatic "dun" when Theo spots the button
    x = tt(0.6)
    put(8.05, (np.sin(2 * np.pi * 98 * x) * np.exp(-x * 4) * 0.4).astype(np.float32))
    # drop: boom + nonstop money printer + siren
    x = tt(1.4)
    put(T_DROP, (np.sin(2 * np.pi * (70 - 30 * x) * x) * np.exp(-x * 2.5) * 0.9).astype(np.float32))
    put(T_DROP, lp(noise(0.5), 8) * np.exp(-tt(0.5) * 6) * 0.6)
    d = END - T_DROP
    x = tt(d)
    printer = lp(noise(d), 5) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 14 * x)))
    env = np.clip(x / 0.3, 0, 1) * np.where(x < 4.2, 1.0, 0.45) * np.clip((d - x) / 1.5, 0, 1)
    put(T_DROP, (printer * env).astype(np.float32), 0.12)
    flutter(T_DROP, d, 0.1)
    xs = tt(4.2)
    siren = np.sin(2 * np.pi * np.cumsum(650 + 250 * np.sin(2 * np.pi * 1.6 * xs)) / SR)
    put(T_DROP + 0.2, (siren * np.clip((4.2 - xs) / 0.8, 0, 1)).astype(np.float32), 0.07)
    # pop for the thumbs-up, whoosh for the logo
    x = tt(0.15)
    put(T_THUMB, (np.sin(2 * np.pi * (500 + 1800 * x) * x) * np.exp(-x * 25) * 0.4).astype(np.float32))
    flutter(T_LOGO - 0.2, 0.5, 0.25)
    x = tt(0.8)
    put(T_LOGO + 0.1, (np.sin(2 * np.pi * 1318 * x) * np.exp(-x * 4) * 0.15).astype(np.float32))
    # soft whoosh on every cut
    for s in SHOTS[1:-1]:
        if s != T_DROP:
            dd = 0.35
            put(s - 0.15, lp(noise(dd), 20) * np.sin(np.pi * tt(dd) / dd) * 0.25)
    return out


def mix(path):
    n = int((END + 0.2) * SR)
    voice = np.zeros(n, np.float32)
    for k, t0 in VO.items():
        a = load(os.path.join(HERE, "vo", k + ".wav"))
        g = 1.0 if k.startswith("n") else 1.08
        seg = voice[int(t0 * SR):int(t0 * SR) + len(a)]
        seg += a[:len(seg)] * g
    # music: "two faced" placed so its drop lands on the eruption
    song = load(os.path.join(ROOT, "assets", "music_twofaced.m4a"))
    off = int((27.67 - T_DROP) * SR)
    music = song[off:off + n]
    music = np.pad(music, (0, n - len(music)))
    act = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(int(0.25 * SR)) / (0.25 * SR), "same")
    duck = 1.0 - 0.62 * np.clip(act * 3, 0, 1)
    tt = np.arange(n) / SR
    gain = np.where(tt < T_DROP, 0.42, 0.62)
    fade = np.clip(tt / 0.4, 0, 1) * np.clip((END - tt) / 1.4, 0, 1)
    out = voice + music * gain * duck * fade + sfx_track(n)
    out = np.tanh(out * 1.1) * 0.9
    sf.write(path, out, SR)


# ------------------------------------------------------------------ main
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        frame(float(sys.argv[2])).write_to_png(sys.argv[3])
        sys.exit()
    if len(sys.argv) > 2 and sys.argv[1] == "--sheet":
        from PIL import Image
        ts = [float(x) for x in sys.argv[2].split(",")]
        ims = []
        for t in ts:
            s = frame(t)
            im = Image.frombuffer("RGBA", (W, H), bytes(s.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
            ims.append(im.resize((W // 3, H // 3)))
        cols = 4
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * W // 3, rows * H // 3))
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
