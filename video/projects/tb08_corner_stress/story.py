"""TaleBros #8 "The corner that kept cracking": timeline, workshop state (test rig + hologram stress simulation)
and the 2D performance of the bros.

Shared by scene.py (Blender: card positions, sprites for shadows, the 3D rig/hologram state) and film.py (crisp
vector bros, props, bubbles, overlays, mix). The bros stand behind the workbench at y=BRO_Y facing -Y (toward the
cameras), so screen-left is -X: Theo (left, behind the hologram projectors), Rex (middle), Jax (right).
"""
import json, math, os, sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, INK  # noqa: E402
import workshop as K  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -660, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.1, "rex1": 5.3, "theo1": 7.1, "n2": 10.5, "n3": 13.0, "jax1": 19.1, "rex2": 22.3}
SPEAKER = {"rex1": "rex", "theo1": "theo", "jax1": "jax", "rex2": "rex"}
T_RAM0, T_CONTACT, T_CRACK, T_RETRACT = 0.25, 0.7, 1.15, 1.95     # hook: the press cracks the bracket again
T_SIM0, T_SIM1 = 10.1, 17.55                                     # room dims, holograms on
T_LOAD_S, T_LOAD_R = 10.75, 13.25                                # sim loads ramp up
T_OVER, T_HCRACK = 16.15, 16.7                                   # both overloaded: the sharp one cracks
T_TEST0, T_TEST_HOLD = 17.75, 18.15                              # the rounded bracket in the real rig: holds
T_BITES = (20.75, 21.0, 21.25, 21.5)                             # Jax rounds his sandwich (music drop)
T_FACEPALM = 22.75
T_FREEZE = 24.5
T_DROP = T_BITES[0]
F_END = int(round(T_FREEZE * FPS)) - 1

SHOTS = [(0.0, "C1"), (2.4, "C2"), (5.1, "C3"), (6.9, "C4"), (8.3, "C5"), (10.2, "C6"), (12.8, "C7"), (16.0, "C8"),
         (17.6, "C9"), (18.9, "C10"), (22.0, "C11")]

POS = {"theo": (-0.78, K.BRO_Y), "rex": (0.0, K.BRO_Y + 0.2), "jax": (0.78, K.BRO_Y)}


def shot_at(t):
    n = SHOTS[0][1]
    for t0, name in SHOTS:
        if t >= t0:
            n = name
    return n


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def lerp(a, b, u):
    return a + (b - a) * u


def blink(t, *times):
    return any(0 <= t - x < 0.12 for x in times)


def ground(x, y):
    return 0.0


# ------------------------------------------------------------------ workshop state (shared with scene.py)
def pad_at(t):
    up, dn = K.PAD_UP, K.PAD_DOWN
    if t < 5.0:
        k = ease(seg(t, T_RAM0, T_CONTACT)) * (1 - ease(seg(t, T_RETRACT, T_RETRACT + 0.4)))
        return up + (dn - up) * k - 0.002 * seg(t, T_CONTACT, T_CRACK)
    k = ease(seg(t, T_TEST0, T_TEST_HOLD)) * (1 - ease(seg(t, 18.75, 19.1)))
    return up + (dn - up) * k


def gauge_at(t):
    if t < 5.0:
        return 0.1 + 0.75 * seg(t, T_CONTACT, T_CRACK) * (1 - seg(t, T_CRACK, T_CRACK + 0.25) * 0.8)
    return 0.1 + 0.85 * seg(t, T_TEST_HOLD, T_TEST_HOLD + 0.45) * (1 - seg(t, 18.75, 19.0))


def shop_state(t):
    sim = seg(t, T_SIM0, T_SIM0 + 0.35) * (1 - seg(t, T_SIM1, T_SIM1 + 0.25))
    flick = sim if sim >= 1 or sim <= 0 else (0.4 + 0.6 * ((int(t * 30) % 3) != 1)) * sim
    over = ease(seg(t, T_OVER, T_OVER + 0.5))
    return dict(pad=pad_at(t), gauge=gauge_at(t), rig="sharp" if t < 10.2 else "round",
                crack=ease(seg(t, T_CRACK, T_CRACK + 0.18)) if t < 10.2 else 0.0,
                holo_on=flick, dim=sim,
                load_sharp=ease(seg(t, T_LOAD_S, T_LOAD_S + 1.2)) + 0.2 * over,
                load_round=ease(seg(t, T_LOAD_R, T_LOAD_R + 1.2)) + 0.2 * over,
                holo_crack=ease(seg(t, T_HCRACK, T_HCRACK + 0.2)))


