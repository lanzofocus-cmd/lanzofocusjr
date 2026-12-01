"""TaleBros #10 "Why metal feels colder than wood": timeline, park state (heat glow, scarf) and the 2D performance.

Shared by scene.py (Blender: card positions, sprites for shadows/reflections, 3D state) and film.py (crisp vector
bros, overlays, bubbles, mix). The bros stand on the park path facing -Y: Theo (left of the bench), Rex (between
the wooden bench and the steel railing), Jax (by the railing). During the macro heat shot (C6) the bros step out
of the set (cards parked far away) and film.py draws two big 2D hands on the wood and on the metal.
"""
import json, math, os, sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, back_out, INK  # noqa: E402
import park as K  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.15, "rex1": 4.05, "rex2": 5.55, "jax1": 8.75, "theo1": 10.55, "jax2": 18.85, "n2": 20.45}
SPEAKER = {"rex1": "rex", "rex2": "rex", "jax1": "jax", "theo1": "theo", "jax2": "jax"}
T_BOTH = 1.15            # hook: Rex touches both at once
T_FROST = 1.55           # frost creeps over the hand on the railing
T_YANK = 2.25            # ...he yanks it back and accuses the railing
T_PAT = 3.85             # pats the bench: normal
T_GRAB_REX = 5.15        # grabs the railing
T_COLD_REX = 5.38        # COLD!
T_GRAB_JAX = 8.3
T_COLD_JAX = 8.55
T_HEAT = 12.55           # macro: hands on wood + metal, heat starts flowing
T_UNWRAP = (16.8, 17.25)
T_WRAP = (17.3, 18.5)
T_DROP = 21.8            # "Jax did." (the twist)
T_FREEZE = 25.3
F_END = int(round(T_FREEZE * FPS)) - 1

SHOTS = [(0.0, "C1"), (3.6, "C2"), (4.95, "C3"), (7.35, "C4"), (10.0, "C5"), (12.35, "C6"), (16.6, "C7"),
         (20.3, "C8"), (21.75, "C9"), (23.2, "C10")]
POS = {"theo": (-1.75, -0.05), "rex": (0.2, 0.3), "jax": (1.25, 0.3)}
AWAY = (60.0, -40.0)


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


# ------------------------------------------------------------------ park state (shared with scene.py)
def park_state(t):
    on = seg(t, T_HEAT, T_HEAT + 0.2) * (1 - seg(t, 16.45, 16.6))
    return dict(t=t, hm_on=on, hm_L=0.03 + 1.9 * ease(seg(t, T_HEAT + 0.05, T_HEAT + 2.0)),
                hw_on=on, hw_L=0.02 + 0.08 * seg(t, T_HEAT + 0.05, 16.3),
                scarf=seg(t, T_WRAP[0], T_WRAP[1]))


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


def speaking(who, t):
    return any(sp == who and START[k] <= t < START[k] + _DUR[k] for k, sp in SPEAKER.items())


# ------------------------------------------------------------------ 2D props
def hand_xy(sgn, a, e):
    d1 = tb.adir(a, sgn)
    d2 = tb.adir(a + e, sgn)
    return sgn * 50 + 72 * d1[0] + 68 * d2[0], -304 + 72 * d1[1] + 68 * d2[1]


def draw_frost(c, x, y, k, t):
    """Ice crystals + a cold-blue glow around a hand."""
    if k <= 0:
        return
    g = cairo.RadialGradient(x, y, 0, x, y, 70 * k)
    g.add_color_stop_rgba(0, 0.75, 0.93, 1.0, 0.75 * k)
    g.add_color_stop_rgba(1, 0.75, 0.93, 1.0, 0.0)
    c.set_source(g)
    c.arc(x, y, 70 * k, 0, 2 * math.pi)
    c.fill()
    for i in range(6):
        ang = i * math.pi / 3 + 0.3
        r0, r1 = 20, 20 + 34 * k
        x0, y0 = x + math.cos(ang) * r0, y + math.sin(ang) * r0
        x1, y1 = x + math.cos(ang) * r1, y + math.sin(ang) * r1
        for lw, col in ((9, INK), (5, (0.85, 0.97, 1.0))):
            c.move_to(x0, y0)
            c.line_to(x1, y1)
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            for s in (-1, 1):
                c.move_to(mx, my)
                c.line_to(mx + math.cos(ang + s * 0.8) * 12 * k, my + math.sin(ang + s * 0.8) * 12 * k)
            c.set_source_rgb(*col)
            c.set_line_width(lw)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.stroke()


