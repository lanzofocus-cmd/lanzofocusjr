"""TaleBros #16 "The Ancient Computer Hidden Underwater" (Antikythera, 1901): timeline, world state and the 2D performances.
Shots: H1 macro orbit round the glowing bronze gears (hook) | H2 drift down onto the wreck | A1 divers walk the seabed |
A2 they look around the wreckage | B1 push to the corroded lump | B2 it is lifted, gears showing | C1 the workshop, scientists
at the table | C2 macro: the cleaned mechanism turning | D1 a Greek headland at dusk, the eclipse begins | D2 THE DROP: totality,
the mechanism glows | D3 pull back over the ruins | E1 museum pull-away | black, logo.
"""
import math, os, sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, INK  # noqa: E402
import sea as W  # noqa: E402

FPS = 30
PX_PER_M = 320.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")
BROS = WHO

START = {"h": 0.15, "n1": 5.30, "n2": 12.20, "n3": 16.50, "n4": 23.41, "n5": 27.40}
SPEAKER = {}
T_SILENCE = 25.2
T_DROP = 25.95
T_BLACK = 35.7
T_LOGO = 36.0
END = 38.3
F_END = int(round(T_BLACK * FPS)) - 1
AWAY = (9000.0, 9000.0)

SHOTS = [(0.0, "H1"), (2.5, "H2"), (5.2, "A1"), (8.5, "A2"), (12.2, "B1"), (14.4, "B2"), (16.5, "C1"), (20.0, "C2"),
         (23.4, "D1"), (T_DROP, "D2"), (28.8, "D3"), (31.6, "E1"), (T_BLACK, "BLACK")]
MODE = {"H1": "lab", "H2": "sea", "A1": "sea", "A2": "sea", "B1": "sea", "B2": "sea", "C1": "lab", "C2": "lab",
        "D1": "coast", "D2": "coast", "D3": "coast", "E1": "lab", "BLACK": "lab"}


def shot_at(t):
    n = SHOTS[0][1]
    for t0, name in SHOTS:
        if t >= t0:
            n = name
    return n


def shot_span(name):
    names = [n for _, n in SHOTS]
    i = names.index(name)
    return SHOTS[i][0], SHOTS[i + 1][0]


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def lerp(a, b, u):
    return a + (b - a) * u


def eclipse(t):
    return ease(seg(t, 23.4, 26.5))


def world_state(t):
    sh = shot_at(t)
    mode = MODE[sh]
    ec = eclipse(t) if mode == "coast" else 0.0
    st = {"t": t, "shake": 0.0, "mode": mode, "eclipse": ec, "cam": (0, 0, 0)}
    st["fog"] = {"sea": 0.042, "lab": 0.004, "coast": 0.0016}[mode]
    st["fog_strength"] = 0.9 * (1.0 - 0.88 * ec) if mode == "coast" else (1.0 if mode == "sea" else 0.5)
    st["sky_k"] = (1.0 - 0.8 * ec) if mode == "coast" else 1.0
    st["bg_strength"] = 1.0
    st["sun_light"] = 4.5 * (1.0 - 0.9 * ec)
    st["sun_col"] = (1.0, 0.78 + 0.1 * ec, 0.55 + 0.35 * ec)
    st["lab_k"] = 1.0 + 0.05 * math.sin(t * 9.0)
    st["table_glow"] = 90.0 * ec * ec
    st["gear_a"] = 0.9 * t + (5.0 * ec if mode == "coast" else 0.0)
    st["lump"] = 0.55 * ease(seg(t, 14.6, 16.2)) if mode == "sea" else 0.0
    st["flash"] = math.exp(-(t - T_DROP) * 2.5) if t >= T_DROP and mode == "coast" else 0.0
    return st


# ------------------------------------------------------------------ 2D performances
def walk_pose(t, rate=10.0, ph=0.0, swing=38):
    sw = math.sin(t * rate + ph)
    return dict(walk=t * rate + ph, la=14 + swing * sw, le=22, ra=14 - swing * sw, re=22, bob=5 * abs(sw))


def floor_z(mode, x, y):
    return W.hsea(x, y) if mode == "sea" else (W.hcoast(x, y) if mode == "coast" else 0.0)


LABP = {"theo": (499.45, 1.45), "rex": (500.65, 1.5), "jax": (498.5, 1.6)}
COASTP = {"theo": (-1004.2, -1.6), "rex": (-1004.4, 0.2), "jax": (-1004.0, 1.9)}


