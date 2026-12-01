"""TaleBros #7 "The ice that got colder": timeline, bowl physics state and the 2D performance of the bros.

Shared by scene.py (Blender: card positions, sprites for shadows, the 3D bowl state) and film.py (crisp vector
bros, props, bubbles, overlays, mix). The bros stand behind the kitchen island at y=BRO_Y facing -Y (toward the
cameras), so screen-left is -X: Theo (left), Rex (middle, behind the bowl), Jax (right).
`state(who, t)` -> (floor position, facing, pose dict, extras); `draw(ctx, who, t, back)` draws in card units.
"""
import json, math, os, random, sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, INK  # noqa: E402
import kitchen as K  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -660, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.1, "rex1": 4.0, "jax0": 5.85, "theo1": 7.35, "jax1": 9.55, "rex2": 11.0, "theo2": 12.45,
         "theo3": 15.4, "jax2": 19.35, "n2": 21.75}
SPEAKER = {"rex1": "rex", "jax0": "jax", "theo1": "theo", "jax1": "jax", "rex2": "rex", "theo2": "theo",
           "theo3": "theo", "jax2": "jax"}
T_REWIND = 1.9                     # hook (flash-forward) ends: rewind to the start
T_TIP = 4.4                        # Rex tips the ice tray
T_FALL = 4.78                      # 3D cubes start falling into the bowl
T_BOX, T_SALT0, T_SALT1 = 5.45, 6.45, 7.6
T_MELT0, T_MELT1 = 8.5, 11.8
T_GRAB = 18.75                     # Jax takes the bottle out of the bowl
T_SHAKE0, T_SHAKE1 = 19.0, 20.2
T_OPEN = 20.45                     # cap off: spray (music drop)
T_FREEZE = 24.9
T_DROP = T_OPEN
F_END = int(round(T_FREEZE * FPS)) - 1

SHOTS = [(0.0, "C1"), (1.9, "C2"), (3.9, "C3"), (4.75, "C4"), (5.6, "C5"), (7.2, "C6"), (8.6, "C7"), (9.45, "C8"),
         (10.9, "C9"), (12.3, "C10"), (13.9, "C11"), (15.3, "C12"), (18.6, "C13"), (20.3, "C14"), (21.6, "C15")]

POS = {"theo": (-0.72, K.BRO_Y), "rex": (0.0, K.BRO_Y + 0.22), "jax": (0.72, K.BRO_Y)}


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


# ------------------------------------------------------------------ the bowl (3D state, shared with scene.py)
_rnd = random.Random(3)
SPIN = [(_rnd.uniform(-6, 6), _rnd.uniform(-6, 6), _rnd.uniform(-6, 6)) for _ in K.CUBES]
SPAWN = [(_rnd.uniform(-0.06, 0.06), 0.22 + _rnd.uniform(-0.05, 0.05), 1.36 + _rnd.uniform(0, 0.08)) for _ in K.CUBES]


def temp_at(t):
    if t < T_REWIND:   # hook: the plunge
        return 4.0 - 16.0 * ease(seg(t, 0.15, 1.6))
    T = 20.0 - 18.0 * ease(seg(t, 4.9, 6.6))
    return T - 14.0 * ease(seg(t, T_MELT0 + 0.2, T_MELT1))


def melt_at(t):
    if t < T_REWIND:
        return 0.75 + 0.1 * seg(t, 0, 1.9)
    return 0.82 * ease(seg(t, T_MELT0, T_MELT1)) + 0.18 * seg(t, T_MELT1, 18.6)


def bowl_state(t):
    hook = t < T_REWIND
    melt = melt_at(t)
    cubes = []
    for i, r in enumerate(K.CUBES):
        rest = ((r[0], r[1], r[2]), (r[3], r[4], r[5]))
        if hook:
            cubes.append(rest)
            continue
        t0 = T_FALL + i * 0.045
        if t < t0:
            cubes.append(None)
            continue
        u = seg(t, t0, t0 + 0.34)
        sx, sy, sz = SPAWN[i]
        if u < 1:
            g = u * u                                  # gravity
            p = (lerp(sx, r[0], u), lerp(sy, r[1], u), lerp(sz, r[2], g))
            rot = tuple(r[3 + k] + SPIN[i][k] * (1 - u) for k in range(3))
        else:                                          # tiny settle bounce
            b = 0.012 * math.exp(-(t - t0 - 0.34) * 14) * abs(math.sin((t - t0 - 0.34) * 30))
            p = (r[0], r[1], r[2] + b)
            rot = rest[1]
        cubes.append((p, rot))
    if hook:
        salt = 1.0 - 0.75 * melt
    else:
        salt = seg(t, T_SALT0 + 0.1, T_SALT1) * (1 - 0.75 * melt)
    frost = 0.3 + 0.7 * seg(t, 0.2, 1.8) if hook else ease(seg(t, 9.0, 12.5))
    water = 0.028 + 0.004 * melt if hook else (0.002 + 0.03 * melt if t > T_FALL + 0.4 else 0.0)
    return dict(cubes=cubes, melt=melt, salt=salt, temp=temp_at(t), frost=frost, water=water,
                bottle=hook or t < T_GRAB, puddle=0.0 if hook else ease(seg(t, T_OPEN + 0.25, T_OPEN + 0.9)))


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