def draw_neck_scarf(c, k=1.0):
    """Jax's blue/white striped scarf round the neck (k<1: being pulled off)."""
    if k <= 0:
        return
    c.save()
    c.translate(0, -300)
    c.scale(1.0, k)
    tb.rrect(c, -58, -20, 116, 34, 15)
    tb.fs(c, rgb("#1f5fd8"), 5)
    for x in (-30, 0, 30):
        tb.rrect(c, x - 6, -18, 12, 30, 3)
        c.set_source_rgb(0.96, 0.96, 0.96)
        c.fill()
    c.restore()
    if k > 0.5:
        draw_scarf_strip(c, -28, -290, 0.0, 95 * k)


def draw_scarf_strip(c, x, y, ang, length):
    """A hanging blue/white scarf end from (x, y), rotated by ang (rad), with a fringe."""
    if length < 8:
        return
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    tb.rrect(c, -16, 0, 32, length, 8)
    tb.fs(c, rgb("#1f5fd8"), 5)
    y0 = 14
    while y0 < length - 16:
        c.rectangle(-14, y0, 28, 10)
        c.set_source_rgb(0.96, 0.96, 0.96)
        c.fill()
        y0 += 26
    for fx in (-10, 0, 10):
        c.move_to(fx, length)
        c.line_to(fx, length + 14)
    c.set_source_rgb(*INK)
    c.set_line_width(4)
    c.stroke()
    c.restore()


def draw_mug(c, x, y, t):
    tb.rrect(c, x - 26, y - 34, 52, 58, 8)
    tb.fs(c, rgb("#e2412e"), 5)
    c.arc(x + 30, y - 6, 14, -1.4, 1.4)
    c.set_source_rgb(*INK)
    c.set_line_width(7)
    c.stroke()
    for k in range(3):        # steam
        u = (t * 0.8 + k / 3) % 1.0
        sx = x - 14 + k * 14
        c.move_to(sx, y - 42)
        c.curve_to(sx + 12 * math.sin(t * 3 + k), y - 60, sx - 12, y - 80, sx + 6 * math.sin(t * 2 + k), y - 42 - 70 * u)
        c.set_source_rgba(1, 1, 1, 0.75 * (1 - u))
        c.set_line_width(6)
        c.stroke()


def prop_mug(dx=0, dy=-20):
    def f(c, hx, hy, d):
        draw_mug(c, hx + dx, hy + dy, _NOW[0])
    return f


def prop_scarf(length):
    def f(c, hx, hy, d):
        draw_scarf_strip(c, hx, hy + 6, 0.25 * math.sin(_NOW[0] * 9), length)
    return f


_NOW = [0.0]


# ------------------------------------------------------------------ performance
FWD = (0.0, -1.0)