# ------------------------------------------------------------------ lip sync
_ENV = {}
_DUR = json.load(open(os.path.join(HERE, "vo", "durations.json")))


def _env(k):
    if k not in _ENV:
        import soundfile as sf
        a, sr = sf.read(os.path.join(HERE, "vo", k + ".wav"), dtype="float32")
        hop = sr // FPS
        rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
        _ENV[k] = np.clip(rms / (rms.max() + 1e-6) * 1.4, 0, 1)
    return _ENV[k]


def talk(who, t):
    for k, sp in SPEAKER.items():
        if sp == who and START[k] <= t < START[k] + _DUR[k]:
            e = _env(k)
            return float(e[min(int((t - START[k]) * FPS), len(e) - 1)])
    return 0.0


# ------------------------------------------------------------------ 2D props
HANDS = {}      # who -> card-unit point of interest of the held prop, set while drawing
_BASE = {}


def _mark(c, who, x, y):
    dx, dy = c.user_to_device(x, y)
    m = cairo.Matrix(*_BASE[who])
    m.invert()
    HANDS[who] = m.transform_point(dx, dy)


def draw_bracket(c, crack=True):
    """Small steel L-bracket (corner at the origin, legs up and right) with a jagged crack."""
    t, L = 16, 70
    tb.poly(c, [(0, 0), (L, 0), (L, -t), (t, -t), (t, -L), (0, -L)])
    tb.fs(c, rgb("#b9bec6"), 5)
    c.move_to(4, -L + 6)
    c.line_to(4, -6)
    c.line_to(L - 6, -6)
    c.set_source_rgba(1, 1, 1, 0.55)
    c.set_line_width(3)
    c.stroke()
    for bx, by in ((t / 2, -L + 16), (t / 2, -L + 40)):
        c.arc(bx, by, 3.5, 0, 2 * math.pi)
        c.set_source_rgb(*INK)
        c.fill()
    if crack:
        c.move_to(t, -t)
        for x, y in ((t - 4, -t + 3), (t - 2, -t + 7), (t - 8, -t + 10), (t - 7, -t + 14), (t - 13, -t + 16)):
            c.line_to(x, y)
        c.set_source_rgb(*INK)
        c.set_line_width(4)
        c.stroke()


def prop_bracket(who, ang=0.0, crack=True):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx - 20, hy + 6)
        c.rotate(math.radians(ang))
        c.scale(1.25, 1.25)
        draw_bracket(c, crack)
        _mark(c, who, 16, -16)
        c.restore()
    return f


def prop_sketch(who, ang=0.0):
    """Theo's notepad page: the bracket redrawn with a rounded inner corner, circled in red."""
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx, hy - 30)
        c.rotate(math.radians(ang))
        tb.rrect(c, -44, -60, 88, 112, 6)
        tb.fs(c, (1, 1, 1), 5)
        for k in range(5):
            c.move_to(-36, -40 + k * 20)
            c.line_to(36, -40 + k * 20)
            c.set_source_rgba(0.55, 0.75, 0.95, 0.7)
            c.set_line_width(2)
            c.stroke()
        c.move_to(-26, -44)
        c.line_to(-26, 30)
        c.line_to(28, 30)
        c.line_to(28, 18)
        c.line_to(-4, 18)
        c.curve_to(-11, 18, -14, 15, -14, 6)
        c.line_to(-14, -44)
        c.close_path()
        c.set_source_rgb(*rgb("#2a57c8"))
        c.set_line_width(4)
        c.stroke()
        c.arc(-11, 15, 15, 0, 2 * math.pi)
        c.set_source_rgb(*rgb("#d8322a"))
        c.set_line_width(4)
        c.stroke()
        c.restore()
    return f


SANDWICH = 76       # side of the square slice (card units)


