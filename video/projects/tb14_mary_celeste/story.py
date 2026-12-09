"""TaleBros #14 "The Ship Without Its Crew" (Mary Celeste, Atlantic, 1872): timeline, world state and the 2D performances
(the narrator carries the story; Rex, Theo, Jax are fictional stand-ins in the boarding party).

Shots (SHOTS):
  H1 low over the sea, the ship's stern (name board) emerges from the fog | H2 fast fly-over of the empty deck, the door swinging
  A1 the boarding party in a rowing boat | A2 alongside the towering hull | B1 Rex climbs over the rail | B2 the deck: nobody
  C1 the saloon, the table still set | C2 the captain's cabin, belongings | D1 afloat: low along the hull | D2 THE DROP, the empty
  lifeboat chocks | D3 they look out to sea | E1 the camera pulls away, the ship fades into the fog | black, logo.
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

FPS = 30
PX_PER_M = 320.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")
BROS = WHO
DECK_Z = 2.0

START = {"h": 0.15, "n1": 5.60, "n2": 12.80, "n3": 17.40, "n4": 22.20, "n5": 28.40}
SPEAKER = {}
T_SILENCE = 23.4
T_DROP = 24.1
T_BLACK = 32.6
T_LOGO = 32.9
END = 35.2
F_END = int(round(T_BLACK * FPS)) - 1
AWAY = (900.0, 900.0)

SHOTS = [(0.0, "H1"), (2.4, "H2"), (5.4, "A1"), (9.0, "A2"), (12.6, "B1"), (15.0, "B2"), (17.4, "C1"), (19.8, "C2"),
         (22.0, "D1"), (T_DROP, "D2"), (26.6, "D3"), (28.4, "E1"), (T_BLACK, "BLACK")]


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
LADDER_X = -0.45
BOAT_END = (-0.4, -4.65)


def boat(t):
    """-> (x, y, z, roll, pitch, yaw): the boarding party's boat rows in from the stern side and ties up at the ladder."""
    if t < 5.0:
        return (-200.0, -8.0, 0.0, 0.0, 0.0, 0.0)
    s = 3.0 * min(t - 5.4, 6.0)
    if t > 11.4:
        s = 18.0 + 3.6 * ease(seg(t, 11.4, 12.6))
    x = -22.0 + s
    y = lerp(-8.0, BOAT_END[1], ease(seg(t, 5.4, 12.6)))
    amp = 1.0 if t < 12.6 else 0.6
    return (x, y, 0.05 * amp * math.sin(t * 2.2), 0.05 * amp * math.sin(t * 1.7), 0.03 * amp * math.sin(t * 2.1 + 1.0),
            0.04 * math.sin(t * 0.9))


def door_angle(t):
    """the deckhouse door swinging in the wind (radians, outward)."""
    return 0.85 + 0.55 * math.sin(t * 0.9) + 0.18 * math.sin(t * 2.3 + 1.0)


def world_state(t):
    bx, by, bz, rl, pt, yw = boat(t)
    return {"t": t, "shake": 0.0, "boat": (bx, by, bz, rl, pt), "boat_yaw": yw, "door": door_angle(t)}


# ------------------------------------------------------------------ 2D performances
def walk_pose(t, rate=10.0, ph=0.0, swing=38):
    sw = math.sin(t * rate + ph)
    return dict(walk=t * rate + ph, la=14 + swing * sw, le=22, ra=14 - swing * sw, re=22, bob=5 * abs(sw))


def climb_pose(t, ph=0.0):
    sw = math.sin(t * 7.0 + ph)
    return dict(la=150 + 14 * sw, le=10, ra=150 - 14 * sw, re=10, bob=3 * abs(sw), look=0, looky=-8, expr="neutral")


def boarding(who, t, t0):
    """climb the rope ladder at the port side, step over the rail onto the deck. -> (x, y, z, climbing?)"""
    dx = {"rex": 0.0, "theo": 0.55, "jax": 0.3}[who]
    x = LADDER_X + dx - 0.25
    k1 = seg(t, t0, t0 + 0.9)             # up the ladder to the rail
    k2 = seg(t, t0 + 0.9, t0 + 1.5)       # over the rail onto the deck
    bx, by, bz, _, _, _ = boat(t)
    if t < t0:
        return None
    y = lerp(by, -3.95, ease(min(1.0, k1 * 1.0)))
    z = lerp(bz + 0.12, 3.15, ease(k1))
    if k2 > 0:
        y = lerp(-3.95, -2.7, ease(k2))
        z = lerp(3.15, DECK_Z, ease(k2))
    return x, y, z, k2 < 1.0


