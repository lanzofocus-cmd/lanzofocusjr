"""TaleBros #16 "The Ancient Computer Hidden Underwater" (Antikythera, 1901), long cut: the narrator tells the story word for
word; Rex, Theo and Jax (fictional stand-ins) react in character between the narrator's lines. The timeline is computed from the
recorded durations (vo/durations.json), so lines can be re-recorded freely.
"""
import json, math, os, sys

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
DUR = json.load(open(os.path.join(HERE, "vo", "durations.json")))

SPEAKER = {"j1": "jax", "t1": "theo", "j2": "jax", "r1": "rex", "j3": "jax", "t2": "theo", "r2": "rex", "t3": "theo", "j4": "jax",
           "r3": "rex", "j5": "jax", "t4": "theo", "r4": "rex", "j6": "jax", "t5": "theo"}
ORDER = ["h", "n1", "j1", "t1", "j2", "r1", "n2", "j3", "t2", "r2", "n3", "t3", "j4", "r3", "n4", "j5", "t4", "r4", "n5", "j6", "t5"]
GAP = {"h": 0.15, "n1": 0.35, "j1": 0.45, "t1": 0.22, "j2": 0.2, "r1": 0.2, "n2": 0.55, "j3": 0.3, "t2": 0.2, "r2": 0.2, "n3": 0.6,
       "t3": 0.35, "j4": 0.18, "r3": 0.2, "n4": 0.65, "j5": 1.3, "t4": 0.2, "r4": 0.2, "n5": 0.7, "j6": 0.45, "t5": 0.18}
START = {}
_c = 0.0
for k in ORDER:
    START[k] = _c + GAP[k] if k != "n1" else max(5.3, _c + GAP[k])
    _c = START[k] + DUR[k]
T = START
T_DROP = T["n4"] + DUR["n4_onset"]
T_SILENCE = T_DROP - 0.75
_END_SPEECH = T["t5"] + DUR["t5"]
T_BLACK = _END_SPEECH + 1.9
T_LOGO = T_BLACK + 0.3
END = T_LOGO + 2.4
F_END = int(round(T_BLACK * FPS)) - 1
AWAY = (9000.0, 9000.0)


def E(k):          # end of a line
    return T[k] + DUR[k]


# (start, name, mode)
SHOTS = [
    (0.0, "H1", "lab"), (2.7, "H2", "sea"),
    (T["n1"], "A1", "sea"), (T["n1"] + 3.4, "A2", "sea"),
    (T["j1"] - 0.15, "CU_j1", "sea"), (T["t1"] - 0.12, "CU_t1", "sea"), (T["j2"] - 0.1, "CU_j2", "sea"), (T["r1"] - 0.1, "CU_r1", "sea"),
    (T["n2"] - 0.5, "B1", "sea"), (T["n2"] + 2.3, "B2", "sea"),
    (T["j3"] - 0.12, "CU_j3", "sea"), (T["t2"] - 0.1, "CU_t2", "sea"), (T["r2"] - 0.1, "CU_r2", "sea"),
    (T["n3"] - 0.2, "C0", "lab"), (T["n3"] + 2.6, "C2", "lab"),
    (T["t3"] - 0.12, "CU_t3", "lab"), (T["j4"] - 0.1, "CU_j4", "lab"), (T["r3"] - 0.1, "CU_r3", "lab"),
    (T["n4"] - 0.15, "D1", "coast"), (T_DROP, "D2", "coast"),
    (T["j5"] - 0.15, "CU_j5", "coast"), (T["t4"] - 0.12, "CU_t4", "coast"), (T["r4"] - 0.1, "CU_r4", "coast"),
    (T["n5"] - 0.2, "D3", "coast"), (T["n5"] + 3.6, "E1", "lab"),
    (T["j6"] - 0.15, "CU_j6", "lab"), (T["t5"] - 0.1, "CU_t5", "lab"), (E("t5") + 0.1, "E2", "lab"),
    (T_BLACK, "BLACK", "lab"),
]
MODE = {n: m for _, n, m in SHOTS}
CU_VAR = {"t1": "two", "r1": "low", "t2": "two", "r4": "low"}
PARTNER = {"t1": "jax", "t2": "rex"}


def shot_at(t):
    n = SHOTS[0][1]
    for t0, name, _ in SHOTS:
        if t >= t0:
            n = name
    return n