def draw_sandwich(c, bites=0, rot=0.0, s=1.0):
    """3/4 view of a square sandwich centred at the origin; `bites` corners (TL, TR, BR, BL) bitten off."""
    h = SANDWICH / 2
    c.save()
    c.rotate(math.radians(rot))
    c.scale(s, s)
    c.push_group()
    tb.rrect(c, -h, -h + 16, 2 * h, 2 * h, 8)              # bottom slice
    tb.fs(c, rgb("#d9a35c"), 4)
    c.move_to(-h - 4, h + 4)                                 # lettuce wave
    for k in range(9):
        x = -h - 4 + (k + 1) * (2 * h + 8) / 9
        c.curve_to(x - 6, h + 16, x - 3, h + 16, x, h + 4)
    c.line_to(h + 4, h - 6)
    c.line_to(-h - 4, h - 6)
    c.close_path()
    tb.fs(c, rgb("#5cc33a"), 4)
    c.rectangle(-h + 2, h - 6, 2 * h - 4, 8)                 # tomato
    tb.fs(c, rgb("#e2412e"), 3)
    tb.poly(c, [(-h - 2, h - 10), (h + 2, h - 10), (h - 10, h + 4)])    # cheese
    tb.fs(c, rgb("#ffd23a"), 3)
    tb.rrect(c, -h, -h, 2 * h, 2 * h, 8)                     # top slice: crust + crumb
    tb.fs(c, rgb("#c27a34"), 5)
    tb.rrect(c, -h + 9, -h + 9, 2 * h - 18, 2 * h - 18, 6)
    c.set_source_rgb(*rgb("#f6dca6"))
    c.fill()
    for x, y in ((-12, -8), (10, 6), (-4, 14), (14, -14)):
        c.arc(x, y, 2.2, 0, 2 * math.pi)
        c.set_source_rgb(*rgb("#e2bf7e"))
        c.fill()
    c.set_operator(cairo.OPERATOR_CLEAR)
    corners = ((-h, -h), (h, -h), (h, h + 10), (-h, h + 10))
    for i in range(min(4, bites)):
        cx, cy = corners[i]
        ang = math.atan2(-cy, -cx)
        c.arc(cx, cy, 25, 0, 2 * math.pi)
        c.fill()
        for da in (-0.55, 0.0, 0.55):                        # tooth scallops along the bite edge
            c.arc(cx + 25 * math.cos(ang + da), cy + 25 * math.sin(ang + da), 6.5, 0, 2 * math.pi)
            c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    c.pop_group_to_source()
    c.paint()
    c.restore()


def bites_at(t):
    return sum(1 for b in T_BITES if t >= b)


def prop_sandwich(who, t, ang=0.0):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx + 4 * d[0], hy - 44)
        draw_sandwich(c, bites_at(t), ang, 1.2)
        _mark(c, who, 0, 0)
        c.restore()
    return f


# ------------------------------------------------------------------ performance
FWD = (0.0, -1.0)