def state(who, t):
    """-> (x, y), facing (unused), pose dict, extras {z: feet height}"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6)
    sh = shot_at(t)

    def ret(x, y, z):
        return (x, y), (0, 0), p, {"z": z}

    away = (AWAY, (0, 0), p, {"z": 0.0})
    if sh in ("H1", "H2", "D1"):
        return away
    bx, by, bz, rl, pt, yw = boat(t)

    # ---------------------------------------------------------------- A1 / A2: in the boat (until they climb)
    if sh in ("A1", "A2") or (sh == "B1" and t < {"rex": 13.0, "theo": 14.2, "jax": 14.7}[who]):
        off = {"theo": 1.15, "rex": -0.15, "jax": -1.2}[who]
        z = bz + 0.12 + off * pt * 0.8
        rock = 6 * math.sin(t * 2.2 + off)
        p.update(lean=rock * 0.5)
        up = sh == "A2" or sh == "B1"
        if who == "theo":
            p.update(expr="skeptical", hold_l=FL.spyglass, la=120 if not up else 20, le=60 if not up else 10, look=8, looky=-6 if up else 0)
        elif who == "rex":
            p.update(expr="smirk" if sh == "A1" else "neutral", look=8, looky=-8 if up else 0, ra=20, re=10)
            if up:
                p.update(la=18, ra=10)
        else:
            sw = math.sin(t * 3.0)
            p.update(expr="grin" if sh == "A1" else "shock", hold_r=FL.oar, ra=20 + 20 * sw, re=15, look=6, looky=-8 if up else 0)
        return ret(bx + off, by, z)

    # ---------------------------------------------------------------- B1 / B2: boarding
    t0 = {"rex": 13.0, "theo": 14.2, "jax": 14.7}[who]
    if sh in ("B1", "B2") and t >= t0:
        x, y, z, climbing = boarding(who, t, t0)
        if climbing:
            p.update(climb_pose(t, {"rex": 0.0, "theo": 1.3, "jax": 2.1}[who]))
            return ret(x, y, z)
        goal = {"rex": (-1.7, -1.5), "theo": (-0.3, -2.2), "jax": (-2.8, -2.5)}[who]
        k = ease(seg(t, t0 + 1.5, t0 + 2.4)) if sh in ("B1", "B2") else 1.0
        px, py = lerp(x, goal[0], k), lerp(y, goal[1], k)
        if 0 < k < 1:
            p.update(walk_pose(t, 9.0, 0.5, 26))
        else:
            if who == "rex":
                p.update(expr="deadpan", look=lerp(8, -10, seg(t, 15.4, 16.6)), looky=-2, ra=40, re=30, la=40, le=30)
            elif who == "theo":
                p.update(expr="skeptical", look=-8 + 14 * math.sin(t * 1.3), la=10, ra=10)
            else:
                p.update(expr="shock", look=lerp(10, -10, seg(t, 15.6, 16.8)), la=30, le=20)
        if sh == "B2" and t > 16.5:                                           # drift toward the deckhouse door
            u = ease(seg(t, 16.5, 17.4))
            px, py = lerp(px, {"rex": -3.6, "theo": -3.3, "jax": -3.0}[who], u), lerp(py, {"rex": -0.4, "theo": 0.5, "jax": -1.0}[who], u)
            p.update(walk_pose(t, 9.0, 0.5, 26))
        return ret(px, py, DECK_Z)

    # ---------------------------------------------------------------- C1: the saloon, the table still set
    if sh == "C1":
        u = t - 17.4
        if who == "jax":
            p.update(expr="shock", look=lerp(8, -8, seg(t, 18.0, 19.0)), looky=-4, la=70 * seg(t, 18.4, 19.0) + 10, le=30)
            return ret(-5.25, 0.9, DECK_Z)
        gx = {"rex": -6.1, "theo": -6.9}[who]
        gy = {"rex": -0.3, "theo": 1.2}[who]
        dl = {"rex": 0.0, "theo": 0.5}[who]
        k = ease(seg(u, dl, dl + 1.1))
        x, y = lerp(-4.0, gx, k), lerp(0.0, gy, k)
        if 0 < k < 1:
            p.update(walk_pose(t, 9.0, 0.5, 26))
        elif who == "rex":
            p.update(expr="deadpan", look=lerp(6, -8, seg(t, 18.6, 19.6)), looky=3, la=30, le=25)
        else:
            p.update(expr="skeptical", look=-6, looky=6, la=10)
        return ret(x, y, DECK_Z)

    # ---------------------------------------------------------------- C2: the captain's cabin
    if sh == "C2":
        if who == "jax":
            return away
        if who == "rex":
            p.update(expr="deadpan", look=lerp(-6, 8, seg(t, 20.2, 21.4)), looky=4, la=40, le=60)
            return ret(-10.2, -0.75, DECK_Z)
        p.update(expr="skeptical", look=lerp(8, -6, seg(t, 20.4, 21.6)), looky=2, la=20, ra=60, re=40)
        return ret(-10.5, 0.75, DECK_Z)

    # ---------------------------------------------------------------- D2 / D3 / E1: on deck, the empty chocks, the open sea
    if sh == "D2":
        pos = {"rex": (-2.3, -0.9), "theo": (-3.0, 0.8), "jax": (-3.7, -0.3)}[who]
        u = t - T_DROP
        if who == "rex":
            p.update(expr="shock" if u > 0.3 else "deadpan", look=0, looky=lerp(-2, 8, seg(u, 0.3, 1.0)), la=20, ra=20)
        elif who == "theo":
            p.update(expr="skeptical" if u < 0.4 else "shock", look=-6, looky=8, hold_l="book", la=70, le=100)
        else:
            p.update(expr="shock", look=10, looky=6, la=20, ra=20)
        return ret(*pos, DECK_Z)
    if sh == "D3":
        pos = {"rex": (1.6, -3.0), "theo": (0.4, -3.0), "jax": (2.8, -3.0)}[who]
        p.update(back=True, la=12, ra=12, bob=0.0)
        if who == "rex":
            p.update(ra=40, re=20)
        return ret(*pos, DECK_Z)
    if sh == "E1":
        pos = {"rex": (1.6, -3.0), "theo": (0.4, -3.0), "jax": (2.8, -3.0)}[who]
        p.update(la=12, ra=12, bob=0.0, expr="deadpan")
        return ret(*pos, DECK_Z)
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