# ------------------------------------------------------------------ 2D props (drawn in the hand)
HANDS = {}      # who -> card-unit point of interest of the held prop (salt spout, bottle mouth), set while drawing
_BASE = {}


def _mark(c, who, x, y):
    dx, dy = c.user_to_device(x, y)
    m = cairo.Matrix(*_BASE[who])
    m.invert()
    HANDS[who] = m.transform_point(dx, dy)


def prop_tray(tilt, cubes):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx + 6, hy - 6)
        c.rotate(math.radians(tilt))
        c.scale(1.35, 1.35)
        tb.rrect(c, -10, -22, 120, 30, 8)
        tb.fs(c, rgb("#5fb8e8"), 5)
        for k in range(4):
            tb.rrect(c, 2 + k * 28, -18, 22, 20, 5)
            tb.fs(c, rgb("#3b8fc0"), 3)
            if cubes:
                tb.rrect(c, 4 + k * 28, -30, 18, 18, 5)
                tb.fs(c, rgb("#e8f6ff"), 3.5)
        c.restore()
    return f


def prop_salt(who, tilt):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx, hy - 10)
        c.rotate(math.radians(tilt))
        c.scale(1.4, 1.4)
        tb.rrect(c, -26, -70, 52, 92, 10)
        tb.fs(c, rgb("#f4f4f2"), 5)
        tb.rrect(c, -26, -46, 52, 40, 4)
        tb.fs(c, rgb("#2f6fd0"), 4)
        tb.outlined_text(c, "SALT", 0, -25, 20, (1, 1, 1), INK, 4)
        tb.rrect(c, -14, -84, 18, 16, 4)       # spout
        tb.fs(c, rgb("#c9c9c9"), 4)
        _mark(c, who, -5, -84)
        c.restore()
    return f


def prop_bottle(who, ang, cap=True, fizz=0.0):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx, hy)
        c.rotate(math.radians(ang))
        c.move_to(-17, 22)
        c.line_to(-17, -40)
        c.curve_to(-17, -58, -8, -66, -8, -84)
        c.line_to(8, -84)
        c.curve_to(8, -66, 17, -58, 17, -40)
        c.line_to(17, 22)
        c.close_path()
        tb.fs(c, rgb("#6b2d10"), 5)
        tb.rrect(c, -17, -26, 34, 30, 3)
        tb.fs(c, rgb("#d8322a"), 4)
        c.move_to(-8, -12)
        c.line_to(8, -12)
        c.set_source_rgb(1, 1, 1)
        c.set_line_width(4)
        c.stroke()
        c.rectangle(-11, 14, 4, -40)            # highlight
        c.set_source_rgba(1, 1, 1, 0.35)
        c.fill()
        if cap:
            tb.rrect(c, -10, -96, 20, 13, 3)
            tb.fs(c, rgb("#d8322a"), 4)
        for k in range(int(fizz * 7)):           # bubbles rising inside while shaken
            c.arc(-8 + (k * 7) % 16, 10 - ((k * 23 + int(fizz * 97)) % 60), 3.5, 0, 2 * math.pi)
            c.set_source_rgba(1, 0.9, 0.7, 0.8)
            c.fill()
        _mark(c, who, 0, -90)
        c.restore()
    return f


# ------------------------------------------------------------------ performance
FWD = (0.0, -1.0)