def shot_span(name):
    names = [n for _, n, _ in SHOTS]
    i = names.index(name)
    return SHOTS[i][0], (SHOTS[i + 1][0] if i + 1 < len(SHOTS) else SHOTS[i][0] + 6.0)


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


def lerp(a, b, u):
    return a + (b - a) * u


def eclipse(t):
    return ease(seg(t, T["n4"] - 0.15, T_DROP + 0.6)) * (1.0 - 0.8 * ease(seg(t, T["n5"] - 0.2, T["n5"] + 3.4)))


def world_state(t):
    sh = shot_at(t)
    mode = MODE[sh]
    ec = eclipse(t) if mode == "coast" else 0.0
    st = {"t": t, "shake": 0.0, "mode": mode, "eclipse": ec, "cam": (0, 0, 0)}
    st["fog"] = {"sea": 0.04, "lab": 0.004, "coast": 0.0014}[mode]
    st["fog_strength"] = 0.9 * (1.0 - 0.8 * ec) if mode == "coast" else (1.0 if mode == "sea" else 0.5)
    st["sky_k"] = (1.0 - 0.7 * ec) if mode == "coast" else 1.0
    st["bg_strength"] = 1.0
    st["sun_light"] = 4.5 * (1.0 - 0.85 * ec)
    st["sun_col"] = (1.0, 0.78 + 0.1 * ec, 0.55 + 0.35 * ec)
    st["lab_k"] = 1.0 + 0.05 * math.sin(t * 9.0)
    st["table_glow"] = 90.0 * ec * ec
    st["gear_a"] = 0.9 * t + (5.0 * ec if mode == "coast" else 0.0) + (2.5 * seg(t, T["n3"], T["n3"] + 6) if mode == "lab" else 0.0)
    st["lump"] = ease(seg(t, T["n2"] + 1.9, T["n2"] + 3.9)) if mode == "sea" else 0.0
    st["flash"] = math.exp(-(t - T_DROP) * 2.5) if t >= T_DROP and mode == "coast" else 0.0
    return st


# ------------------------------------------------------------------ 2D performances
def walk_pose(t, rate=10.0, ph=0.0, swing=38):
    sw = math.sin(t * rate + ph)
    return dict(walk=t * rate + ph, la=14 + swing * sw, le=22, ra=14 - swing * sw, re=22, bob=5 * abs(sw))


def floor_z(mode, x, y):
    return W.hsea(x, y) if mode == "sea" else (W.hcoast(x, y) if mode == "coast" else 0.0)


A2P = {"theo": (-1.4, -4.6), "rex": (0.4, -4.2), "jax": (1.8, -4.8)}
LUMPP = {"theo": (2.0, 0.1), "rex": (3.9, -0.9), "jax": (5.0, -0.2)}
LABP = {"theo": (499.95, 1.45), "rex": (500.85, 1.5), "jax": (499.1, 1.6)}
COASTP = {"theo": (-1004.2, -1.6), "rex": (-1004.4, 0.2), "jax": (-1004.0, 1.9)}


def active_line(t):
    for k in SPEAKER:
        if T[k] - 0.05 <= t < E(k) + 0.15:
            return k
    return None


# per line: pose for the speaker and the listeners' reaction (expr, extra pose)
ACT = {
    "j1": ({"expr": "panic", "la": 70, "ra": 70, "le": 40, "re": 40, "look": 6}, {"expr": "skeptical"}),
    "t1": ({"expr": "deadpan", "la": 50, "le": 90, "look": -6}, {"expr": "grin"}),
    "j2": ({"expr": "grin", "ra": 110, "re": 20, "look": 4}, {"expr": "deadpan"}),
    "r1": ({"expr": "smirk", "ra": 120, "re": 10, "look": -8}, {"expr": "neutral"}),
    "j3": ({"expr": "shock", "ra": 130, "re": 10, "look": -8}, {"expr": "shock"}),
    "t2": ({"expr": "skeptical", "la": 60, "le": 100, "look": 8}, {"expr": "shock"}),
    "r2": ({"expr": "smirk", "ra": 60, "re": 50, "look": 0}, {"expr": "grin"}),
    "t3": ({"expr": "shock", "la": 60, "le": 100, "look": -4}, {"expr": "neutral"}),
    "j4": ({"expr": "shock", "ra": 40, "re": 40, "look": 4}, {"expr": "skeptical"}),
    "r3": ({"expr": "grin", "ra": 30, "re": 50, "look": -4}, {"expr": "happy"}),
    "j5": ({"expr": "shock", "la": 120, "ra": 120, "le": 10, "re": 10}, {"expr": "shock"}),
    "t4": ({"expr": "happy", "la": 40, "le": 80}, {"expr": "happy"}),
    "r4": ({"expr": "smirk", "ra": 50, "re": 60}, {"expr": "grin"}),
    "j6": ({"expr": "grin", "ra": 80, "re": 30, "look": 4}, {"expr": "deadpan"}),
    "t5": ({"expr": "deadpan", "la": 20, "le": 30}, {"expr": "grin"}),
}