def state(who, t):
    """-> pos (x, y), facing (dx, dy), pose dict, extras (frost_r, scarf_neck, cold)"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {}
    pos = POS[who]
    if shot_at(t) == "C6":
        return AWAY, FWD, p, ex

    if who == "rex":
        p.update(blink=blink(t, 0.6, 3.2, 9.4, 14.0, 19.2, 24.0))
        if t < 1.0:                                   # walks in from the camera side
            u = seg(t, 0.0, 1.0)
            pos = (pos[0], lerp(-1.4, pos[1], u))
            p.update(walk=t * 9.0, expr="smirk", la=12, le=8, ra=12, re=8)
        elif t < T_YANK:                              # one hand on the bench, one on the railing
            k = ease(seg(t, 1.0, T_BOTH))
            p.update(expr="smirk", la=lerp(12, 0, k), le=lerp(8, 90, k), ra=lerp(12, 70, k), re=lerp(8, 20, k),
                     look=0)
            fr = seg(t, T_FROST, T_YANK)
            if fr > 0:
                ex["frost_r"] = fr
                p.update(expr="shock" if fr > 0.5 else "neutral", look=14 * min(1, fr * 3), tilt=-4 * fr)
        elif t < 3.6:                                 # yanks it back and accuses the railing
            k = ease(seg(t, T_YANK, T_YANK + 0.15))
            p.update(expr="angry", la=lerp(0, 10, k), le=lerp(90, 6, k), ra=lerp(70, 95, k), re=lerp(20, -4, k),
                     look=16, lean=-3 * k, tilt=-5)
            ex["frost_r"] = 1 - seg(t, T_YANK, T_YANK + 0.8)
        elif t < 4.95:                                # pats the bench: "Normal."
            pat = abs(math.sin((t - T_PAT) * 9)) if T_PAT < t < T_PAT + 0.7 else 0
            k = ease(seg(t, 3.6, T_PAT))
            p.update(expr="deadpan" if not speaking("rex", t) else "neutral", la=lerp(10, 0, k),
                     le=lerp(6, 90 - 14 * pat, k), ra=12, re=8, look=-14, looky=4)
            if t > START["rex1"] + 0.7:
                p.update(expr="smirk", look=0, looky=0)
        elif t < 7.35:                                # grabs the railing... COLD
            if t < T_COLD_REX:
                k = ease(seg(t, 4.95, T_GRAB_REX))
                p.update(expr="smirk", ra=lerp(12, 70, k), re=lerp(8, 20, k), look=14)
            else:
                u = t - T_COLD_REX
                shake = math.sin(t * 60) * max(0.0, 1 - u / 1.6)
                p.update(expr="panic", ra=120 + 20 * math.sin(t * 18), re=-40 + 30 * math.sin(t * 22),
                         la=30, le=20, look=0, tilt=6 * shake, lean=-4 * min(1, u * 5), sweat=1)
                ex["frost_r"] = max(0.0, 1 - u / 1.0)
                if t > START["rex2"] + _DUR["rex2"]:   # blows on the frozen hand
                    p.update(expr="deadpan", ra=150, re=110, la=20, le=10, tilt=0)
        elif t < 10.0:                                # watches Jax try it
            p.update(expr="skeptical", arms="cross", look=18, looky=2)
            if t > T_COLD_JAX:
                p.update(expr="smirk", look=18)
        elif t < 16.6:                                # listens to Theo
            p.update(expr="neutral", arms="cross", look=-18, looky=2)
        elif t < 20.3:                                # watches Jax wrap the railing
            p.update(expr="skeptical", arms="cross", look=18)
            if t > 18.6:
                p.update(expr="deadpan")
        elif t < 23.2:
            p.update(expr="deadpan", arms="cross", look=18, tilt=4)
        else:                                         # laughs at Jax
            lau = math.sin(t * 22)
            p.update(expr="happy", la=28, le=70 + 8 * lau, ra=28, re=70 + 8 * lau, lean=-4 + 2 * lau, tilt=-6, look=14,
                     bob=6 * abs(lau))
        return pos, FWD, p, ex

    if who == "jax":
        ex["scarf_neck"] = 1.0
        p.update(blink=blink(t, 7.9, 13.0, 19.6))
        if t < 7.2:
            return AWAY, FWD, p, ex                   # not in the park yet
        if t < 8.1:                                   # walks in from the right, confident
            u = seg(t, 7.2, 8.1)
            pos = (lerp(3.0, pos[0], u), pos[1])
            p.update(walk=t * 9.0, expr="grin", la=20, le=20, ra=20, re=20, look=-10)
        elif t < T_COLD_JAX:                          # "let me try"
            k = ease(seg(t, 8.1, T_GRAB_JAX))
            p.update(expr="grin", la=lerp(20, 70, k), le=lerp(20, 20, k), ra=lerp(20, 70, k), re=20)
        elif t < 10.0:                                # THE METAL IS CURSED!
            u = t - T_COLD_JAX
            osc = math.sin(u * 2 * math.pi * 3.0)
            p.update(expr="panic", la=150 + 20 * osc, le=-10, ra=150 - 20 * osc, re=-10, look=0, sweat=2,
                     tilt=5 * osc, bob=26 * max(0.0, math.sin(min(1.0, u / 0.35) * math.pi)))
            ex["frost_l"] = ex["frost_r"] = max(0.0, 1 - u / 1.2)
        elif t < 16.8:
            p.update(expr="skeptical", la=20, le=60, ra=20, re=60, look=-18)
        elif t < T_WRAP[0]:                           # pulls the scarf off
            k = seg(t, T_UNWRAP[0], T_UNWRAP[1])
            ex["scarf_neck"] = 1 - k
            p.update(expr="smirk", la=20, le=10, ra=lerp(30, 70, k), re=lerp(120, 20, k), look=14,
                     hold_r=prop_scarf(150 * k))
        elif t < T_WRAP[1] + 0.1:                     # wraps the railing
            ex["scarf_neck"] = 0.0
            ph = (t - T_WRAP[0]) * 2 * math.pi * 2.2
            k = seg(t, T_WRAP[0], T_WRAP[1])
            p.update(expr="grin", ra=72 + 14 * math.sin(ph), re=20 + 30 * math.cos(ph), la=60 + 10 * math.cos(ph),
                     le=40, look=16, hold_r=prop_scarf(150 * (1 - k)))
        elif t < 20.3:                                # There. Problem solved.
            ex["scarf_neck"] = 0.0
            p.update(expr="smirk", arms=None, la=20, le=60, ra=20, re=60, look=0, tilt=-4)
            if t > 18.6:
                p.update(la=150, le=48, ra=150, re=48)          # hands behind the head, proud
        else:                                         # ...freezing
            ex["scarf_neck"] = 0.0
            k = seg(t, 20.3, 21.8)
            sh = math.sin(t * 55)
            ex["cold"] = 0.35 + 0.65 * seg(t, T_DROP - 0.05, T_DROP + 0.4)
            p.update(expr="panic", arms="cross", tilt=3 * sh * ex["cold"], look=0, talk=abs(math.sin(t * 28)) * 0.5)
            if t < 21.8:
                p.update(expr="neutral", look=-12, talk=0)
            pos = (pos[0] + 0.006 * sh * ex["cold"], pos[1])
        return pos, FWD, p, ex

    # theo
    p.update(expr="skeptical", blink=blink(t, 2.0, 11.6, 15.1, 19.0, 24.4))
    if t < 10.0:
        p.update(expr="deadpan", arms="pockets", look=18, looky=2)
    elif t < 16.6:                                    # unimpressed -> explains
        k = ease(seg(t, 10.3, 10.6))
        p.update(expr="deadpan" if t < 10.5 else "smile", ra=12, re=8, la=lerp(10, 135, k), le=lerp(6, 20, k), look=0)
        if t > 12.0:
            p.update(la=110, le=30)
    elif t < 23.2:
        p.update(expr="skeptical", arms="pockets", look=18)
        if t > 20.3:
            p.update(expr="smirk")
    else:                                             # sips cocoa, warm in his own scarf
        k = ease(seg(t, 23.2, 23.5))
        sip = seg(t, 24.0, 24.3) * (1 - seg(t, 24.7, 25.0))
        p.update(expr="smirk", la=10, le=6, ra=lerp(30, 40, k), re=lerp(100, 110 + 20 * sip, k), hold_r=prop_mug(),
                 look=16)
    return pos, FWD, p, ex


# ------------------------------------------------------------------ drawing
def draw(c, who, t, back=False):
    _NOW[0] = t
    _, _, p, ex = state(who, t)
    p = dict(p)
    if back or p.get("back"):
        p["back"] = True
        p["talk"] = 0
    tb.draw_bro(c, who, p)
    if who == "jax" and not p.get("back"):
        c.save()
        c.translate(0, -p.get("bob", 0))
        c.rotate(math.radians(p.get("lean", 0)))
        draw_neck_scarf(c, ex.get("scarf_neck", 0.0))
        k = ex.get("cold", 0.0)
        if k > 0:                                     # frozen: blue face, frost, icicles on the cap brim
            c.save()
            c.translate(0, -400)
            c.rotate(math.radians(p.get("tilt", 0)))
            c.arc(0, 0, 77, 0, 2 * math.pi)
            c.set_source_rgba(0.45, 0.75, 1.0, 0.35 * k)
            c.fill()
            for i, (x, y) in enumerate(((-52, 40), (50, 44), (-30, -54), (60, -10))):
                c.save()
                c.translate(x, y)
                s = 0.5 * k
                for j in range(3):
                    c.move_to(-20 * s * math.cos(j * 1.05), -20 * s * math.sin(j * 1.05))
                    c.line_to(20 * s * math.cos(j * 1.05), 20 * s * math.sin(j * 1.05))
                c.set_source_rgba(1, 1, 1, 0.9)
                c.set_line_width(4)
                c.stroke()
                c.restore()
            for i, x in enumerate((-60, -30, 0, 30, 60)):        # icicles under the cap line
                ln = (18 + 10 * (i % 2)) * k
                tb.poly(c, [(x - 8, -62), (x + 8, -62), (x, -62 + ln)])
                tb.fs(c, rgb("#d9f3ff"), 3)
            c.restore()
        c.restore()
    if not p.get("back"):
        c.save()
        c.translate(0, -p.get("bob", 0))
        c.rotate(math.radians(p.get("lean", 0)))
        for side, key in ((1, "frost_r"), (-1, "frost_l")):
            if ex.get(key, 0) > 0 and p.get("arms") is None:
                a, e = (p.get("ra", 10), p.get("re", 6)) if side > 0 else (p.get("la", 10), p.get("le", 6))
                draw_frost(c, *hand_xy(side, a, e), ex[key], t)
        c.restore()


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
        row = Image.new("RGBA", (3 * 300, 370), (120, 140, 120, 255))
        for i, who in enumerate(WHO):
            row.alpha_composite(sprite(who, t, 0.5), (i * 300, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (4 * 900, ((len(tiles) + 3) // 4) * 370))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 4) * 900, (i // 4) * 370))
    sheet.save(sys.argv[2], quality=85)
