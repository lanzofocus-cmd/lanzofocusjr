"""TaleBros #13 "The Bank Robbery Through a Tunnel" (Baker Street, London, 1971): timeline, world state and the 2D
performances (the narrator carries the story; Rex, Theo, Jax are fictional stand-ins who act it out).

Shots (SHOTS):
  H1 the bank's locked front door, a constable tries the gate | H2 whip-pan to the shop's coal-hole, dive through it
  A1 aerial swoop over night London | A2 the bros walk to the shop (Sherlock-style plan) | S1 inside the shop
  S2a cut-away pan: shop / restaurant / bank above, the tunnel below | S2b follow Rex and Jax along the tunnel
  V1 the vault: safe-deposit boxes open one after another | V2 pull back along the tunnel: every box empty
  R0 (silence) Theo on a rooftop with a walkie-talkie | R1 (DROP) radio waves cross the city | R2 the radio room
  R3 the phone call | R4 the police car arrives | R5a constables try the front gate, all looks fine
  R5b the gang freezes below | E1 the tower crane: vault, street, roof | black, logo.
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
import fillers as FL  # noqa: E402
import bank as K  # noqa: E402

FPS = 30
PX_PER_M = 320.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax", "bob1", "bob2", "op")
BROS = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"h": 0.15, "n1": 4.30, "n2": 9.50, "n3": 15.20, "n4": 22.00, "n5": 27.55}
SPEAKER = {}                                      # narrator only
T_SILENCE = 20.9
T_DROP = 22.0
T_BLACK = 31.0
T_LOGO = 31.3
END = 33.6
F_END = int(round(T_BLACK * FPS)) - 1
AWAY = (900.0, 900.0)

SHOTS = [(0.0, "H1"), (2.15, "H2"), (4.25, "A1"), (6.95, "A2"), (9.45, "S1"), (11.9, "S2a"), (13.4, "S2b"),
         (15.2, "V1"), (18.0, "V2"), (20.85, "R0"), (21.95, "R1"), (23.45, "R2"), (25.2, "R3"), (26.0, "R4"),
         (27.5, "R5a"), (28.5, "R5b"), (29.3, "E1"), (T_BLACK, "BLACK")]
SECTION = {"S2a", "S2b", "E1"}                    # cut-away shots: the road is hidden, the cavities are open to the camera
COVER = {"H2", "V1", "V2", "R5b"}                 # shots inside the tunnel / vault: the open front is closed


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


def blink(t, *times):
    return any(abs(t - x) < 0.07 for x in times)


def bus_x(t):
    return -20.0 + 13.0 * (t - 5.5)


def police(t):
    """-> (x, y, yaw, lamps on). Arrives from the west at ~10 m/s, brakes, stops near the bank."""
    t0, t1 = 25.9, 27.2
    if t < 25.6:
        return -200.0, -4.0, 0.0, False
    u = seg(t, t0, t1)
    x = -16.0 + 17.4 * (1 - (1 - u) ** 2) if t >= t0 else -16.0 + 10.0 * (t - 25.6)
    return x, -4.0, 0.0, True


def world_state(t):
    sh = shot_at(t)
    px, py, pyaw, pon = police(t)
    return {"t": t, "bus_x": bus_x(t), "pol_x": px, "pol_y": py, "pol_yaw": pyaw, "pol_on": pon,
            "section": sh in SECTION, "cover": sh in COVER, "shake": 0.0}


# ------------------------------------------------------------------ the 2D performances
def talk_mouth(t, a, b):
    return 0.0 if not (a <= t < b) else 0.5 + 0.5 * math.sin(t * 17.0)


def walk_pose(t, rate=10.0, ph=0.0, swing=38):
    sw = math.sin(t * rate + ph)
    return dict(walk=t * rate + ph, la=14 + swing * sw, le=22, ra=14 - swing * sw, re=22, bob=5 * abs(sw))


def pos_in(shot):
    pass


def state(who, t):
    """-> (x, y), facing (unused), pose dict, extras {z: feet height}"""
    p = dict(expr=(tb.LOOKS[who]["expr"] if who in tb.LOOKS else "neutral"), la=10, le=6, ra=10, re=6)
    sh = shot_at(t)
    z_pav = K.PAV_Z

    def ret(x, y, z):
        return (x, y), (0, 0), p, {"z": z}

    away = (AWAY, (0, 0), p, {"z": 0.0})
    TUN_Z = K.CAV_Z0 + 0.06
    ROOF_REST = K.ROOF["rest"] + 0.12

    # ---------------------------------------------------------------- H1 / H2: the constable on his rounds
    if who == "bob1" and sh in ("H1", "H2"):
        if t < 0.8:
            x = 7.4 - 2.4 * t
            p.update(walk_pose(t, 9.0, 0.0, 30), expr="neutral")
        elif t < 1.45:
            x = 5.48
            k = ease(seg(t, 0.8, 1.0))
            tug = math.sin((t - 1.0) * 26.0) * 6 if t > 1.0 else 0
            p.update(ra=lerp(8, 95, k) + tug, re=lerp(6, 6, k), look=-10 if t < 1.2 else 10, expr="puzzled" if t > 1.25 else "neutral")
        else:
            x = 5.48 - 2.4 * (t - 1.45)
            p.update(walk_pose(t, 9.0, 0.0, 30), expr="neutral")
        return ret(x, 1.9, z_pav)

    # ---------------------------------------------------------------- H2: the gang walks away in the tunnel (seen from behind)
    if sh == "H2" and who in ("rex", "jax"):
        if t > 3.75:
            u = t - 3.75
            if who == "rex":
                p.update(walk_pose(t, 7.0, 0.0, 22), back=True, hold_l=FL.lantern, la=80, le=40)
                return ret(-12.4 + 1.0 * u, 1.45, TUN_Z)
            p.update(walk_pose(t, 7.0, 1.7, 22), back=True, hold_r=FL.bag(1.0), ra=40, re=40)
            return ret(-13.8 + 1.0 * u, 1.45, TUN_Z)
        return away

    # ---------------------------------------------------------------- A2: the three walk to the shop
    if sh == "A2" and who in BROS:
        u = t - 6.95
        sp = 3.2
        off = {"rex": 0.0, "theo": -1.5, "jax": -3.0}[who]
        x = -26.0 + off + sp * u
        ph = {"rex": 0.0, "theo": 2.0, "jax": 4.0}[who]
        p.update(walk_pose(t, 10.0, ph, 34))
        if who == "rex":
            p.update(expr="smirk", ra=20 - 30 * math.sin(t * 10), re=10, look=6)
            if t > 8.9:
                p.update(ra=100, re=0, look=10)
        elif who == "theo":
            p.update(expr="skeptical", hold_l="book", la=70, le=100, look=-4, ra=14 - 30 * math.sin(t * 10 + 2.0))
        else:
            p.update(expr="grin", look=-6, la=20 - 30 * math.sin(t * 10 + 4.0))
            if 8.0 < t < 8.9:
                p.update(ra=125, re=15, looky=-4)
        return ret(x, 1.55 if who == "rex" else 1.45, z_pav)

    # ---------------------------------------------------------------- S1: inside the shop
    if sh == "S1" and who in BROS:
        u = t - 9.45
        goal = {"rex": (-17.4, 6.4), "theo": (-19.2, 5.6), "jax": (-16.0, 5.5)}[who]
        start = {"rex": (-15.6, 3.2), "theo": (-15.2, 3.0), "jax": (-15.0, 2.9)}[who]
        delay = {"rex": 0.0, "theo": 0.35, "jax": 0.6}[who]
        k = ease(seg(u, delay, delay + 1.15))
        x, y = lerp(start[0], goal[0], k), lerp(start[1], goal[1], k)
        walking = 0.0 < k < 1.0
        if walking:
            p.update(walk_pose(t, 10.0, 0.0 if who == "rex" else 2.0, 30))
        if who == "rex":
            p.update(expr="smirk", look=0)
            if k >= 1.0:
                p.update(ra=150, re=20)                                 # holds up the shop key
                p["hold_r"] = key_prop
        elif who == "theo":
            p.update(expr="skeptical", hold_l="book", la=70, le=100, look=6 * math.sin(t * 2.5), looky=-4)
        else:
            p.update(expr="grin", look=-6 * math.sin(t * 3), la=130 * (k if k >= 1.0 else 0) + 10, le=20)
        return ret(x, y, z_pav)

    # ---------------------------------------------------------------- S2a / S2b: Rex and Jax in the tunnel (cut-away)
    if sh in ("S2a", "S2b") and who in ("rex", "jax"):
        if sh == "S2a":
            x0 = -19.0 + 2.0 * (t - 11.9)
        else:
            x0 = -8.0 + 2.6 * (t - 13.4)
        if who == "rex":
            p.update(walk_pose(t, 8.0, 0.0, 22), expr="smirk", hold_l=FL.lantern, la=80, le=40, look=8)
            return ret(x0 + 1.4, 1.45, TUN_Z)
        p.update(walk_pose(t, 8.0, 1.7, 22), expr="grin", hold_r=FL.bag(1.0), ra=40, re=40, look=8)
        return ret(x0, 1.5, TUN_Z)

    # ---------------------------------------------------------------- V1: emptying the boxes
    if sh == "V1" and who in ("rex", "jax"):
        u = t - 15.2
        bulge = 1.0 + 0.7 * seg(t, 15.6, 18.2)
        if who == "jax":
            reach = math.sin(t * 5.0) * 12
            p.update(expr="grin", ra=140 + reach, re=20, hold_l=FL.bag(bulge), la=40, le=50, look=8, looky=-6)
            x = 6.5 + 0.9 * seg(t, 15.2, 18.0) if False else 5.2 + 2.2 * seg(t, 15.6, 18.0)
            return ret(x, 5.0, K.CAV_Z0 + 0.0)
        p.update(expr="smirk", hold_l=FL.lantern, la=75, le=45, look=-6, ra=10)
        if 16.8 < t < 17.4:
            p.update(expr="neutral", look=-12)
        return ret(4.6, 4.2, K.CAV_Z0 + 0.0)

    # ---------------------------------------------------------------- V2: they head for the opening, bags full, every box open behind them
    if sh == "V2" and who in ("rex", "jax"):
        u = seg(t, 18.2, 20.7)
        if who == "rex":
            x, y = lerp(8.0, 2.0, u), lerp(4.4, 1.45, u)
            p.update(walk_pose(t, 8.0, 0.0, 22), expr="smirk", hold_l=FL.lantern, la=80, le=40, hold_r=FL.bag(1.7), ra=30, re=50)
            return ret(x, y, K.CAV_Z0 + 0.03)
        v = seg(t, 18.4, 20.7)
        x, y = lerp(7.2, 2.2, v), lerp(5.0, 1.55, v)
        p.update(walk_pose(t, 8.0, 1.7, 22), expr="happy", hold_r=FL.bag(1.7), ra=30, re=50)
        return ret(x, y, K.CAV_Z0 + 0.03)

    # ---------------------------------------------------------------- R0 / R1 / R5 / E1: Theo, the lookout
    if who == "theo" and sh in ("R0", "R1", "R5a", "R5b", "E1"):
        p.update(expr="neutral", hold_r=FL.walkie, ra=135, re=125)
        if sh == "R0":
            p.update(talk=talk_mouth(t, 21.0, 21.6), look=lerp(-8, 10, seg(t, 21.2, 21.9)), looky=2)
            if t > 21.6:
                p.update(ra=40, re=60)
        if sh == "R1":
            p.update(expr="skeptical", ra=40, re=60, look=8)
        if sh in ("R5a", "R5b", "E1"):
            p.update(expr="skeptical", ra=20, re=40, look=-4)
        return ret(-2.8, 3.75, ROOF_REST)

    # ---------------------------------------------------------------- the radio room
    if who == "op" and sh in ("R2", "R3"):
        if sh == "R2":
            p.update(lean=4 * math.sin(t * 2.0))
            lean = 5 + 3 * math.sin(t * 3.0)
            p.update(lean=-lean)
        else:
            p.update(phone=ease(seg(t, 25.3, 25.65)), lean=-2)
        return ret(K.RX + 1.75, 2.45, 0.05)

    # ---------------------------------------------------------------- the police: car, then the constables at the gate
    if who in ("bob1", "bob2") and sh in ("R4", "R5a", "E1"):
        k = 1.0 if who == "bob1" else 1.35
        if sh == "R4":
            u = seg(t, 27.0, 27.5)
            if t < 27.0:
                return away
            x0, y0 = (1.4, -3.2) if who == "bob1" else (0.6, -3.2)
            gx = 3.6 if who == "bob1" else 4.6
            x, y = lerp(x0, gx, ease(u)), lerp(y0, 1.9, ease(u))
            z = lerp(0.0, z_pav, u)
            p.update(walk_pose(t, 10.0, 0.0 if who == "bob1" else 2.0, 30), expr="neutral")
            return ret(x, y, z)
        gx = 3.6 if who == "bob1" else 4.6
        if sh == "R5a":
            u = t - 27.5
            if who == "bob1":
                tug = math.sin(u * 20.0) * 8 if u < 0.7 else 0.0
                p.update(ra=95 + tug, re=6, expr="neutral", look=-8)
                if u > 0.75:
                    p.update(ra=8, expr="shrug")
            else:
                p.update(expr="puzzled" if u < 0.6 else "shrug", la=60 if u > 0.75 else 8, le=70 if u > 0.75 else 6, look=8)
            return ret(gx, 1.9, z_pav)
        u = t - 29.3
        x = gx + (-0.3 if who == "bob1" else 0.3) * u * 1.5
        p.update(walk_pose(t, 9.0, 0.0 if who == "bob1" else 2.0, 26), expr="neutral")
        return ret(x, 1.9, z_pav)

    # ---------------------------------------------------------------- R5b / E1: the gang freezes (and breathes out)
    if sh in ("R5b", "E1") and who in ("rex", "jax"):
        if who == "rex":
            p.update(expr="panic", sweat=1, hold_l=FL.lantern, la=75, le=45, look=0, looky=-10)
            if sh == "E1":
                p.update(expr="neutral", sweat=0, look=10, looky=-8)
            return ret(5.0, 3.8, K.CAV_Z0 + 0.0)
        p.update(expr="shock", hold_l=FL.bag(1.7), la=40, le=50, look=0, looky=-10)
        if sh == "E1":
            p.update(expr="neutral", look=10, looky=-8)
        return ret(6.7, 4.4, K.CAV_Z0 + 0.0)

    return away


def key_prop(c, hx, hy, d):
    c.save()
    c.translate(hx, hy)
    c.arc(0, -6, 17, 0, 2 * math.pi)
    tb.fs(c, rgb("#e0b840"), 5)
    c.move_to(0, 11)
    c.line_to(0, 70)
    c.move_to(0, 50)
    c.line_to(18, 50)
    c.move_to(0, 66)
    c.line_to(15, 66)
    c.set_source_rgb(*INK)
    c.set_line_width(17)
    c.stroke_preserve()
    c.set_source_rgb(*rgb("#e0b840"))
    c.set_line_width(9)
    c.stroke()
    c.restore()


# ------------------------------------------------------------------ drawing
def draw(c, who, t, back=False):
    _, _, p, ex = state(who, t)
    p = dict(p)
    if who == "bob1" or who == "bob2":
        FL.draw_bobby(c, p)
        return
    if who == "op":
        FL.draw_operator(c, p)
        return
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


if __name__ == "__main__":  # pose sheet: python3 story.py T1,T2,... out.jpg
    from PIL import Image
    ts = [float(x) for x in sys.argv[1].split(",")]
    tiles = []
    for t in ts:
        row = Image.new("RGBA", (6 * 300, 370), (70, 80, 100, 255))
        for i, who in enumerate(WHO):
            row.alpha_composite(sprite(who, t, 0.5), (i * 300, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (2 * 1800, ((len(tiles) + 1) // 2) * 370))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 2) * 1800, (i // 2) * 370))
    sheet.save(sys.argv[2], quality=85)
