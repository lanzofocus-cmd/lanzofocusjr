"""TaleBros "The Island That Moved": timeline, world state (island.py) and the 2D performance.

Shared by scene.py (Blender: card positions, sprites for shadows/reflections, 3D state) and film.py (crisp vector
bros, overlays, captions, mix). Story beats (shots in SHOTS):
  H1 aerial hook (map overlay) | B1-B3 the boat on rough sea, Jax spots land | J1 landing on the beach,
  J2 fly-through the jungle (the trees start turning), J3 Jax: "why is that tree looking at me?" |
  M1 Theo kneels at the glyph ring, M2 the countdown runs out, M3 the tower rises: "We need to leave. Now." |
  T1 pull-away, the sea swirls, T2 the eye opens (DROP), T3 Jax: "I'm not staying for breakfast!" |
  R1 the sprint to the boat, R2 the creature rises (wide) | black + logo.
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
import island as K  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.2, "n2": 4.7, "jax1": 9.45, "n3": 11.1, "jax2": 16.85, "n4": 19.35, "theo1": 26.3,
         "n5": 28.9, "n6": 33.0, "jax3": 35.55, "n7": 39.75}
SPEAKER = {"jax1": "jax", "jax2": "jax", "theo1": "theo", "jax3": "jax"}
T_TREES = 14.9           # "the trees were moving..."
T_GLYPH_ON = (19.5, 20.9)
T_COUNT = (22.55, 24.5)  # glyphs go out one by one
T_RED = 24.55            # ring flares red; the ground shakes
T_RISE = (24.95, 27.7)   # the tower rises
T_RUN_BACK = 28.15
T_SILENCE = 31.8         # music cuts out
T_SURFACE = (32.15, 33.35)
T_LID = (33.55, 34.15)
T_DROP = 34.2            # the eye is open: DROP
T_BLACK = 43.75
T_LOGO = 44.0
END = 45.6
F_END = int(round(T_BLACK * FPS)) - 1

SHOTS = [(0.0, "H1"), (4.5, "B1"), (7.4, "B2"), (9.2, "B3"), (10.8, "J1"), (13.2, "J2"), (16.4, "J3"),
         (19.1, "M1"), (22.2, "M2"), (24.7, "M3"), (28.6, "T1"), (32.6, "T2"), (35.3, "T3"), (37.2, "R1"),
         (39.7, "R2"), (T_BLACK, "BLACK")]
AWAY = (900.0, 900.0)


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
    return any(0 <= t - x < 0.12 for x in times)


# ------------------------------------------------------------------ world state
def lift(t):
    if t < 31.4:
        return 0.0
    if t < 39.7:
        return 2.6 * ease(seg(t, 31.4, 33.6)) + 2.4 * seg(t, 33.6, 39.7)
    return 5.0 + 8.0 * ease(seg(t, 39.7, 43.7))


def ground(x, y, t):
    return K.height(x, y) + lift(t)


def boat_state(t):
    """-> x, y, z, yaw, pitch, roll (deg); local +X is the bow."""
    sh = shot_at(t)
    if t < 10.8:                                  # crossing toward the island (north)
        y = -395 + 8.5 * (t - 4.5) - 2.0 * seg(t, 9.6, 10.8) ** 2
        x, yaw = 6.0, 90.0
        z = 0.3 + 0.14 * math.sin(t * 1.9) + 0.07 * math.sin(t * 3.3)
        pitch = 4.0 * math.sin(t * 1.6 + 0.5) - 2.0
        roll = 5.0 * math.sin(t * 1.25 + 1.0)
        return x, y, z, yaw, pitch, roll
    if t < 37.2:                                  # beached at the landing
        return 2.0, -50.4, 0.22 + 0.03 * math.sin(t * 1.4), 96.0, -3.0, 2.0
    if t < 39.7:                                  # at the new water line (the island has risen)
        return 1.4, -61.0, 0.3 + 0.08 * math.sin(t * 2.3), 96.0, 1.5 * math.sin(t * 3), 3 * math.sin(t * 2)
    u = seg(t, 39.7, 43.75)                       # speeding away
    x, y = lerp(1.4, 44.0, u ** 1.3), -61.0 - 39.0 * u ** 1.3
    return x, y, 0.32 + 0.12 * math.sin(t * 2.9), 317.5, -4 + 3 * math.sin(t * 3.1), 4 * math.sin(t * 2.2)


def boat_to_world(lx, ly, lz, t):
    """Point in boat space -> world (yaw/pitch/roll applied like Blender XYZ euler: roll X, pitch Y, yaw Z)."""
    x, y, z, yaw, pitch, roll = boat_state(t)
    r, p, w = math.radians(roll), math.radians(pitch), math.radians(yaw)
    y1, z1 = ly * math.cos(r) - lz * math.sin(r), ly * math.sin(r) + lz * math.cos(r)
    x2, z2 = lx * math.cos(p) + z1 * math.sin(p), -lx * math.sin(p) + z1 * math.cos(p)
    x3, y3 = x2 * math.cos(w) - y1 * math.sin(w), x2 * math.sin(w) + y1 * math.cos(w)
    return x + x3, y + y3, z + z2


def head_state(t):
    hx, hy = K.HEAD_C
    if t < T_SURFACE[0]:
        z = -6.5
    elif t < 39.7:
        z = lerp(-6.5, -0.9, ease(seg(t, *T_SURFACE))) + 0.15 * math.sin(t * 1.3)
    else:
        z = -0.9 + 10.0 * ease(seg(t, 39.7, 43.7))
    pitch = 12.0 * ease(seg(t, 39.7, 43.7))
    return (hx, hy, z), pitch


def fog_for(sh):
    return {
        "H1": (950.0, 90.0, 0.85, (0.92, 0.84, 0.74)),
        "B1": (700.0, 60.0, 0.85, (0.92, 0.84, 0.74)), "B2": (700.0, 60.0, 0.85, (0.92, 0.84, 0.74)),
        "B3": (900.0, 60.0, 0.75, (0.92, 0.84, 0.74)),
        "J1": (260.0, 50.0, 0.6, (0.9, 0.84, 0.74)),
        "J2": (45.0, 30.0, 0.65, (0.42, 0.5, 0.38)), "J3": (45.0, 30.0, 0.6, (0.42, 0.5, 0.38)),
        "M1": (70.0, 30.0, 0.55, (0.5, 0.56, 0.46)), "M2": (70.0, 30.0, 0.5, (0.5, 0.56, 0.46)),
        "M3": (60.0, 40.0, 0.6, (0.42, 0.46, 0.42)),
        "T1": (700.0, 90.0, 0.8, (0.32, 0.36, 0.42)), "T2": (160.0, 30.0, 0.7, (0.12, 0.15, 0.2)),
        "T3": (90.0, 40.0, 0.6, (0.2, 0.23, 0.28)), "R1": (120.0, 40.0, 0.6, (0.2, 0.23, 0.28)),
        "R2": (520.0, 70.0, 0.8, (0.2, 0.24, 0.3)),
    }.get(sh, (700.0, 60.0, 0.8, (0.9, 0.84, 0.74)))


def watcher_yaw(i, t):
    wx, wy, yaw0 = K.WATCHERS[i]
    if t < T_TREES:
        return yaw0, (0, 0)
    (jx, jy), _, _, _ = state("jax", min(t, 19.0))
    target = math.degrees(math.atan2(jx - wx, -(jy - wy)))
    d = (target - yaw0 + 540) % 360 - 180
    u = ease(seg(t, T_TREES + 0.25 * i, T_TREES + 2.6 + 0.25 * i))
    yaw = yaw0 + d * u
    lean = 5.0 * u
    return yaw, (lean * math.cos(math.radians(yaw)), lean * math.sin(math.radians(yaw)))


def world_state(t):
    sh = shot_at(t)
    L, Hf, M, C = fog_for(sh)
    glyphs = []
    for i in range(K.N_GLYPH):
        on = seg(t, T_GLYPH_ON[0] + 0.11 * i, T_GLYPH_ON[0] + 0.11 * i + 0.15)
        off = seg(t, T_COUNT[0] + (T_COUNT[1] - T_COUNT[0]) * i / K.N_GLYPH,
                  T_COUNT[0] + (T_COUNT[1] - T_COUNT[0]) * i / K.N_GLYPH + 0.05)
        glyphs.append(4.0 * on * (1 - off) + 1.5 * off * (1 - seg(t, T_COUNT[0], T_RED)) * 0)
    red = seg(t, T_RED - 0.05, T_RED + 0.1)
    ring = (2.2 * seg(t, T_GLYPH_ON[0], T_GLYPH_ON[1]) * (1 - red) + red * (6.0 + 2.0 * math.sin(t * 20))) \
        * (1 - 0.6 * seg(t, 27.0, 28.5))
    ring_col = tuple(lerp(a, b, red) for a, b in zip((0.25, 1.0, 0.85), (1.0, 0.12, 0.05)))
    shake = seg(t, T_RED, T_RED + 0.3) * (1 - seg(t, 28.2, 28.6)) + seg(t, 31.4, 31.8)
    sky_k = ease(seg(t, 28.6, 32.4))
    head, hp = head_state(t)
    eye = 0.0
    if t > T_LID[0]:
        eye = 3.2 * ease(seg(t, T_LID[0], T_DROP)) * (1 + 0.15 * math.sin(t * 7))
    return dict(
        t=t, fog_L=L, fog_H=Hf, fog_M=M, fog_C=C, lift=lift(t),
        watch=[watcher_yaw(i, t) for i in range(len(K.WATCHERS))],
        knot=1.8 * ease(seg(t, T_TREES + 1.4, T_TREES + 3.0)) * (1 + 0.2 * math.sin(t * 6)),
        glyphs=glyphs, ring=ring, ring_col=ring_col,
        tower=16.0 * ease(seg(t, *T_RISE)), shake=shake * 0.06, tower_glow=3.0 * seg(t, 26.6, 27.4),
        rubble=ease(seg(t, T_RISE[0] - 0.15, T_RISE[0] + 0.5)),
        swirl=ease(seg(t, 29.4, 32.0)), churn=seg(t, 31.4, 33.4),
        head_foam=seg(t, 31.9, 32.6) * (1 - 0.4 * seg(t, 35, 37)), head=head, head_pitch=hp,
        eye_glow=eye, lid=78.0 * ease(seg(t, *T_LID)) ** 0.7,
        boat=boat_state(t), wake=1.0 if (sh == "B1" or t > 39.9) else 0.0,
        sky=lerp(0.3, 0.06, sky_k), sun=lerp(3.6, 0.45, sky_k), disc=t < 32.6,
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


# ------------------------------------------------------------------ 2D props
_NOW = [0.0]


def draw_map(c, x, y, s=1.0, rot=0.0):
    """Theo's folded sea chart: three island marks joined by a dotted line, one circled."""
    c.save()
    c.translate(x, y)
    c.rotate(rot)
    c.scale(s, s)
    tb.poly(c, [(-70, -48), (0, -54), (72, -46), (66, 48), (0, 42), (-74, 50)])
    tb.fs(c, rgb("#f1dfb1"), 6)
    c.move_to(0, -54)
    c.line_to(0, 42)
    c.set_source_rgba(0.55, 0.42, 0.25, 0.6)
    c.set_line_width(3)
    c.stroke()
    pts = [(-44, 18), (8, -22), (46, 20)]
    c.set_dash([6, 7])
    c.move_to(*pts[0])
    for p_ in pts[1:]:
        c.line_to(*p_)
    c.set_source_rgb(0.55, 0.32, 0.18)
    c.set_line_width(4)
    c.stroke()
    c.set_dash([])
    for i, (px, py) in enumerate(pts):
        tb.ellipse(c, px, py, 11, 8)
        tb.fs(c, rgb("#6aa84f"), 3)
    c.arc(pts[2][0], pts[2][1], 19, 0, 2 * math.pi)
    c.set_source_rgb(0.85, 0.15, 0.1)
    c.set_line_width(4)
    c.stroke()
    c.restore()