def state(who, t):
    """-> (x, y), facing (unused), pose dict, extras {z: feet height}"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6)
    sh = shot_at(t)
    mode = MODE[sh]
    idx = {"theo": 0, "rex": 1, "jax": 2}[who]

    def ret(x, y):
        return (x, y), (0, 0), p, {"z": floor_z(mode, x, y)}

    away = (AWAY, (0, 0), p, {"z": 0.0})
    if sh in ("H1", "H2"):
        return away
    # ---------------------------------------------------------------- A1: divers walk the seabed
    if sh == "A1":
        u = seg(t, 5.2, 8.5)
        x = lerp(-5.5, -1.8, u) + (idx - 1) * 1.15
        y = -5.2 - 0.25 * (idx % 2)
        p.update(walk_pose(t, 6.5, idx * 1.1, 22))
        p.update(bob=2.0 * abs(math.sin(t * 6.5 + idx)), expr="grin" if who == "jax" else tb.LOOKS[who]["expr"], look=-8)
        return ret(x, y)
    # ---------------------------------------------------------------- A2: they stop and look around the wreckage
    if sh == "A2":
        x0 = lerp(-5.5, -1.8, 1.0) + (idx - 1) * 1.15
        goal = {"theo": (-1.4, -4.6), "rex": (0.4, -4.2), "jax": (1.8, -4.8)}[who]
        k = ease(seg(t, 8.5, 9.4))
        x, y = lerp(x0, goal[0], k), lerp(-5.2 - 0.25 * (idx % 2), goal[1], k)
        if 0 < k < 1:
            p.update(walk_pose(t, 6.5, idx * 1.1, 22))
        else:
            look = 12 * math.sin(t * 0.9 + idx)
            if who == "rex":
                p.update(expr="smirk", look=look, la=30, le=40)
            elif who == "theo":
                p.update(expr="skeptical", look=look, hold_l="book", la=70, le=100)
            else:
                p.update(expr="shock" if t > 10.8 else "grin", look=look + 8, ra=60 + 20 * math.sin(t * 2.4), re=20)
        return ret(x, y)
    # ---------------------------------------------------------------- B1 / B2: at the lump
    if sh in ("B1", "B2"):
        goal = {"theo": (4.5, -2.4), "rex": (1.6, -2.7), "jax": (2.9, -3.8)}[who]
        a0 = {"theo": (-1.4, -4.6), "rex": (0.4, -4.2), "jax": (1.8, -4.8)}[who]
        k = ease(seg(t, 12.2, 13.4))
        x, y = lerp(a0[0], goal[0], k), lerp(a0[1], goal[1], k)
        if 0 < k < 1:
            p.update(walk_pose(t, 6.5, idx * 1.1, 22))
        else:
            if who == "rex":
                p.update(expr="shock", look=-10, looky=2, la=lerp(10, 95, seg(t, 13.4, 14.0)), le=10)
            elif who == "theo":
                p.update(expr="skeptical" if sh == "B1" else "shock", look=10, hold_l="book", la=70, le=100)
            else:
                p.update(expr="shock", look=0, ra=lerp(10, 120, seg(t, 14.4, 15.0)), re=15)
        return ret(x, y)
    # ---------------------------------------------------------------- C1 / C2: the workshop
    if sh in ("C1", "C2"):
        x, y = LABP[who]
        if who == "theo":
            p.update(expr="deadpan" if sh == "C1" else "shock", look=-6 if sh == "C1" else 0, looky=10, hold_l="book", la=70, le=100)
        elif who == "rex":
            p.update(expr="smirk" if sh == "C1" else "shock", look=-8, looky=8, la=40, le=60, ra=30, re=50)
        else:
            p.update(expr="grin" if sh == "C1" else "shock", look=6, looky=8, ra=40 + 15 * math.sin(t * 3.0), re=20)
        return ret(x, y)
    # ---------------------------------------------------------------- D: the headland, the eclipse
    if sh in ("D1", "D2", "D3"):
        x, y = COASTP[who]
        p.update(back=True, la=12, ra=12, bob=0.0)
        if sh == "D2" and who == "rex":
            p.update(ra=lerp(12, 80, seg(t, T_DROP, T_DROP + 0.6)))
        return ret(x, y)
    # ---------------------------------------------------------------- E1: the museum
    if sh == "E1":
        x, y = LABP[who]
        p.update(expr={"theo": "deadpan", "rex": "smirk", "jax": "happy"}[who], look=-4, looky=4)
        return ret(x, y)
    return away


# ------------------------------------------------------------------ drawing
def draw(c, who, t, back=False):
    _, _, p, ex = state(who, t)
    p = dict(p)
    if back or p.get("back"):
        p["back"] = True
        p["talk"] = 0
    tb.draw_bro(c, who, p)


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
