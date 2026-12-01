"""TaleBros #6 "The bridge that wasn't there": timeline + the 2D performance of Rex, Theo and Jax.

Shared by scene.py (Blender: card positions, sprites for shadows) and film.py (crisp vector bros, bubbles, mix).
`state(who, t)` -> (floor position (m), facing direction, pose dict, extras); `draw(ctx, who, t, back)` draws the
bro in card units (feet at 0,0; 1 m = PX_PER_M units).
Facing +Y = toward the "bridge". Front shots look back along -Y, so screen-left is +X: Theo stands at +X,
Rex in the middle, Jax at -X (the reference lineup: Theo, Rex, Jax).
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
import land  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -260, 260, -660, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.1, "rex1": 3.5, "theo0": 5.9, "jax1": 9.15, "theo1": 11.55, "theo2": 16.3, "rex2": 19.45,
         "jax2": 20.75, "n2": 22.8, "theo3": 24.35}
SPEAKER = {"rex1": "rex", "theo0": "theo", "jax1": "jax", "theo1": "theo", "theo2": "theo", "rex2": "rex",
           "jax2": "jax", "theo3": "theo"}
T_RUN = {"rex": 4.25, "jax": 4.45, "theo": 5.0}          # start running up the road
T_ARRIVE = {"jax": 7.75, "rex": 7.95, "theo": 8.55}      # skid to a stop at the crest
T_SIDE0, T_SIDE1 = 14.6, 18.6                            # the sideways reveal move
T_DROP = 20.75                                           # music drop on "I'm not moving..."
T_ZOOM = 25.75                                           # Jax bolts for the other road
T_FREEZE = 26.35
F_END = int(round(T_FREEZE * FPS)) - 1

SHOTS = [  # (start, name)
    (0.0, "C1"), (3.4, "C2"), (4.5, "C3"), (7.6, "C4"), (8.6, "C5"), (10.0, "C6"), (11.4, "C7"), (13.6, "C8"),
    (19.3, "C9"), (20.6, "C10"), (22.7, "C11"), (24.2, "C12")]

START_POS = {"theo": (1.0, 0.0), "rex": (0.0, 0.3), "jax": (-1.0, 0.0)}
CREST_POS = {"theo": (1.15, 16.3), "rex": (0.0, 16.9), "jax": (-1.15, 16.6)}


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


def lerp2(p, q, u):
    return (lerp(p[0], q[0], u), lerp(p[1], q[1], u))


def blink(t, *times):
    return any(0 <= t - x < 0.12 for x in times)


def ground(x, y):
    return float(land.h(x, y))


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


# ------------------------------------------------------------------ poses
FWD = (0.0, 1.0)
BINOC = dict(la=130, le=95, ra=130, re=95)
POINT_R = dict(ra=112, re=-12)     # arm out to his left side of the screen when seen from the front


def run_pose(p, t, t0, speed=2.3, swing=34):
    ph = (t - t0) * 2 * math.pi * speed
    p.update(arms=None, walk=ph, bob=abs(math.sin(ph)) * 16, lean=-7,
             la=20 + swing * math.sin(ph), le=70, ra=20 - swing * math.sin(ph), re=70)


def run_path(who, t):
    """Position along the road while running (eased in, skids at the end)."""
    a, b = T_RUN[who], T_ARRIVE[who]
    x0, y0 = START_POS[who]
    x1, y1 = CREST_POS[who]
    u = seg(t, a, b)
    u = u * u * (1.6 - 0.6 * u) if u < 1 else 1.0    # accelerate, then keep speed into the skid
    u = min(1.0, u)
    return lerp(x0, x1, u), lerp(y0, y1, u)


def state(who, t):
    """-> pos (x, y), facing (dx, dy), pose dict, extras"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {}
    face = FWD
    run0, arr = T_RUN[who], T_ARRIVE[who]
    if t < run0:
        pos = START_POS[who]
    elif t < arr:
        pos = run_path(who, t)
    else:
        pos = CREST_POS[who]
    skid = seg(t, arr, arr + 0.35)
    ex["dust"] = 1 - skid if arr <= t < arr + 0.6 else 0

    if who == "rex":
        p.update(expr="smirk", blink=blink(t, 1.2, 6.3, 12.4, 23.1))
        if t < run0:
            p.update(arms="cross" if t < 1.9 else None, look=8 * math.sin(t * 1.5))
            if t >= 1.9:   # spots it ... points: SHORTCUT!
                k = ease(seg(t, 1.9, 2.25))
                p.update(expr="grin", ra=lerp(10, 150, k), re=lerp(6, -10, k), la=10, bob=10 * seg(t, 3.45, 3.6))
                if t > 3.45:
                    p.update(lean=-4)
        elif t < arr:
            run_pose(p, t, run0, 2.5)
            p.update(expr="grin")
        elif t < 9.1:      # skid ... stare
            p.update(arms=None, expr="shock", lean=10 * (1 - skid), la=40 - 30 * skid, ra=40 - 30 * skid,
                     le=60 * (1 - skid), re=60 * (1 - skid), sweat=1)
        elif t < 11.4:
            p.update(expr="shock", look=-14, sweat=1)
        elif t < 19.3:     # listens, arms crossed, grumpy
            p.update(arms="cross", expr="skeptical", look=16, looky=2)
            if t > 17.5:
                p.update(expr="neutral", look=10)
        elif t < 20.6:     # ANOTHER SHORTCUT! points off to the side, ready to go
            k = ease(seg(t, 19.35, 19.6))
            p.update(arms=None, expr="grin", la=lerp(10, 112, k), le=lerp(6, -12, k), ra=lerp(10, 50, k),
                     re=lerp(6, 70, k), lean=-6 * k, bob=8 * abs(math.sin((t - 19.4) * 9)))
        elif t < 22.7:     # turns to Jax: what?!
            p.update(arms=None, expr="shock" if t < 21.6 else "deadpan", look=-18, la=30, le=60, ra=30, re=60)
        elif t < T_ZOOM:
            p.update(arms="cross", expr="deadpan", look=-14)
        else:              # Jax blasts past: spun round, dizzy
            k = seg(t, T_ZOOM + 0.05, T_ZOOM + 0.45)
            p.update(arms=None, expr="dizzy" if k > 0.3 else "shock", tilt=-14 * math.sin(k * math.pi * 2),
                     la=10 + 60 * k, le=70 * k, ra=10 + 60 * k, re=70 * k, look=20)
            if 0.0 < k < 1.0:
                p["back"] = int(k * 4) % 2 == 1   # spins: back, front, back, front
        return pos, face, p, ex

    if who == "jax":
        p.update(expr="grin", blink=blink(t, 2.6, 12.9, 19.9))
        if t < run0:
            p.update(look=-12 + 6 * math.sin(t * 2), bob=abs(math.sin(t * 2 * math.pi * 1.4)) * 6)
            if t > 2.3:
                p.update(expr="happy", la=40, le=60, ra=40, re=60, bob=abs(math.sin(t * 2 * math.pi * 2.6)) * 18)
        elif t < arr:
            run_pose(p, t, run0, 2.7, 46)
            p.update(expr="happy", la=150, le=10, ra=150, re=10)   # arms up, whooo
        elif t < 9.1:
            p.update(expr="shock", lean=12 * (1 - skid), la=150 - 100 * skid, ra=150 - 100 * skid, sweat=1)
        elif t < 11.4:     # BRO. THAT WAS AN OPTICAL ILLUSION?!  hands on his head
            p.update(expr="panic" if t < 10.6 else "shock", la=150, le=-160, ra=150, re=-160,
                     bob=8 * abs(math.sin(t * 11)), tilt=5 * math.sin(t * 5), sweat=2)
        elif t < 19.3:
            p.update(expr="skeptical", look=14, looky=1)
            if t > 17.0:
                p.update(expr="shock", look=12)            # gets it
        elif t < 20.6:
            p.update(expr="skeptical", look=14)
        elif t < 22.7:     # I'm not moving until Theo checks it. arms folded, plants himself
            k = ease(seg(t, 20.65, 20.9))
            p.update(arms="cross", expr="smirk", tilt=-6 * k, bob=-18 * k, legs="jump")
            if t > 21.9:
                p.update(blink=True)                        # smug eyes-closed nod
        elif t < T_ZOOM:
            p.update(arms="cross", expr="smirk", look=16, legs="jump", bob=-18)
            if t > 24.35:
                p.update(look=18, expr="skeptical")
        else:              # Theo says it's real -> GONE
            k = seg(t, T_ZOOM, T_ZOOM + 1.2)
            pos = lerp2(CREST_POS["jax"], (9.0, 15.5), ease(min(1, k * 1.05)))
            face = (1.0, 0.0)
            run_pose(p, t, T_ZOOM, 4.0, 50)
            p.update(expr="happy", lean=-14, la=150, le=10, ra=150, re=10, bob=abs(math.sin((t - T_ZOOM) * 25)) * 22)
            ex["zoom"] = 1
        return pos, face, p, ex

    # theo
    p.update(expr="skeptical", blink=blink(t, 1.7, 6.8, 13.0, 21.5))
    if t < run0:
        p.update(look=10, expr="skeptical")
        if t > 3.6:
            p.update(expr="shock", la=40, le=40)
    elif t < arr:   # jogs behind, reluctant
        run_pose(p, t, run0, 1.9, 22)
        p.update(expr="deadpan" if t < 5.9 else "smile", lean=-3, sweat=1, la=30, le=80, ra=30, re=80)
        if START["theo0"] <= t < START["theo0"] + 1.3:
            p.update(expr="shock", ra=150, re=0)            # guys... wait up!
    elif t < 11.4:
        p.update(expr="deadpan", sweat=1, look=-10, la=30, le=60, ra=30, re=60, bob=4 * abs(math.sin(t * 4)))
    elif t < 19.3:  # explains: one finger up, then a sweeping 'step aside' hand
        k = ease(seg(t, 11.5, 11.8))
        p.update(expr="smile", ra=lerp(10, 150, k), re=lerp(6, 0, k), tilt=-3)
        if t > 16.2:
            p.update(ra=110, re=-20, expr="smirk")
    elif t < 22.7:
        p.update(expr="skeptical", look=-16)
        if t > 20.8:
            p.update(expr="happy", look=-16)                # proud of Jax
    elif t < START["theo3"] - 0.4:
        p.update(expr="happy", ra=110, re=-20, look=-10)    # gestures: see?
    elif t < T_ZOOM:  # checks with binoculars
        k = ease(seg(t, START["theo3"] - 0.4, START["theo3"] - 0.1))
        p.update(expr="neutral", la=lerp(10, BINOC["la"], k), le=lerp(6, BINOC["le"], k),
                 ra=lerp(10, BINOC["ra"], k), re=lerp(6, BINOC["re"], k), look=0)
        ex["binoc"] = k
    else:
        k = seg(t, T_ZOOM, T_ZOOM + 0.4)
        p.update(expr="shock" if k < 1 else "deadpan", la=lerp(130, 10, k), le=lerp(95, 6, k), ra=lerp(130, 10, k),
                 re=lerp(95, 6, k), look=-20, tilt=-12 * math.sin(min(1, k) * math.pi), sweat=1)
        ex["binoc"] = 1 - k
    return pos, face, p, ex