def prop_map(dx=-40, dy=-10):
    def f(c, hx, hy, d):
        draw_map(c, hx + dx, hy + dy, 1.0, 0.1 * math.sin(_NOW[0] * 2.3))
    return f


# ------------------------------------------------------------------ performance
def jungle_pos(y, side):
    return K.path_x(y) + side, y


def state(who, t):
    """-> world pos (x, y), facing (unused: (0,0)), pose dict, extras (z = feet height, ...)"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {}
    sh = shot_at(t)
    pos = AWAY
    lf = lift(t)

    def on_ground(x, y):
        return (x, y), ground(x, y, t)

    # ----------------------------------------------------------- in the boat (crossing)
    if t < 10.8:
        if sh == "H1":
            return AWAY, (0, 0), p, {"z": 0.0}
        lx = {"rex": -1.6, "theo": -0.3, "jax": 1.35}[who]
        x, y, z = boat_to_world(lx, 0.0, -0.33, t)
        roll = boat_state(t)[5]
        p.update(lean=-roll * 0.8)
        if who == "rex":                          # steers, eyes on the horizon
            p.update(expr="smirk", la=55, le=35, ra=12, re=8, look=10, blink=blink(t, 6.1, 9.0))   # hand back on the tiller
            if t > START["jax1"]:
                p.update(expr="grin", look=14, ra=60, re=-10)
        elif who == "theo":                       # studies the chart
            p.update(expr="skeptical", la=40, le=90, ra=40, re=90, hold_r=prop_map(-38, -6), look=-6, looky=8,
                     blink=blink(t, 5.4, 8.2))
            if t > START["jax1"] + 0.2:
                p.update(expr="shock", looky=0, look=14)
        else:                                     # leans over the bow
            p.update(expr="neutral", la=20, le=30, ra=20, re=30, look=-6, blink=blink(t, 6.8))
            if t > 8.6:
                p.update(expr="grin", ra=lerp(20, 95, ease(seg(t, 8.6, 9.3))), re=0, look=14)
            if t > START["jax1"] - 0.1:
                hop = abs(math.sin((t - START["jax1"]) * 9)) * max(0, 1 - (t - START["jax1"]) / 1.2)
                p.update(expr="grin", ra=105, re=-5, la=150, le=10, bob=26 * hop, legs="jump" if hop > 0.3 else "stand")
        return (x, y), (0, 0), p, {"z": z}

    # ----------------------------------------------------------- landing on the beach
    if sh == "J1":
        u = seg(t, 10.8, 13.2)
        if who == "rex":                          # first off the boat, leads up the beach
            if t < 11.2:
                x, y, z = boat_to_world(-0.4, 0.2, -0.33, t)
                p.update(expr="smirk", legs="jump", bob=20, la=150, le=20, ra=40, re=30)
                return (x, y), (0, 0), p, {"z": z + 0.3 * seg(t, 10.8, 11.2)}
            y = lerp(-48.6, -44.4, seg(t, 11.2, 13.2))
            x = 0.9
            p.update(expr="smirk", walk=t * 9, la=20, le=20, ra=20, re=20, look=-6)
        elif who == "theo":
            y = lerp(-49.0, -45.8, seg(t, 11.5, 13.2))
            x = -0.3
            p.update(expr="skeptical", walk=t * 8.6 if t > 11.5 else None, arms="pockets", look=14)
        else:                                     # leaps out, stretches
            if t < 11.8:
                x, y, z = boat_to_world(1.2, 0.0, -0.33, t)
                k = seg(t, 11.3, 11.8)
                p.update(expr="grin", legs="jump" if k > 0 else "stand", bob=60 * math.sin(k * math.pi),
                         la=150, le=10, ra=150, re=10)
                return (x, y), (0, 0), p, {"z": z}
            y = lerp(-48.4, -45.2, seg(t, 11.8, 13.2))
            x = 2.0
            p.update(expr="grin", walk=t * 10, la=150, le=10, ra=150, re=10, look=-10)
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z}

    # ----------------------------------------------------------- jungle
    if sh == "J2":                                # walking away from the flying camera (backs)
        u = t - 13.2
        off = {"rex": (0.0, 0.0), "theo": (-0.9, -1.6), "jax": (0.9, -2.4)}[who]
        y = -33.5 + 1.25 * u + off[1]
        x = K.path_x(y) + off[0]
        p.update(walk=t * 8.5 + {"rex": 0, "theo": 1, "jax": 2}[who], back=True)
        if who == "jax" and t > T_TREES + 0.6:
            p.update(walk=None)                   # stops walking
            y = -33.5 + 1.25 * (T_TREES + 0.6 - 13.2) + off[1]
            x = K.path_x(y) + off[0]
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z}
    if sh == "J3":
        yj = -33.5 + 1.25 * (T_TREES + 0.6 - 13.2) - 2.4
        if who == "jax":                          # frozen, eyes on the tree
            x, y = K.path_x(yj) + 0.9, yj
            look = -16 if t < 17.4 else 16
            p.update(expr="shock", la=20, le=60, ra=20, re=60, look=look, looky=-4, sweat=1,
                     blink=blink(t, 18.9))
            if t > 17.6:
                p.update(expr="panic", ra=100, re=-10, la=20, le=60)          # points at it
        elif who == "rex":                        # ahead; turns back
            y = -33.5 + 1.25 * (16.4 - 13.2) + 1.25 * min(t - 16.4, 0.4)
            x = K.path_x(y)
            p.update(expr="skeptical", arms="cross", look=-14, looky=4)
            if t > 18.4:
                p.update(expr="shock", arms=None, la=30, le=20, ra=30, re=20, look=-16)
        else:
            y = -33.5 + 1.25 * (16.4 - 13.2) - 1.6
            x = K.path_x(y) - 0.9
            p.update(expr="deadpan", arms="pockets", look=14)
            if t > 18.1:
                p.update(expr="shock", arms=None, la=20, le=40, ra=20, re=40, look=-18)
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z}

    # ----------------------------------------------------------- the plaza
    if sh in ("M1", "M2", "M3"):
        pcx, pcy = K.PLAZA_C
        Z = K.PLAZA_Z + 0.05
        run = t > T_RUN_BACK
        ru = t - T_RUN_BACK
        if who == "theo":
            x, y = pcx + 0.4, pcy - 4.6
            if t < 26.0:                          # kneels, brushes the glyphs, studies them
                brush = math.sin(t * 7) * (1 - seg(t, 21.0, 21.3))
                p.update(legs="kneel", y=75, expr="skeptical", la=30, le=60, ra=lerp(40, 70, 0.5 + 0.5 * brush),
                         re=lerp(50, 20, 0.5 + 0.5 * brush), looky=10, look=4, blink=blink(t, 20.2, 23.1))
                if t > T_COUNT[0]:
                    p.update(expr="neutral", looky=10)
                if t > T_RED:
                    p.update(expr="shock", looky=-4, look=0, ra=40, re=30, sweat=1)
            else:                                 # stands up: "We need to leave. Now."
                k = ease(seg(t, 26.0, 26.3))
                p.update(expr="angry", la=lerp(30, 100, k), le=lerp(60, 10, k), ra=20, re=30, look=10, sweat=1)
        elif who == "rex":
            x, y = pcx - 2.2, pcy - 5.3
            p.update(expr="smirk", la=60, le=120, ra=60, re=120, look=10, looky=4, blink=blink(t, 21.5))   # hands on hips
            if t > T_RED:
                p.update(expr="shock", la=30, le=20, ra=30, re=20, look=0, looky=-6)
            if t > 25.4:                          # throws an arm out in front of Jax
                p.update(expr="angry", ra=lerp(30, 88, ease(seg(t, 25.4, 25.6))), re=0, la=30, le=30, look=16)
        else:
            x, y = pcx + (1.45 if sh == "M3" else 1.9), pcy - 6.0   # M3: out from behind the bush
            p.update(expr="grin", arms="pockets", look=-10, looky=6, blink=blink(t, 20.7))
            if t > T_COUNT[0]:
                p.update(expr="neutral", arms=None, la=20, le=30, ra=20, re=30, look=-10)
            if t > T_RED:
                sh_ = math.sin(t * 40)
                p.update(expr="panic", la=150, le=10, ra=150, re=10, tilt=4 * sh_, sweat=2, look=0)
        if run:                                   # everybody runs back toward the path (away from camera)
            d = {"rex": 0.0, "theo": 0.15, "jax": -0.1}[who]
            ru2 = max(0.0, ru - d)
            y = y - 6.0 * ru2
            x = x + 0.4 * ru2 * (1 if who == "jax" else -1 if who == "theo" else 0)
            p = dict(expr="panic", talk=0, walk=t * 14, la=40 + 40 * math.sin(t * 14), le=60,
                     ra=40 - 40 * math.sin(t * 14), re=60, lean=0)
            (x, y), z = on_ground(x, y)
            return (x, y), (0, 0), p, {"z": z}
        jit = world_state(t)["shake"] * 0.6
        return (x + jit * math.sin(t * 70), y), (0, 0), p, {"z": Z + lf}

    if sh == "T1":                                # tiny, running down the path; the camera pulls away
        u = t - 28.6
        y = -16.0 - 6.0 * u
        x = K.path_x(y) + {"rex": 0.0, "theo": -0.8, "jax": 0.8}[who]
        p.update(expr="panic", walk=t * 14)
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z}
    if sh == "T2":
        return AWAY, (0, 0), p, {"z": 0.0}

    if sh == "T3":                                # Jax close-up on the beach; Rex hauls him off
        if who == "jax":
            x, y = 0.4, -47.4
            u = t - 35.3
            sh_ = math.sin(t * 34)
            p.update(expr="panic", la=150 + 10 * sh_, le=10, ra=150 - 10 * sh_, re=10, sweat=2, tilt=3 * sh_,
                     look=-6, blink=blink(t, 35.4))
            if t > 36.75:                         # yanked out of frame by his hood
                k = ease(seg(t, 36.75, 37.2))
                x, y = x - 2.6 * k, y - 0.6 * k
                p.update(lean=-14 * k, legs="jump", bob=30 * math.sin(k * math.pi))
        elif who == "rex":
            k = ease(seg(t, 36.3, 36.75))
            x, y = lerp(-4.0, -0.7, k), -47.0
            p.update(expr="angry", walk=t * 12 if k < 1 else None, ra=95, re=-10, la=40, le=60, look=16)
            if t > 36.75:
                x = x - 2.6 * ease(seg(t, 36.75, 37.2))
        else:
            x, y = 4.5 - 6.0 * seg(t, 35.3, 37.2), -49.0
            p.update(expr="panic", walk=t * 14, la=60, le=60, ra=60, re=60, look=-14, sweat=1)
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z}

    if sh == "R1":                                # sprint down the exposed sea bed toward the camera / boat
        u = t - 37.2
        lead = {"rex": 0.0, "theo": -1.4, "jax": 0.8}[who]
        y = -48.0 - 4.6 * u - lead
        x = {"rex": 0.3, "theo": -1.4, "jax": 1.0}[who] + 0.15 * math.sin(t * 7 + lead)
        sw = math.sin(t * 15 + lead)
        p.update(expr="panic" if who != "rex" else "angry", walk=t * 15 + lead, la=50 + 45 * sw, le=70,
                 ra=50 - 45 * sw, re=70, lean=0, look=0, sweat=1 if who != "rex" else 0)
        if who == "jax":
            p.update(la=150 + 15 * sw, le=10, ra=150 - 15 * sw, re=10)                # arms up, flailing
        (x, y), z = on_ground(x, y)
        return (x, y), (0, 0), p, {"z": z}

    if sh == "R2":                                # in the boat, speeding away
        lx = {"rex": -1.6, "theo": -0.3, "jax": 1.3}[who]
        x, y, z = boat_to_world(lx, 0.0, -0.33, t)
        p.update(expr="panic", la=150, le=10, ra=150, re=10)
        if who == "rex":
            p.update(expr="angry", ra=60, re=30, la=20, le=40)
        return (x, y), (0, 0), p, {"z": z}

    return AWAY, (0, 0), p, {"z": 0.0}


# ------------------------------------------------------------------ drawing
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
