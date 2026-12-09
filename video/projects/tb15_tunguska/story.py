"""TaleBros #15 "The Explosion That Flattened a Forest" (Tunguska, Siberia, 1908): timeline, world state, 2D performances.
Shots: H1 aerial over the flattened radial forest (hook) | H2 a streak across the sky over the peaceful forest, flash |
A1 the camp at dawn | A2 they look up: the streak, the flash | B1 aerial: the shock wave levels the forest | C1 the huge flat
clearing, searching | C2 Theo up close, no crater | D1 look up again | D2 THE DROP: the fireball breaks apart | D3 under the smoke |
E1 the camera pulls away over the radial pattern | black, logo.
"""
import math, os, sys

import cairo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, INK  # noqa: E402
import fillers as FL  # noqa: E402
import taiga as W  # noqa: E402

FPS = 30
PX_PER_M = 320.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")
BROS = WHO

START = {"h": 0.15, "n1": 5.30, "n2": 9.90, "n3": 13.80, "n4": 19.00, "n5": 24.40}
SPEAKER = {}
T_SILENCE = 20.2
T_DROP = 21.0
T_BLACK = 28.2
T_LOGO = 28.5
END = 30.8
F_END = int(round(T_BLACK * FPS)) - 1
AWAY = (9000.0, 9000.0)

SHOTS = [(0.0, "H1"), (2.6, "H2"), (5.3, "A1"), (8.0, "A2"), (9.9, "B1"), (13.8, "C1"), (16.4, "C2"), (19.0, "D1"),
         (T_DROP, "D2"), (22.8, "D3"), (24.4, "E1"), (T_BLACK, "BLACK")]
EVENTS = [(2.6, 4.4, 5.3), (8.0, 9.2, 19.0), (20.2, T_DROP, 24.4)]        # streak start, airburst, effects end
WAVE = (9.4, 12.4)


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


# ------------------------------------------------------------------ world
FRAG_DIRS = [(1, 0.2, 0.5), (-0.8, 0.5, 0.6), (0.1, -1, 0.4), (-0.4, -0.9, 0.7), (0.9, 0.9, 0.3), (-1, -0.1, 0.9), (0.3, 0.2, 1.0)]


def world_state(t):
    st = {"t": t, "shake": 0.0, "burst": W.BURST}
    st["fall_r"] = W.BLAST_R if t < 2.6 else W.BLAST_R * ease(seg(t, *WAVE))
    st["fog"] = 0.0007 if shot_at(t) in ("H1", "B1", "E1") else 0.0022
    st["met"] = ((0, 0, -999), (1, 0, 0), False)
    st["ball"] = (0.0, 0.0)
    st["frag"] = [None] * 7
    st["smoke"] = (0.0,)
    st["flash"] = 0.0
    for ts, tbst, te in EVENTS:
        if not (ts <= t < te):
            continue
        BU = W.BURST3 if ts > 20.0 else W.BURST
        st["burst"] = BU
        if t < tbst:
            u = seg(t, ts, tbst)
            p = tuple(a + (b - a) * u for a, b in zip(W.P0, BU))
            d = tuple(b - a for a, b in zip(W.P0, BU))
            st["met"] = (p, d, True)
            continue
        a = t - tbst
        st["flash"] = max(st["flash"], math.exp(-a * 2.2))
        if a < 2.4:
            st["ball"] = (6 + 52 * (1 - math.exp(-a * 2.0)), 9.0 * math.exp(-a * 1.8) + 0.8)
        for i, dv in enumerate(FRAG_DIRS):
            if 0.12 < a < 3.5:
                n = math.sqrt(sum(c * c for c in dv))
                st["frag"][i] = (tuple(BU[k] + dv[k] / n * (14 + a * 50) for k in range(3)), 5.0 * math.exp(-a * 0.5))
        if a > 0.9:
            st["smoke"] = (min(85.0, 14 + 30 * (a - 0.9)),)
        st["shake"] = max(st["shake"], 0.8 * math.exp(-a * 1.3)) if tbst > 9.0 and shot_at(t) in ("D1", "D2", "D3", "A2") else st["shake"]
    if shot_at(t) == "A2" and t > 9.2:
        st["shake"] = 0.5
    return st