# ------------------------------------------------------------------ extra 2D bits
def draw_binoc(c, k):
    if k <= 0.02:
        return
    c.save()
    c.translate(0, -398 + (1 - k) * 120)
    for dx in (-30, 30):
        tb.rrect(c, dx - 24, -24, 48, 52, 12)
        tb.fs(c, rgb("#2b2a2f"), 6)
        c.arc(dx, 4, 15, 0, 2 * math.pi)
        tb.fs(c, rgb("#7fb8d8"), 4)
    tb.rrect(c, -10, -12, 20, 18, 4)
    tb.fs(c, rgb("#2b2a2f"), 4)
    c.restore()


def draw(c, who, t, back=False):
    _, _, p, ex = state(who, t)
    p = dict(p)
    if back or p.get("back"):
        p["back"] = True
        p["talk"] = 0
    tb.draw_bro(c, who, p)
    if ex.get("binoc") and not p.get("back"):
        c.save()
        c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
        c.rotate(math.radians(p.get("lean", 0)))
        draw_binoc(c, ex["binoc"])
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
        row = Image.new("RGBA", (3 * 260, 350), (90, 140, 90, 255))
        for i, who in enumerate(WHO):
            row.alpha_composite(sprite(who, t, 0.5), (i * 260, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (4 * 780, ((len(tiles) + 3) // 4) * 350))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 4) * 780, (i // 4) * 350))
    sheet.save(sys.argv[2], quality=85)