def positions(sh, t):
    """-> {who: (x, y)} for the shot."""
    mode = MODE[sh]
    if sh in ("H1", "H2"):
        return None
    if mode == "sea":
        if sh == "A1":
            u = seg(t, T["n1"], T["n1"] + 3.4)
            return {w: (lerp(-5.5, -1.8, u) + ({"theo": 0, "rex": 1, "jax": 2}[w] - 1) * 1.15, -5.2 - 0.25 * ({"theo": 0, "rex": 1, "jax": 2}[w] % 2)) for w in WHO}
        if sh == "A2" or (sh.startswith("CU_") and t < T["n2"] - 0.4):
            u = ease(seg(t, T["n1"] + 3.4, T["n1"] + 4.3))
            return {w: (lerp(lerp(-5.5, -1.8, 1.0) + ({"theo": 0, "rex": 1, "jax": 2}[w] - 1) * 1.15, A2P[w][0], u),
                        lerp(-5.2 - 0.25 * ({"theo": 0, "rex": 1, "jax": 2}[w] % 2), A2P[w][1], u)) for w in WHO}
        if sh in ("B1", "B2") or sh.startswith("CU_"):
            k = ease(seg(t, T["n2"] - 0.4, T["n2"] + 0.9))
            return {w: (lerp(A2P[w][0], LUMPP[w][0], k), lerp(A2P[w][1], LUMPP[w][1], k ** 2.5)) for w in WHO}
    if mode == "lab":
        return LABP
    if mode == "coast":
        return COASTP
    return None


