"""TaleBros "The Ocean That Disappeared": timeline, world state (coast.py) and the 2D performance.

Shared by scene.py (Blender: card positions, sprites for shadows/reflections, 3D state) and film.py (crisp vector
bros, overlays, captions, mix). Story beats (shots in SHOTS):
  H1 aerial hook: the sea drains away | D1 Rex: "We can walk on the ocean!", D2 Jax runs out over the seabed,
  D3 Theo: "Wait. This isn't normal." | W1 Theo at a tide pool, W2 pull-back: the whole seabed exposed (shoreline
  overlay), W3a the horizon (a white line), W3b Theo realises | R1 "GUYS! HIGH GROUND!", R2 Rex drags Jax back
  to the beach, R3 uphill past the evacuation sign | P1 the wave from above, P2 low on the beach (DROP),
  P3 behind the bros: the flood, P4 the punchline | black, safety card, logo.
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
import coast as K  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.35, "rex1": 5.25, "theo1": 10.25, "n2": 12.6, "theo2": 22.3, "n3": 32.2, "n4": 35.05,
         "jax1": 38.9, "rex2": 40.85}
SPEAKER = {"rex1": "rex", "theo1": "theo", "theo2": "theo", "jax1": "jax", "rex2": "rex"}
T_RECEDE = (0.6, 4.4)
T_WAVE_ON = 19.0
T_SILENCE = 33.9          # music cuts out, heartbeat
T_DROP = 35.05            # "It was coming back." -- the wave towers over the beach
T_HIT = 36.9              # the wave reaches the beach
T_BLACK = 43.0
T_CARD = 43.3             # safety card
T_LOGO = 46.6
END = 48.2
F_END = int(round(T_BLACK * FPS)) - 1

SHOTS = [(0.0, "H1"), (5.0, "D1"), (8.0, "D2"), (10.1, "D3"), (12.4, "W1"), (15.6, "W2"), (19.6, "W3a"),
         (21.0, "W3b"), (22.2, "R1"), (24.8, "R2"), (27.8, "R3"), (32.0, "P1"), (35.05, "P2"), (36.9, "P3"),
         (38.7, "P4"), (T_BLACK, "BLACK")]
AWAY = (900.0, 900.0)
BOAT0 = K.BOATS[0][:2]                 # the blue boat Jax climbs on (-17, -27)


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


def lerp2(a, b, u):
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))


def blink(t, *times):
    return any(0 <= t - x < 0.12 for x in times)


# ------------------------------------------------------------------ world
def sea_level(t):
    return K.SEA_LOW * ease(seg(t, *T_RECEDE))


def shore_y(t):
    s = sea_level(t)
    return 55.0 * math.log(max(0.02, 1.0 + s / 8.5))


def wave_y(t):
    keys = [(T_WAVE_ON, -1900.0), (24.8, -1300.0), (27.8, -900.0), (32.0, -430.0), (T_DROP, -115.0), (36.0, -42.0),
            (T_HIT, 6.0), (38.0, 31.0), (38.7, 40.0), (60.0, 41.0)]
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, y0), (t1, y1) in zip(keys, keys[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return lerp(y0, y1, u)
    return keys[-1][1]


def wave_H(t):
    return 18.0 + 8.0 * K.sm(-900.0, -90.0, wave_y(t))


def wave_m(t):
    return ease(seg(t, T_HIT, 38.6))


def boats(t):
    sea = sea_level(t)
    out = []
    for i, (bx, by, yaw, _) in enumerate(K.BOATS):
        s_ = 1.0 + 0.25 * (i % 3)
        g = K.height(bx, by)
        rest = g + 0.36 * s_
        bob = 0.12 * math.sin(t * 1.7 + i)
        z = max(sea + bob + 0.1, rest)
        k = K.sm(rest + 0.25, rest - 0.05, sea + 0.1)          # 1 once grounded
        roll = (2.5 * math.sin(t * 1.3 + i)) * (1 - k) + (13.0 if i % 2 else -11.0) * k
        out.append((bx, by, z, roll, 3.0 * k))
    return out


def fog_for(sh):
    blue, grey = (0.62, 0.7, 0.8), (0.48, 0.52, 0.57)
    return {
        "H1": (1400.0, 80.0, 0.45, blue), "W2": (1500.0, 80.0, 0.45, blue), "W3a": (2600.0, 80.0, 0.5, blue),
        "R2": (2200.0, 80.0, 0.45, blue), "R3": (2000.0, 80.0, 0.5, grey), "P1": (1600.0, 80.0, 0.5, grey),
        "P2": (900.0, 60.0, 0.45, grey), "P3": (900.0, 60.0, 0.45, grey), "P4": (900.0, 60.0, 0.45, grey),
        "R1": (1400.0, 60.0, 0.45, blue),
    }.get(sh, (900.0, 60.0, 0.4, blue))


def world_state(t):
    sh = shot_at(t)
    L, Hf, M, C = fog_for(sh)
    dark = ease(seg(t, 26.0, 33.5))
    shake = 0.0
    if sh == "P2":
        shake = 0.15 + 0.6 * seg(t, 35.6, T_HIT)
    elif sh == "P3":
        shake = 0.5 * (1 - seg(t, 36.9, 38.4))
    return dict(
        t=t, fog_L=L, fog_H=Hf, fog_M=M, fog_C=C, sea=sea_level(t), shore_y=shore_y(t), boats=boats(t),
        fish_on=t < 36.0, wave_on=t >= T_WAVE_ON, wave_y=wave_y(t), wave_H=wave_H(t), wave_m=wave_m(t),
        sky=lerp(0.3, 0.13, dark), sun=lerp(3.6, 1.3, dark), disc=True, shake=shake,
    )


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


# ------------------------------------------------------------------ performance helpers
def on_ground(x, y):
    return (x, y), K.height(x, y)


def run_pose(t, ph=0.0, rate=15.0, panic=True, arms_up=False):
    sw = math.sin(t * rate + ph)
    p = dict(walk=t * rate + ph, la=50 + 45 * sw, le=70, ra=50 - 45 * sw, re=70, lean=0, bob=6 * abs(sw))
    if arms_up:
        p.update(la=150 + 15 * sw, le=10, ra=150 - 15 * sw, re=10)
    if panic:
        p.update(expr="panic", sweat=1)
    return p


def path_pt(u):
    """point on the hill path, u=0 bottom .. 1 lookout."""
    (x0, y0), (x1, y1) = K.PATH_A, K.PATH_B
    return lerp(x0, x1, u), lerp(y0, y1, u)


RAIL = {"theo": (12.4, 56.4), "rex": (14.5, 56.2), "jax": (16.6, 56.5)}   # spots at the lookout railing


def state(who, t):
    """-> world pos (x, y), facing (unused: (0,0)), pose dict, extras (z = feet height, ...)"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    sh = shot_at(t)

    def ret(x, y, dz=0.0):
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z + dz}

    if sh == "H1":
        return AWAY, (0, 0), p, {"z": 0.0}

    if sh == "D1":                                    # at the old waterline, the town behind them
        u = t - 5.0
        if who == "rex":
            hop = abs(math.sin(u * 6.5)) * (1 - seg(t, 6.9, 7.2))
            p.update(expr="happy" if not speaking("rex", t) else "grin", la=150, le=20, ra=40, re=10, look=-6, looky=4,
                     bob=60 * hop, legs="jump" if hop > 0.3 else "stand", blink=blink(t, 7.4))
            if t > 6.4:
                p.update(ra=95, re=0, la=40, le=60)       # points out over the seabed (toward camera)
            return ret(0.2, -3.6)
        if who == "theo":
            p.update(expr="skeptical", la=30, le=95, ra=12, re=6, look=8, looky=2, blink=blink(t, 6.2))
            return ret(-2.3, -2.6)
        # jax: already bouncing, then sprints out past the camera
        if t < 6.8:
            p.update(expr="grin", la=130, le=30, ra=130, re=30, look=-4, bob=20 * abs(math.sin(t * 9)))
            return ret(2.4, -4.0)
        k = (t - 6.8)
        p.update(run_pose(t, 0.3, 16, panic=False))
        p.update(expr="happy", la=150, le=15)
        return ret(2.4 + 0.3 * k, -4.0 - 6.5 * k)

    if sh == "D2":                                    # Jax sprints across the seabed, Rex follows, whooping
        u = t - 8.0
        if who == "jax":
            y = -10.0 - 7.0 * u
            p.update(run_pose(t, 0.3, 16, panic=False), expr="happy", la=150, le=15, look=-8)
            hop = K.sm(-16.4, -17.6, y) * (1 - K.sm(-18.4, -19.6, y))   # hops the fish
            p.update(bob=90 * math.sin(math.pi * hop), legs="jump" if hop > 0.05 else "stand")
            if hop > 0.05:
                p.pop("walk", None)
            return ret(3.0, y)
        if who == "rex":
            y = -6.0 - 6.2 * u
            p.update(run_pose(t, 1.7, 14, panic=False), expr="grin", ra=140, re=20, look=-6)
            return ret(1.0, y)
        return AWAY, (0, 0), p, {"z": 0.0}

    if sh == "D3":                                    # Theo stays put: "Wait. This isn't normal."
        if who == "theo":
            k = ease(seg(t, 10.2, 10.45))
            p.update(expr="neutral", ra=lerp(12, 150, k), re=lerp(6, 10, k), la=30, le=95, look=-4, looky=0)
            if t > 11.0:
                p.update(expr="skeptical", ra=lerp(150, 40, ease(seg(t, 11.0, 11.4))), re=90, looky=6)
            return ret(-2.3, -2.6)
        if who == "rex":
            p.update(run_pose(t, 1.7, 13, panic=False), expr="grin")
            return ret(-1.0 - 2.5 * (t - 10.1), -19.0 - 2.6 * (t - 10.1))
        p.update(run_pose(t, 0.3, 15, panic=False), expr="happy", la=150, le=15)
        return ret(3.0 - 3.8 * (t - 10.1), -24.5 - 1.0 * (t - 10.1))

    pool_spot = (K.POOL[0] + 1.6, K.POOL[1] + 0.5)
    if sh == "W1":                                    # Theo walks to the tide pool, kneels: flopping fish
        if who == "theo":
            k = seg(t, 12.4, 13.6)
            x, y = lerp2((-2.3, -5.2), pool_spot, ease(k))
            if k < 1:
                p.update(run_pose(t, 0.0, 10, panic=False), expr="skeptical", la=30, le=95, ra=20, re=10, bob=0, look=-6, looky=8)
            else:
                p.update(legs="kneel", y=75, expr="neutral", la=40, le=40, ra=70, re=20, look=-10, looky=12,
                         blink=blink(t, 14.6))
                if t > 14.8:
                    p.update(expr="skeptical", look=-14)
            return ret(x, y)
        if who == "rex":                              # far out by the blue boat
            p.update(expr="grin", ra=150, re=20, la=60, le=40, look=6)
            return ret(BOAT0[0] + 2.6, BOAT0[1] + 1.6)
        p.update(expr="happy", la=150, le=10, ra=150, re=10, bob=40 * abs(math.sin(t * 5)), legs="jump")
        return ret(BOAT0[0] + 0.3, BOAT0[1] + 0.2, 0.55)   # stands on the stranded boat

    if sh == "W2":                                    # wide: everybody tiny on the empty seabed
        if who == "theo":
            p.update(expr="skeptical", la=30, le=95, ra=12, re=6, look=-8, looky=-6)
            return ret(pool_spot[0] + 0.4, pool_spot[1] - 0.8)
        if who == "rex":
            p.update(expr="grin", ra=150, re=20, la=60, le=40)
            return ret(BOAT0[0] + 2.6, BOAT0[1] + 1.6)
        p.update(expr="happy", la=150, le=10, ra=150, re=10, bob=40 * abs(math.sin(t * 5)), legs="jump")
        return ret(BOAT0[0] + 0.3, BOAT0[1] + 0.2, 0.55)

    if sh in ("W3a", "W3b"):                          # Theo stares at the horizon, then realises
        if who != "theo":
            return AWAY, (0, 0), p, {"z": 0.0}
        x, y = pool_spot[0] + 0.4, pool_spot[1] - 0.8
        if sh == "W3a":
            p.update(back=True, la=12, le=6, ra=12, re=6)
            return ret(x, y)
        k = ease(seg(t, 21.15, 21.4))
        p.update(expr="shock" if t > 21.25 else "neutral", la=lerp(12, 30, k), le=lerp(6, 40, k), ra=lerp(12, 30, k),
                 re=lerp(6, 40, k), look=0, looky=-4, sweat=1 if t > 21.5 else 0)
        return ret(x, y)

    if sh == "R1":                                    # "GUYS! WE NEED TO GET TO HIGH GROUND!"
        if who == "theo":
            p.update(expr="angry", la=120, le=100, ra=120, re=100, look=-14, looky=-2, sweat=1,
                     lean=-4 * seg(t, 22.3, 22.6))
            if t > 23.2:
                p.update(la=40, le=20, ra=150, re=0)      # points back to the hill
            return ret(pool_spot[0] + 0.4, pool_spot[1] - 0.8)
        if who == "rex":
            k = seg(t, 23.4, 23.9)
            p.update(expr="shock" if t > 23.0 else "grin", ra=lerp(150, 30, k), re=20, la=lerp(60, 30, k), le=40, look=10)
            return ret(BOAT0[0] + 2.6, BOAT0[1] + 1.6)
        p.update(expr="happy" if t < 23.3 else "shock", la=150, le=10, ra=150, re=10,
                 bob=40 * abs(math.sin(t * 5)) * (1 - seg(t, 23.3, 23.5)), legs="jump" if t < 23.3 else "stand")
        return ret(BOAT0[0] + 0.3, BOAT0[1] + 0.2, 0.55)

    if sh == "R2":                                    # Rex drags Jax back to the beach (toward the camera)
        u = t - 24.8
        k = ease(seg(t, 24.8, 27.8))
        if who == "rex":
            x, y = lerp2((BOAT0[0] + 2.0, BOAT0[1] + 3.0), (-6.4, 3.0), k)
            p.update(run_pose(t, 0.0, 16), expr="angry", ra=40, re=10, sweat=0)
            p["ra"] = 70 + 10 * math.sin(t * 16)          # arm back: holding Jax's hand
            return ret(x, y)
        if who == "jax":
            x, y = lerp2((BOAT0[0] + 3.4, BOAT0[1] + 2.0), (-4.9, 2.2), k)
            p.update(run_pose(t, 1.3, 16, arms_up=False), la=70 + 10 * math.sin(t * 16))
            return ret(x, y)
        x, y = lerp2((pool_spot[0], pool_spot[1] - 0.8), (-9.0, 6.0), ease(seg(t, 24.8, 27.0)))
        p.update(run_pose(t, 2.1, 15))
        return ret(x, y)

    if sh == "R3":                                    # up the path, past the evacuation sign
        u0 = seg(t, 27.8, 32.0)
        lead = {"theo": 0.035, "rex": 0.0, "jax": -0.035}[who]
        u = max(0.0, lerp(-0.05, 0.62, u0) + lead)
        x, y = path_pt(u)
        side = {"theo": 0.0, "rex": -0.55, "jax": 0.55}[who]
        x, y = x + side * 0.8, y - side * 0.6
        p.update(run_pose(t, {"theo": 0.0, "rex": 1.2, "jax": 2.4}[who], 15))
        if who == "rex":
            p.update(expr="angry", sweat=0, ra=70 + 10 * math.sin(t * 15))
        if who == "jax":
            p.update(la=70 + 10 * math.sin(t * 15))
        return ret(x, y)

    if sh == "P1" and False:                          # (P1 is a wide of the wave: no bros)
        k = ease(seg(t, 32.0, 34.4))
        x0, y0 = path_pt(0.86)
        tx, ty = RAIL[who]
        lag = {"theo": 0.0, "rex": 0.1, "jax": 0.2}[who]
        kk = ease(seg(t, 32.0 + lag, 34.4 + lag))
        x, y = lerp2((x0 + {"theo": 0.0, "rex": -0.6, "jax": 0.6}[who], y0 - 1.0), (tx, ty), kk)
        if kk < 1:
            p.update(run_pose(t, {"theo": 0.0, "rex": 1.2, "jax": 2.4}[who], 15))
        else:
            p.update(expr="shock", la=30, le=40, ra=30, re=40, sweat=1)
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": max(z, K.LK_Z + 0.24)}

    if sh in ("P1", "P2"):
        return AWAY, (0, 0), p, {"z": 0.0}

    if sh == "P3":                                    # backs to the camera at the railing; the flood below
        x, y = RAIL[who]
        p.update(back=True, la=30, le=30, ra=30, re=30)
        if who == "jax":
            p.update(la=150, le=10, ra=150, re=10)
        return (x, y), (0, 0), p, {"z": K.LK_Z + 0.24}

    if sh == "P4":                                    # the punchline
        x, y = RAIL[who]
        if who == "jax":
            k = ease(seg(t, 38.75, 39.1))
            p.update(expr="panic" if t < 38.85 else "deadpan", la=lerp(150, 120, k), le=lerp(10, 140, k),
                     ra=lerp(150, 12, k), re=6, sweat=2, look=-8, looky=4, blink=blink(t, 40.6))
            if t > 40.9:
                p.update(expr="shock", look=-14)
        elif who == "rex":
            p.update(expr="smirk" if t < 40.8 else "deadpan", la=60, le=120, ra=60, re=120, look=12,
                     looky=2, blink=blink(t, 39.6, 41.9))
        else:
            k = ease(seg(t, 41.2, 41.6))
            p.update(expr="skeptical", la=30, le=95, ra=lerp(12, 135, k), re=lerp(6, 150, k), look=6,
                     looky=4 + 6 * k, blink=blink(t, 39.9))
        return (x, y), (0, 0), p, {"z": K.LK_Z + 0.24}

    return AWAY, (0, 0), p, {"z": 0.0}


# ------------------------------------------------------------------ drawing
_NOW = [0.0]


def draw(c, who, t, back=False):
    _NOW[0] = t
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