def state(who, t):
    """-> pos (x, y), facing (dx, dy), pose dict, extras"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {"wet": 0.0}
    pos = POS[who]
    wet = seg(t, T_OPEN + 0.12, T_OPEN + 0.4)

    if who == "rex":
        p.update(expr="smirk", blink=blink(t, 1.2, 3.2, 9.0, 14.1, 17.3, 23.0))
        if t < T_REWIND:      # flash-forward: watching the bowl, impressed despite himself
            p.update(arms="cross", expr="shock", looky=6, look=-4)
        elif t < 5.6:         # holds the ice tray up ... tips it
            tilt = -70 * ease(seg(t, T_TIP, T_TIP + 0.32))
            lower = seg(t, 5.0, 5.5)
            p.update(la=120 - 60 * lower, le=-200 + 120 * lower, look=10, expr="smirk",
                     hold_l=prop_tray(tilt, t < T_FALL - 0.05))
            if t >= START["rex1"]:
                p.update(expr="smirk", tilt=-4)
        elif t < 8.6:         # arms crossed; Jax salts it -> outrage
            p.update(arms="cross", expr="skeptical", look=16)
            if t > T_SALT0:
                p.update(expr="shock" if t < 7.2 else "angry", look=18)
        elif t < 10.9:        # watches the ice vanish
            p.update(expr="shock", looky=8, la=40, le=60, ra=40, re=60, sweat=1)
        elif t < 12.3:        # YOU RUINED THE ICE! points at Jax
            k = ease(seg(t, 10.95, 11.15))
            p.update(expr="angry", ra=lerp(10, 98, k), re=lerp(6, -8, k), la=20, le=30, lean=-4 * k,
                     bob=8 * abs(math.sin((t - 11) * 8)) * (t < 12.0))
        elif t < 18.6:        # listens
            p.update(arms="cross", expr="skeptical", look=-12, looky=4)
            if t > 16.8:
                p.update(expr="neutral", look=-6, looky=6)
        elif t < T_OPEN + 0.1:   # Jax shaking the bottle: no no no
            k = ease(seg(t, 19.3, 19.55))
            p.update(expr="shock" if t < 19.9 else "panic", look=18, la=lerp(10, 100, k), le=lerp(6, 40, k),
                     ra=lerp(10, 100, k), re=lerp(6, 40, k), sweat=1)
        else:                 # drenched
            p.update(expr="shock" if t < 21.3 else "deadpan", la=12, le=8, ra=12, re=8, look=14 * (t < 21.3),
                     bob=-6 * wet)
            if t > 23.2:      # wrings out his headband
                k = ease(seg(t, 23.2, 23.5))
                p.update(la=lerp(12, 150, k), le=lerp(8, -150, k), tilt=-6 * k)
            ex["wet"] = wet
        return pos, FWD, p, ex

    if who == "jax":
        p.update(expr="grin", blink=blink(t, 2.6, 13.4, 16.0))
        if t < T_REWIND:
            p.update(expr="happy", looky=6, la=40, le=60, ra=40, re=60)
        elif t < T_BOX:       # bouncy, can't wait to help
            p.update(expr="happy", look=-12, bob=abs(math.sin(t * 2 * math.pi * 1.6)) * 10)
        elif t < 8.5:         # NEEDS SALT! pours a mountain of it
            k_up = ease(seg(t, T_BOX, T_BOX + 0.3))
            pour = ease(seg(t, T_SALT0 - 0.15, T_SALT0 + 0.15)) * (1 - ease(seg(t, T_SALT1, T_SALT1 + 0.3)))
            down = seg(t, 7.9, 8.4)
            p.update(expr="grin", la=lerp(10, 95, k_up) - 40 * down, le=lerp(6, -15, k_up), ra=30, re=50,
                     hold_l=prop_salt("jax", -150 * pour + 20 * (1 - pour)) if down < 1 else None,
                     bob=6 * abs(math.sin(t * 14)) * pour, look=-18)
            if START["jax0"] <= t < START["jax0"] + 0.8:
                p.update(expr="happy")
        elif t < 10.9:        # I MADE THE ICE DISAPPEAR! ta-da
            k = ease(seg(t, 9.5, 9.75))
            p.update(expr="happy" if t > 9.5 else "shock", la=lerp(10, 140, k), le=lerp(6, -25, k),
                     ra=lerp(10, 140, k), re=lerp(6, -25, k), bob=12 * k * abs(math.sin(t * 9)), looky=4 * (1 - k))
        elif t < 12.3:        # being yelled at: sheepish grin
            p.update(expr="smile", look=-16, tilt=6, la=30, le=40, ra=30, re=40, lean=5)
        elif t < T_GRAB:      # listens ... then gets it
            p.update(expr="skeptical", look=-14, looky=3)
            if t > 17.0:
                p.update(expr="grin", look=-6)
        elif t < T_OPEN - 0.25:   # grabs the bottle, shakes it: SCIENCE!
            shake = seg(t, T_SHAKE0, T_SHAKE0 + 0.1) * (1 - seg(t, T_SHAKE1 - 0.1, T_SHAKE1))
            osc = math.sin((t - T_SHAKE0) * 2 * math.pi * 7) * shake
            up = ease(seg(t, T_GRAB, T_GRAB + 0.25))
            p.update(expr="happy", ra=lerp(10, 150, up) + 22 * osc, re=lerp(6, -10, up) - 30 * osc,
                     hold_r=prop_bottle("jax", 25 * osc, True, shake), la=60, le=50,
                     bob=8 * abs(osc), look=6)
        else:                 # aims it at the bros and twists the cap
            k = ease(seg(t, T_OPEN - 0.25, T_OPEN - 0.05))
            spray = seg(t, T_OPEN, T_OPEN + 1.0)
            p.update(expr="grin" if t < T_OPEN else "happy", la=lerp(60, 98, k), le=lerp(50, -20, k),
                     hold_l=prop_bottle("jax", -78 + 6 * math.sin(t * 40) * (spray < 1), t < T_OPEN),
                     ra=lerp(150, 70, k), re=lerp(-10, -110, k), look=-16, lean=6 * spray * (spray < 1))
            if t > 22.0:      # proud, takes a bow with the half-empty bottle raised
                k2 = ease(seg(t, 22.0, 22.3))
                p.update(la=lerp(98, 150, k2), le=lerp(-20, -10, k2), ra=20, re=40, look=0,
                         hold_l=prop_bottle("jax", lerp(-78, 0, k2), False), expr="happy")
            ex["wet"] = 0.35 * wet
        return pos, FWD, p, ex

    # theo
    p.update(expr="skeptical", blink=blink(t, 1.7, 5.0, 10.2, 14.6, 21.0))
    if t < T_REWIND:
        p.update(expr="smile", ra=110, re=-20, look=8)
    elif t < T_SALT0:
        p.update(expr="neutral", look=10)
        if t > T_BOX:
            p.update(expr="skeptical", look=16)
    elif t < 8.6:             # wait... that's actually-- (finger up, intrigued)
        k = ease(seg(t, 7.3, 7.55))
        p.update(expr="shock" if t < 7.3 else "smile", ra=lerp(10, 150, k), re=lerp(6, 0, k), look=14, tilt=-4 * k)
    elif t < 12.3:
        p.update(expr="happy", look=12, looky=6)
    elif t < 18.6:            # explains: finger up, then a hand toward the bowl
        k = ease(seg(t, 12.4, 12.7))
        p.update(expr="smile", ra=lerp(10, 150, k), re=lerp(6, 0, k), tilt=-3)
        if t > 15.3:
            k2 = ease(seg(t, 15.3, 15.6))
            p.update(ra=lerp(150, 96, k2), re=lerp(0, -18, k2), expr="smirk", look=10, looky=4)
    elif t < T_OPEN + 0.1:    # sees the shaking: hands up, "no--"
        k = ease(seg(t, 19.2, 19.45))
        p.update(expr="shock" if t < 19.8 else "panic", la=lerp(10, 110, k), le=lerp(6, 30, k),
                 ra=lerp(10, 110, k), re=lerp(6, 30, k), look=18, sweat=1)
    else:                     # drenched; glasses foamed; wipes them
        p.update(expr="shock" if t < 21.3 else "deadpan", la=12, le=8, ra=12, re=8, bob=-6 * wet)
        if t > 22.4:
            k = ease(seg(t, 22.4, 22.7))
            p.update(ra=lerp(12, 140, k), re=lerp(8, -155, k))
        ex["wet"] = wet
        ex["foam_glasses"] = wet * (1 - seg(t, 22.7, 23.3))
    return pos, FWD, p, ex


# ------------------------------------------------------------------ extra 2D bits
def draw_wet(c, who, p, ex, t):
    w = ex.get("wet", 0)
    if w <= 0.02:
        return
    c.save()
    c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    c.rotate(math.radians(p.get("lean", 0)))
    rng = np.random.default_rng(len(who))
    soda = rgb("#b8692a")
    foam = rgb("#f3e2c4")
    # foam blobs on the hair/head
    for i in range(7):
        x = rng.uniform(-70, 70)
        y = -470 + rng.uniform(-30, 30) - abs(x) * 0.2
        r = rng.uniform(11, 21) * w
        c.arc(x, y, r, 0, 2 * math.pi)
        tb.fs(c, foam, 4)
    # dark soda streaks down face/shirt + falling drips
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(4):
        x = (1 if i % 2 else -1) * rng.uniform(72, 84)
        y0 = -430 + rng.uniform(0, 40)
        ln = rng.uniform(30, 70) * w
        c.move_to(x, y0)
        c.line_to(x, y0 + ln)
        c.set_source_rgba(*soda, 0.6)
        c.set_line_width(8)
        c.stroke()
        ph = ((t * 1.6 + i * 0.27) % 1.0)
        c.arc(x, y0 + ln + ph * 220, 7, 0, 2 * math.pi)
        c.set_source_rgba(*soda, 0.85 * (1 - ph))
        c.fill()
    if ex.get("foam_glasses", 0) > 0.05:
        for dx in (-34, 34):
            c.arc(dx, -405, 30 * ex["foam_glasses"], 0, 2 * math.pi)
            tb.fs(c, foam, 4)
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
        draw_wet(c, who, p, ex, t)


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