def state(who, t):
    """-> (x, y), facing (unused), pose dict, extras {z: feet height}"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6)
    sh = shot_at(t)
    mode = MODE[sh]
    idx = {"theo": 0, "rex": 1, "jax": 2}[who]
    pos = positions(sh, t)
    away = (AWAY, (0, 0), p, {"z": 0.0})
    if pos is None or sh == "BLACK":
        return away
    x, y = pos[who]

    def ret():
        return (x, y), (0, 0), p, {"z": floor_z(mode, x, y)}

    # walking in A1, the short walk into the lump area
    if sh == "A1":
        p.update(walk_pose(t, 6.5, idx * 1.1, 22))
        p.update(bob=2.0 * abs(math.sin(t * 6.5 + idx)), expr="grin" if who == "jax" else tb.LOOKS[who]["expr"], look=-8)
        return ret()
    moving = (sh == "A2" and t < T["n1"] + 4.3) or (sh in ("B1", "B2", "CU_j3") and t < T["n2"] + 0.9)
    if moving:
        p.update(walk_pose(t, 6.5, idx * 1.1, 22))
        return ret()
    if who == "rex" and mode == "sea" and t > T["n2"] + 2.5 and sh != "E1":
        p.update(la=62, ra=62, le=75, re=75)
    k = active_line(t)
    # listeners react, the speaker performs; before/after the lines idle looks
    if k is not None and (k in ACT) and MODE.get(sh) == mode:
        spk, lis = ACT[k]
        p.update(spk if SPEAKER[k] == who else lis)
        if SPEAKER[k] == who:
            p["bob"] = 3.0 * abs(math.sin(t * 7.0))
        else:
            p["look"] = 8 * (1 if (idx % 2) else -1)
        if sh in ("CU_j5", "CU_t4", "CU_r4", "D2") or mode == "lab" and sh.startswith("CU_"):
            pass
    else:
        if sh == "A2":
            look = 12 * math.sin(t * 0.9 + idx)
            if who == "rex":
                p.update(expr="smirk", look=look, la=30, le=40)
            elif who == "theo":
                p.update(expr="skeptical", look=look, hold_l="book", la=70, le=100)
            else:
                p.update(expr="grin", look=look + 8, ra=60 + 20 * math.sin(t * 2.4), re=20)
        elif sh in ("B1", "B2"):
            u = seg(t, T["n2"] + 1.0, T["n2"] + 1.8)
            if who == "rex":
                p.update(expr="shock", look=-10, looky=2, la=lerp(10, 95, u), le=10)
            elif who == "theo":
                p.update(expr="skeptical" if sh == "B1" else "shock", look=10, hold_l="book", la=70, le=100)
            else:
                p.update(expr="shock", look=0, ra=lerp(10, 120, seg(t, T["n2"] + 2.4, T["n2"] + 3.0)), re=15)
        elif sh in ("C0", "C2"):
            if who == "theo":
                p.update(expr="deadpan" if sh == "C0" else "shock", look=-6 if sh == "C0" else 0, looky=10, hold_l="book", la=70, le=100)
            elif who == "rex":
                p.update(expr="smirk" if sh == "C0" else "shock", look=-8, looky=8, la=40, le=60, ra=30, re=50)
            else:
                p.update(expr="grin" if sh == "C0" else "shock", look=6, looky=8, ra=40 + 15 * math.sin(t * 3.0), re=20)
        elif sh in ("D1", "D2", "D3"):
            p.update(back=True, la=12, ra=12, bob=0.0, looky=-16)
            if sh == "D2" and who == "rex":
                p.update(ra=lerp(12, 80, seg(t, T_DROP, T_DROP + 0.6)))
        elif sh == "E2":
            u = seg(t, E("t5") + 0.1, E("t5") + 0.5)
            if who == "theo":
                p.update(expr="deadpan", la=lerp(10, 150, u), le=lerp(6, 120, u), look=0, looky=6)
            elif who == "rex":
                p.update(expr="smirk" if u < 0.5 else "grin", ra=lerp(10, 60, u), re=70, la=lerp(10, 60, u), le=70, look=-6)
            else:
                p.update(expr="happy", ra=100 + 25 * math.sin(t * 9), re=20, la=100 - 25 * math.sin(t * 9), le=20, bob=6 * abs(math.sin(t * 7)))
        elif sh == "E1":
            p.update(expr={"theo": "deadpan", "rex": "smirk", "jax": "happy"}[who], look=-4, looky=4)
        elif sh.startswith("CU_"):
            p.update(expr={"theo": "deadpan", "rex": "smirk", "jax": "grin"}[who])
    if mode == "coast" and (sh.startswith("CU_") or sh == "D3" and False):
        p["back"] = False
        p["looky"] = -10
    return ret()


# ------------------------------------------------------------------ drawing
def draw(c, who, t, back=False, talk=0.0):
    _, _, p, ex = state(who, t)
    p = dict(p)
    ph = {"theo": 0.0, "rex": 1.7, "jax": 3.1}[who]
    if "walk" not in p and not (back or p.get("back")):
        k_ = active_line(t)
        if k_ is not None and SPEAKER[k_] == who:         # arm beats and head tilt while speaking (time-based, so the
            p["ra"] = p.get("ra", 10) + 20 * math.sin(t * 8 + ph)      # 3D card sprite and the film sprite match exactly)
            p["la"] = p.get("la", 10) + 12 * math.sin(t * 6.5 + ph + 1)
            p["tilt"] = 5 * math.sin(t * 3.1 + ph)
            p["lean"] = 2.5 * math.sin(t * 2.3 + ph)
        else:                                             # idle sway for the listeners
            p["lean"] = 1.2 * math.sin(t * 1.7 + ph)
            p["tilt"] = 2.0 * math.sin(t * 1.1 + ph)
    if back or p.get("back"):
        p["back"] = True
        p["talk"] = 0
    else:
        p["talk"] = talk
    tb.draw_bro(c, who, p)


def sprite(who, t, scale=1.0, back=False, talk=0.0):
    from PIL import Image
    w, h = int((CARD_R - CARD_L) * scale), int((CARD_B - CARD_T) * scale)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surf)
    c.scale(scale, scale)
    c.translate(-CARD_L, -CARD_T)
    draw(c, who, t, back, talk)
    surf.flush()
    return Image.frombuffer("RGBA", (w, h), bytes(surf.get_data()), "raw", "BGRA", 0, 1)