# ------------------------------------------------------------------ 2D performances
def walk_pose(t, rate=10.0, ph=0.0, swing=38):
    sw = math.sin(t * rate + ph)
    return dict(walk=t * rate + ph, la=14 + swing * sw, le=22, ra=14 - swing * sw, re=22, bob=5 * abs(sw))


CAMP_P = {"theo": (-328.6, -45.2), "rex": (-326.0, -46.6), "jax": (-324.8, -44.6)}
FIELD_P = {"theo": (-27.0, -3.8), "rex": (-27.6, -6.4), "jax": (-31.0, -4.9)}


def state(who, t):
    """-> (x, y), facing (unused), pose dict, extras {z: feet height}"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6)
    sh = shot_at(t)

    def ret(x, y):
        return (x, y), (0, 0), p, {"z": W.hgt(x, y)}

    away = (AWAY, (0, 0), p, {"z": 0.0})
    if sh in ("H1", "H2", "B1", "E1"):
        return away
    # ---------------------------------------------------------------- A1: dawn at camp
    if sh == "A1":
        u = t - 5.3
        x, y = CAMP_P[who]
        if who == "rex":
            p.update(expr="smirk", look=-6, la=40, le=60, ra=40, re=60)
        elif who == "theo":
            p.update(expr="deadpan", look=6, looky=2, hold_l="book", la=70, le=100)
        else:
            p.update(expr="grin", look=-8, ra=90 + 25 * math.sin(t * 3.0), re=20, bob=2 * abs(math.sin(t * 3)))
        return ret(x, y)
    # ---------------------------------------------------------------- A2: they look up
    if sh == "A2":
        x, y = CAMP_P[who]
        u = seg(t, 8.0, 8.5)
        look = 4
        if who == "rex":
            p.update(expr="shock" if t > 8.5 else "deadpan", look=look, looky=lerp(0, -14, u), la=20, ra=20)
        elif who == "theo":
            p.update(expr="shock" if t > 8.4 else "skeptical", look=look, looky=lerp(0, -14, u), hold_l="book", la=70, le=100)
        else:
            p.update(expr="shock", look=look, looky=lerp(0, -16, u), la=lerp(20, 130, seg(t, 8.2, 8.8)), le=10)
        return ret(x, y)
    # ---------------------------------------------------------------- C1 / C2: the flattened clearing
    if sh == "C1":
        gx, gy = FIELD_P[who]
        k = ease(seg(t, 13.8, 14.9))
        x, y = lerp(gx - 7, gx, k), lerp(gy - 1, gy, k)
        if 0 < k < 1:
            p.update(walk_pose(t, 9.0, {"theo": 0, "rex": 1.0, "jax": 2.0}[who], 26))
        elif who == "rex":
            p.update(expr="deadpan", look=lerp(4, -6, seg(t, 15.2, 16.0)), looky=0, ra=40, re=30, la=40, le=30)
        elif who == "theo":
            p.update(expr="skeptical", look=-4, looky=6, hold_l="book", la=70, le=100)
        else:
            p.update(expr="shock", look=lerp(6, -8, seg(t, 15.0, 16.0)), looky=-4, la=30, le=20)
        return ret(x, y)
    if sh == "C2":
        gx, gy = FIELD_P[who]
        if who == "rex":
            p.update(expr="skeptical", look=-6, looky=4, la=40, le=60, ra=30, re=20)
        elif who == "theo":
            p.update(expr="deadpan", look=lerp(-4, 8, seg(t, 17.2, 18.4)), looky=10, hold_l="book", la=70, le=100)
        else:
            p.update(expr="shock", look=-8, looky=0, la=20, ra=20)
        return ret(gx, gy)
    # ---------------------------------------------------------------- D1-D3: they look up as the fireball breaks apart
    if sh in ("D1", "D2", "D3"):
        gx, gy = -33.0, {"theo": -5.4, "rex": -3.8, "jax": -2.2}[who]
        u = t - T_DROP
        p.update(back=True, la=12, ra=12, bob=0.0)
        if sh == "D2":
            p.update(looky=-18, ra=lerp(12, 80, seg(u, 0.0, 0.6)) if who == "rex" else 12)
        return ret(gx, gy)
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