def state(who, t):
    """-> pos (x, y), facing (dx, dy), pose dict, extras"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {}
    pos = POS[who]

    if who == "rex":
        p.update(expr="skeptical", blink=blink(t, 1.6, 4.4, 9.0, 13.6, 17.1, 21.2))
        if t < 2.4:           # watching the press, arms crossed
            p.update(arms="cross", look=14, looky=6)
            if t > T_CRACK:
                p.update(expr="angry")
        elif t < 5.1:         # examines a cracked bracket, frustrated
            p.update(expr="angry", ra=40, re=-150, la=12, le=8, look=8, looky=10,
                     hold_r=prop_bracket("rex", -10))
        elif t < 6.9:         # WHY DOES IT KEEP BREAKING?! (shakes the bracket overhead)
            k = ease(seg(t, 5.15, 5.4))
            osc = math.sin((t - 5.3) * 2 * math.pi * 4) * (5.3 < t < 6.6)
            p.update(expr="angry", ra=lerp(40, 155, k) + 8 * osc, re=lerp(-150, -30, k) - 10 * osc, la=30, le=40,
                     hold_r=prop_bracket("rex", -10 + 15 * osc), bob=7 * abs(osc), lean=-3 * k)
        elif t < T_SIM0:      # listens to Theo
            p.update(arms="cross", look=-14, looky=4)
            if t > 8.2:
                p.update(expr="neutral")
        elif t < 17.6:        # the simulation: watches, impressed despite himself
            p.update(expr="neutral", look=-18, looky=10, la=20, le=30, ra=20, re=30)
            if t > T_HCRACK:
                p.update(expr="shock", sweat=1 if t < 17.2 else 0)
        elif t < 18.9:        # the rounded bracket holds in the real rig
            p.update(expr="skeptical", look=14, looky=10, arms="cross")
            if t > T_TEST_HOLD + 0.2:
                p.update(expr="shock", arms=None, la=40, le=60, ra=40, re=60)
        elif t < 22.0:        # watches Jax and his sandwich
            p.update(expr="skeptical", look=18, looky=2, arms="cross")
            if t > T_BITES[0]:
                p.update(expr="shock" if t < 21.6 else "deadpan")
        else:                 # That's not what he meant.
            k = ease(seg(t, 22.25, 22.45))
            p.update(expr="deadpan", ra=lerp(10, 72, k), re=lerp(6, 30, k), la=12, le=8, look=16, tilt=4 * k)
        return pos, FWD, p, ex

    if who == "jax":
        p.update(expr="grin", blink=blink(t, 2.9, 7.7, 14.8, 19.0))
        hold = lambda ang=0: prop_sandwich("jax", t, ang)  # noqa: E731
        p.update(la=30, le=-120, hold_l=hold())
        if t < 2.4:
            p.update(look=-14, looky=6, expr="smile")
            if t > T_CRACK:
                p.update(expr="shock")
        elif t < 5.1:
            p.update(look=-10, expr="smile")
        elif t < 6.9:
            p.update(look=-18, expr="neutral")
        elif t < T_SIM0:
            p.update(look=-20, expr="neutral", looky=2)
        elif t < 17.6:        # the hologram: amazed
            p.update(expr="happy" if t < T_HCRACK else "shock", look=-20, looky=10)
        elif t < 18.9:
            p.update(expr="shock", look=-12, looky=10)
        elif t < 20.55:       # looks at his square sandwich... So I need rounded corners?
            k = ease(seg(t, 18.95, 19.2))
            p.update(la=lerp(40, 150, k), le=lerp(-150, -40, k), look=-14, looky=-4, expr="skeptical")
            if t > 19.15:
                p.update(expr="smile", tilt=-5)
        elif t < 21.7:        # chomp chomp chomp chomp
            p.update(la=150, le=100, hold_l=None, expr="happy", puff=t > T_BITES[0] + 0.05, look=0)
            ex["bite"] = True
        else:                 # proud: holds up the "rounded" sandwich, chewing
            k = ease(seg(t, 21.7, 21.95))
            chew = abs(math.sin(t * 9))
            p.update(la=lerp(150, 155, k), le=lerp(100, -30, k), hold_l=hold(8 * math.sin(t * 3)), expr="happy",
                     puff=True, bob=4 * chew, look=-6)
        return pos, FWD, p, ex

    # theo
    p.update(expr="skeptical", blink=blink(t, 2.0, 6.2, 11.5, 15.2, 19.8))
    p.update(la=12, le=8)
    if t < 2.4:
        p.update(ra=40, re=-150, hold_r=prop_sketch("theo", -6), look=16, looky=6)
    elif t < 5.1:             # "...until Theo changed one tiny thing": holds up the sketch
        k = ease(seg(t, 3.55, 3.85))
        p.update(ra=lerp(40, 150, k), re=lerp(-150, -20, k), hold_r=prop_sketch("theo", -6 + 10 * k),
                 expr="smirk" if t > 3.55 else "skeptical", look=6)
    elif t < 6.9:
        p.update(expr="neutral", look=16, ra=40, re=-150, hold_r=prop_sketch("theo", -6))
    elif t < T_SIM0:          # points at the corner: "The stress is concentrating right here."
        k = ease(seg(t, 6.95, 7.2))
        p.update(expr="smile", ra=lerp(40, 96, k), re=lerp(-150, -6, k), look=18, looky=4)
    elif t < 17.6:            # presents the simulation
        k = ease(seg(t, 10.2, 10.5))
        p.update(expr="smile", ra=lerp(96, 60, k), re=lerp(-6, 40, k), look=12, looky=10)
        if t > T_HCRACK:
            p.update(expr="smirk")
    elif t < 18.9:
        p.update(expr="smirk", arms="cross", look=16, looky=6)
    elif t < 22.0:            # watches Jax... horrified at the bites
        p.update(expr="smile", look=20, arms="cross")
        if t > T_BITES[0]:
            p.update(expr="shock" if t < 21.6 else "deadpan")
    else:                     # facepalm
        k = ease(seg(t, T_FACEPALM, T_FACEPALM + 0.25))
        p.update(expr="deadpan", look=16)
        if k > 0:
            p.update(ra=lerp(10, 150, k), re=lerp(6, 100, k), tilt=-6 * k, look=8, looky=10)
            ex["facepalm"] = k
    return pos, FWD, p, ex


# ------------------------------------------------------------------ extra 2D bits drawn over the head
def draw_front(c, who, p, ex, t):
    if not (ex.get("bite") or ex.get("facepalm", 0) > 0.6):
        return
    c.save()
    c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    c.rotate(math.radians(p.get("lean", 0)))
    if ex.get("bite"):
        # the sandwich jammed against the mouth, turned so the next corner faces the teeth
        n = bites_at(t)
        nxt = min(n, 3)
        rot = [-45, 45, 135, 225][nxt] - 135                  # bring corner `nxt` toward the mouth (bottom-right)
        jab = 0.0
        for b in T_BITES:
            jab = max(jab, 1 - abs(t - b) / 0.1) if abs(t - b) < 0.1 else jab
        c.save()
        c.translate(-46 + 14 * jab, -350 - 6 * jab)
        draw_sandwich(c, n, rot if n < 4 else 0, 0.95)
        c.restore()
        tb.draw_hand(c, -70 + 14 * jab, -330)
        _mark(c, who, -20, -360)
    else:      # facepalm: forearm across the front, palm flat over the glasses
        L = tb.LOOKS[who]
        tb.limb(c, [(118, -300), (40, -392)], 30, L["top"])
        tb.limb(c, [(52, -378), (44, -387)], 32, L["top_sh"], 8)
        c.save()
        c.translate(6, -412)
        c.rotate(-0.35)
        for k, (fx, fl) in enumerate(((-30, 34), (-14, 40), (2, 40), (18, 34))):
            tb.rrect(c, fx, -fl - 8, 14, fl + 10, 7)
            tb.fs(c, tb.SKIN, 4.5)
        tb.rrect(c, -34, -16, 68, 44, 16)
        tb.fs(c, tb.SKIN, 5)
        tb.rrect(c, 26, -6, 30, 14, 7)          # thumb
        tb.fs(c, tb.SKIN, 4.5)
        c.restore()
    c.restore()


def draw(c, who, t, back=False):
    _, _, p, ex = state(who, t)
    p = dict(p)
    if back or p.get("back"):
        p["back"] = True
        p["talk"] = 0
    _BASE[who] = tuple(c.get_matrix())
    HANDS.pop(who, None)
    tb.draw_bro(c, who, p)
    if not p.get("back"):
        draw_front(c, who, p, ex, t)


def sprite(who, t, scale=1.0, back=False):
    from PIL import Image
    w, h = int((CARD_R - CARD_L) * scale), int((CARD_B - CARD_T) * scale)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surf)
    c.scale(scale, scale)
    c.translate(-CARD_L, -CARD_T)
    draw(c, who, t, back)
    surf.flush()
    return Image.frombuffer("RGBA", (w, h), bytes(surf.get_data()), "raw", "BGRA", 0, 1)


if __name__ == "__main__":  # pose sheet: python3 story.py T1,T2,... out.jpg
    from PIL import Image
    ts = [float(x) for x in sys.argv[1].split(",")]
    tiles = []
    for t in ts:
        row = Image.new("RGBA", (3 * 300, 350), (90, 140, 90, 255))
        for i, who in enumerate(WHO):
            row.alpha_composite(sprite(who, t, 0.5), (i * 300, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (4 * 900, ((len(tiles) + 3) // 4) * 350))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 4) * 900, (i // 4) * 350))
    sheet.save(sys.argv[2], quality=85)
