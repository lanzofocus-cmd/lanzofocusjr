"""THE STORY SAYS YOU QUIT - the captions are the villain.

One continuous world. A black void with a single glowing line: the page line, a ruler of days. From far above hangs a
long strip of typewriter paper, and an unseen narrator types your life story onto it, letter by clacking letter: the
captions ARE the narrator. The words it uses against you tear out of the paper and fall as stone slabs: TIRED lands on
your back, STOP slams down as a wall. You shrug one off, push the other over and answer in gold handwriting: WATCH ME.
The narrator panics and hurls NOT GOOD ENOUGH, AHEAD OF YOU and TOO LATE - which land as a staircase. You climb it,
grab the paper and climb up through your own story into the dark, to a floating desk where a giant hooded figure types.
The hood falls: it is you, older, faded and tired. It lifts you to the page; you peel off QUIT and write KEEP GOING.
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont, ImageOps

from render import W, H, WHITE, font, clamp, ramp, lerp, col, CAMERA_PUSH
from story import Cam, sstep, pulse, mix, glow, tpoly, overlay, figure, final_card, paste, windows, limb, particles, _on_layer
from kit import s_follow

TITLE = ("THE STORY SAYS", "YOU QUIT")
OUTPUT = "152_The_Story_Says_You_Quit_16x9.mp4"
INTRO = 0.0    # no title card: the film opens cold on day 47, then rewinds to the empty page
LINES = [
    "You stop.",
    "This is the story of you.",
    "And in this story…",
    "you quit.",
    "You start strong.",
    "You get tired.",
    "And on day forty-seven…",
    "you stop.",
    "",
    "Wait.",
    "That's not how this story goes.",
    "You're not good enough.",
    "Everyone's ahead of you.",
    "It's too late.",
    "",
    "The voice that said you'd quit…",
    "was always yours.",
    "Which means you can change what it says.",
    "",
    "",
    "",
]
SILENT = {8: 5.0, 14: 6.0, 18: 4.6, 19: 4.2, 20: 1.6}
GAPS = {0: 2.35, 1: 0.35, 2: 0.6, 3: 0.9, 4: 0.3, 5: 0.8, 6: 0.6, 7: 0.9, 9: 0.35, 10: 0.5, 11: 0.75, 12: 0.75, 13: 0.8,
        15: 0.6, 16: 0.8, 17: 0.5}

HERE = os.path.dirname(os.path.abspath(__file__))


def _timings():
    try:
        with open(os.path.join(HERE, "timings.json")) as f:
            tim = json.load(f)
        if len(tim["segments"]) == len(LINES):
            return tim
    except (OSError, ValueError, KeyError):
        pass
    t, segs = 3.0, []  # stand-in before the voiceover exists
    for i, line in enumerate(LINES):
        dur = SILENT.get(i, 3.2) if not line else 0.4 + 0.06 * len(line)
        segs.append([t, t + dur])
        t += dur + (GAPS.get(i, 0.5) if line else 0.0)
    return {"intro": 3.0, "segments": segs, "end": t + 2.8}


TIM = _timings()
SG = TIM["segments"]
WIN = windows(TIM, len(SG))


def S(i):
    return SG[i][0]


def E(i):
    return SG[i][1]


# ---------------------------------------------------------------- palette and fonts
GOLD = (255, 200, 80, 255)
OLDC = (150, 133, 106)          # you, older: faded gold
PAPER = (238, 230, 211)
PAPER_G = (255, 228, 160)
INK = (36, 33, 40)
RED = (204, 36, 44)
GINK = (206, 128, 8)            # gold ink, dark enough to read on cream
LINE = (232, 236, 255)
STONE = (84, 84, 98)
MONO = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"
HAND = "/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf"
_fc, _cache = {}, {}


def ff(path, size):
    size = max(5, int(round(size)))
    key = (path, size)
    if key not in _fc:
        _fc[key] = ImageFont.truetype(path, size)
    return _fc[key]


# ---------------------------------------------------------------- world geometry
CH = 230                      # your height
X_YOU = -650                  # where you stand (the ground scrolls under you while you run)
FS, ROW = 54, 68              # typed text size and line height (world px)
ADV = ff(MONO, 200).getlength("M") / 200 * FS
X0 = -405                     # left margin of the typed rows
SL, SR = -450, 450            # paper strip edges
Y_EDGE = -700                 # bottom edge of the strip
Y_NEW = Y_EDGE - 84           # the line being typed

# ---------------------------------------------------------------- time line
R0 = S(8)                     # the refusal
C0 = S(14)                    # the climb
T_RUN0 = S(4) - 0.06
T_DAY47 = E(6) + 0.25
T_LOOK = R0 + 0.55
T_SHRUG = R0 + 1.15
T_TIRED_OFF = T_SHRUG + 0.7
T_HANDS = R0 + 1.85
T_TILT = R0 + 2.2
T_TOPPLE = R0 + 2.65
T_CRASH = R0 + 3.05
T_WATCH = R0 + 3.45
T_SHUDDER = R0 + 4.4
T_GRAB = C0 + 2.75
T_HANG = C0 + 5.45
T_DESK = C0 + 5.95
T_HOOD = S(15) + 0.25
T_TOUCH = S(16) + 0.55
T_PALM = S(17)
T_PEEL = S(18) + 0.45
T_TOSS = S(18) + 0.85
T_WRITE = S(18) + 1.45
T_LEVER = S(18) + 2.7
T_DING = S(18) + 3.0

TEAR_T = {"TIRED": E(5) + 0.1, "STOP": E(7) + 0.06, "NOT GOOD ENOUGH": E(11) + 0.02,
          "AHEAD OF YOU": E(12) + 0.02, "TOO LATE": E(13) + 0.02}
FALL_DUR = {"TIRED": 0.55, "STOP": 0.48, "NOT GOOD ENOUGH": 0.5, "AHEAD OF YOU": 0.5, "TOO LATE": 0.5}
LAND_T = {k: TEAR_T[k] + FALL_DUR[k] for k in TEAR_T}

# ---------------------------------------------------------------- the typed story
ROWS = []


def _row(txt, t0, t1, red=None, tear=None, hand=False, jit=1.0, ts=None):
    ROWS.append(dict(txt=txt, t0=t0, t1=t1, red=red, tear=tear, hand=hand, jit=jit, ts=t0 - 0.2 if ts is None else ts))


def _fast(i, k=0.82):
    return S(i) + (E(i) - S(i)) * k


_row("THIS IS THE STORY OF YOU.", S(1) + 0.02, E(1) - 0.04)
_row("AND IN THIS STORY...", S(2) + 0.02, E(2))
_row("YOU QUIT.", S(3) + 0.03, E(3) - 0.12, red=(4, 8))
_row("YOU START STRONG.", S(4), E(4) - 0.05)
_row("YOU GET TIRED.", S(5), E(5) - 0.08, tear=(8, 13, "TIRED"))
_row("AND ON DAY 47...", S(6) + 0.02, E(6))
_row("YOU STOP.", S(7) + 0.02, E(7) - 0.12, red=(4, 8), tear=(4, 8, "STOP"))
_row("WATCH ME.", T_WATCH, T_WATCH + 0.85, hand=True)
_row("WAIT.", S(9) + 0.02, E(9) - 0.18, jit=2.2)
_split = S(10) + (E(10) - S(10)) * 15 / 31
_row("THAT'S NOT HOW", S(10) + 0.02, _split - 0.06, jit=2.0)
_row("THIS STORY GOES.", _split + 0.1, E(10) - 0.06, jit=2.0, ts=_split - 0.04)
_row("YOU'RE NOT GOOD ENOUGH.", S(11), _fast(11), tear=(7, 22, "NOT GOOD ENOUGH"), jit=3.0)
_row("EVERYONE'S AHEAD OF YOU.", S(12), _fast(12), tear=(11, 23, "AHEAD OF YOU"), jit=3.2)
_row("IT'S TOO LATE.", S(13), _fast(13), tear=(5, 13, "TOO LATE"), jit=3.4)
N_ROWS = len(ROWS)
TEAR_ROW = {r["tear"][2]: (k, r["tear"][0], r["tear"][1]) for k, r in enumerate(ROWS) if r["tear"]}
Y_DESK = Y_NEW - N_ROWS * ROW - 30          # the floating desk the paper hangs from

# the page in the typewriter: the narrator types the ending while you climb
PX0 = -390
P_ROWS = [dict(txt="...AND IN THIS STORY,", t0=C0 + 3.15, t1=C0 + 4.45, red=None),
          dict(txt="YOU QUIT.", t0=C0 + 4.8, t1=C0 + 5.55, red=(4, 8))]
P_Y = [Y_DESK - 523, Y_DESK - 455]
T_TYPE_STOP = C0 + 5.7


def char_time(r, j):
    n = len(r["txt"])
    return r["t0"] + (r["t1"] - r["t0"]) * (j / max(1, n - 1))


def typed(r, G):
    if G < r["t0"]:
        return 0
    n = len(r["txt"])
    if G >= r["t1"]:
        return n
    return min(n, int((G - r["t0"]) / max(0.05, r["t1"] - r["t0"]) * (n - 1)) + 1)


def key_events():
    """(time, kind) of every keystroke and line feed, for the sound design."""
    ev = []
    for r in ROWS:
        ev.append((r["ts"], "feed"))
        if r["hand"]:
            continue
        for j, ch in enumerate(r["txt"]):
            if ch != " ":
                ev.append((char_time(r, j), "key" if r["jit"] < 1.5 else "hard"))
    for r in P_ROWS:
        ev.append((r["t0"] - 0.2, "feed"))
        for j, ch in enumerate(r["txt"]):
            if ch != " ":
                ev.append((char_time(r, j), "attic"))
    return sorted(ev)


# ---------------------------------------------------------------- the stone words
BLOCKS = {
    "TIRED": dict(lines=["TIRED"], fs=60, stone=(70, 84, 120), ink=(222, 230, 250)),
    "STOP": dict(lines=["STOP"], fs=108, stone=(156, 30, 38), ink=(255, 226, 226)),
    "NOT GOOD ENOUGH": dict(lines=["NOT GOOD", "ENOUGH"], fs=72, stone=STONE, ink=(236, 236, 244)),
    "AHEAD OF YOU": dict(lines=["AHEAD OF YOU"], fs=66, stone=STONE, ink=(236, 236, 244)),
    "TOO LATE": dict(lines=["TOO LATE"], fs=78, stone=STONE, ink=(236, 236, 244)),
}
for _b in BLOCKS.values():
    _f = font(_b["fs"])
    _b["w"] = int(max(_f.getlength(s) for s in _b["lines"]) + _b["fs"] * 0.8)
    _b["h"] = int(len(_b["lines"]) * _b["fs"] * 1.02 + _b["fs"] * 0.62)

L_S, T_S = BLOCKS["STOP"]["w"], BLOCKS["STOP"]["h"]
PIV_X = X_YOU + 95 + T_S                    # bottom-right corner of the standing STOP wall
_nge, _ahd, _tl = BLOCKS["NOT GOOD ENOUGH"], BLOCKS["AHEAD OF YOU"], BLOCKS["TOO LATE"]
NGE_L = PIV_X + 130
NGE_TOP = -T_S - _nge["h"]
AHD_L = NGE_L + 130
AHD_TOP = NGE_TOP - _ahd["h"]
TL_L = AHD_L + 130
TL_TOP = AHD_TOP - _tl["h"]
REST = {"NOT GOOD ENOUGH": (NGE_L + _nge["w"] / 2, -T_S - _nge["h"] / 2, 0.0),
        "AHEAD OF YOU": (AHD_L + _ahd["w"] / 2, NGE_TOP - _ahd["h"] / 2, 0.0),
        "TOO LATE": (TL_L + _tl["w"] / 2, AHD_TOP - _tl["h"] / 2, 0.0)}
TIRED_REST = (X_YOU - 340, -BLOCKS["TIRED"]["h"] / 2, -3.0)
X_TOP = TL_L + 200                          # where you stand on top of the stairs
STEPS = [((PIV_X + NGE_L) / 2, -T_S), ((NGE_L + AHD_L) / 2, NGE_TOP), ((AHD_L + TL_L) / 2, AHD_TOP),
         (TL_L + 110, TL_TOP)]
X_DESK = X_TOP + 40                         # where you land on the desk


# ---------------------------------------------------------------- small helpers
def pchip(xs, ys, x):
    n = len(xs)
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    hs = [xs[i + 1] - xs[i] for i in range(n - 1)]
    dl = [(ys[i + 1] - ys[i]) / hs[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * hs[i] + hs[i - 1], hs[i] + 2 * hs[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    i = max(j for j in range(n - 1) if xs[j] <= x)
    t = (x - xs[i]) / hs[i]
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * hs[i] * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * hs[i] * m[i + 1])


def ease_back(u, c=1.3):
    u = clamp(u)
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def ik(a, b, l1, l2, bend):
    dx, dy = b[0] - a[0], b[1] - a[1]
    dist = max(1e-3, min(l1 + l2 - 1e-3, math.hypot(dx, dy)))
    ang = math.atan2(dy, dx)
    k = clamp((l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist), -1, 1)
    A = math.acos(k)
    return a[0] + l1 * math.cos(ang + bend * A), a[1] + l1 * math.sin(ang + bend * A)


def alpha_img(im, a):
    if a >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    return im


def blit(d, cam, im, x, y, w, h, ang=0.0, a=1.0):
    """Draw image `im` stretched to w x h world px, centred on world (x, y), rotated ang degrees (counter-clockwise)."""
    if a <= 0.01:
        return
    tw, th = int(w * cam.z), int(h * cam.z)
    if tw < 2 or th < 2 or tw > 5000 or th > 5000:
        return
    sx, sy = cam.p(x, y)
    rad = 0.5 * math.hypot(tw, th)
    if sx + rad < 0 or sx - rad > W or sy + rad < 0 or sy - rad > H:
        return
    im = im.resize((tw, th), Image.BILINEAR)
    if abs(ang) > 0.05:
        im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
    paste(d, alpha_img(im, a), sx, sy)


# ---------------------------------------------------------------- the run
RUN_D = 46 * 150


def scroll(G):
    if G <= T_RUN0:
        return 0.0
    if G >= T_DAY47:
        return float(RUN_D)
    u = (G - T_RUN0) / (T_DAY47 - T_RUN0)
    return RUN_D * (1 - (1 - u) ** 2.6)


def speed(G):
    if G <= T_RUN0 or G >= T_DAY47:
        return 0.0
    u = (G - T_RUN0) / (T_DAY47 - T_RUN0)
    return RUN_D * 2.6 * (1 - u) ** 1.6 / (T_DAY47 - T_RUN0)


_PH, _DT = [0.0], 1 / 120
_g = T_RUN0
while _g < T_DAY47 + 0.3:
    _PH.append(_PH[-1] + min(19.0, speed(_g) / 48.0) * _DT)
    _g += _DT


def run_phase(G):
    return _PH[max(0, min(len(_PH) - 1, int((G - T_RUN0) / _DT)))]


# ---------------------------------------------------------------- you
def back_anchor(p):
    """World centre and angle of a load carried across your shoulders."""
    face, lean = p["face"], p["lean"]
    hy = p["y"] - 0.47 * CH
    nx = p["x"] + math.sin(lean) * 0.32 * CH * face
    ny = hy - math.cos(lean) * 0.32 * CH
    return nx - face * 0.5 * CH, ny - 0.17 * CH, -face * (8 + lean * 25)


def stop_theta(G):
    if G < T_TILT:
        return 90.0
    if G < T_TOPPLE:
        return 90 - 8 * sstep((G - T_TILT) / (T_TOPPLE - T_TILT))
    if G < T_CRASH:
        return 82 * (1 - ((G - T_TOPPLE) / (T_CRASH - T_TOPPLE)) ** 2.2)
    dt = G - T_CRASH
    return 3.0 * math.exp(-dt * 7) * abs(math.sin(dt * 22))


def stop_center(theta):
    th = math.radians(theta)
    vx, vy = L_S / 2, -T_S / 2
    return PIV_X + vx * math.cos(th) + vy * math.sin(th), -vx * math.sin(th) + vy * math.cos(th)


def wall_face(theta, frac):
    """World point on the left face of the STOP slab (the face you push), frac 0 = ground .. 1 = top."""
    th = math.radians(theta)
    # the left face runs from the bottom-left corner (lying: top-left of slab) - work in slab coordinates:
    # lying flat, the face you pushed is the slab's top side seen from the pivot: local (s, -T) for s in 0..L
    lx, ly = frac * L_S, -T_S
    return PIV_X + lx * math.cos(th) + ly * math.sin(th), -lx * math.sin(th) + ly * math.cos(th)


def hand_pos(side, G):
    """The giant's hands (side -1 = screen left, +1 = right): world (x, y, open 0..1)."""
    x, y = side * 430.0, Y_DESK - 170.0
    if P_ROWS[0]["t0"] - 0.1 < G < T_TYPE_STOP:
        y += 12 * max(0.0, math.sin(G * 23 + (1.7 if side > 0 else 0.0)))
    k = ramp(G, T_PALM + 0.1, 0.8)          # lifts off the keys and rests on the desk: go ahead, it's yours
    opn = 0.0
    if k > 0:
        x, y = lerp(x, side * 790.0, k), lerp(y, Y_DESK - 48.0, k) - 70 * math.sin(math.pi * k)
        opn = 0.6 * k
    if side < 0:                             # ...and later rings the return lever
        k2 = ramp(G, T_LEVER - 0.35, 0.4) * (1 - ramp(G, T_DING + 0.6, 0.6))
        if k2 > 0:
            x, y = lerp(x, -790.0, k2), lerp(y, Y_DESK - 470.0, k2) + 10 * pulse(G, T_DING - 0.03, 0.15)
            opn *= 1 - k2
    return x, y, opn


def _hop(G, t0, t1, a, b, arc=80):
    u = clamp((G - t0) / (t1 - t0))
    x = lerp(a[0], b[0], u ** 1.4)
    y = lerp(a[1], b[1], sstep(u)) - arc * math.sin(math.pi * u)
    return x, y, u


def you_pose(G):
    p = dict(x=float(X_YOU), y=0.0, mode="stand", phase=0.0, face=1, lean=0.0, look=0.0, tired=0.0,
             head_down=0.0, mouth=None, hands=None, streak=0.0, stride=1.0, carry=False)
    if G < T_RUN0:
        p["look"] = ramp(G, S(3) - 0.35, 0.45) * (1 - ramp(G, T_RUN0 - 0.3, 0.25))
        p["lean"] = 0.18 * ramp(G, T_RUN0 - 0.3, 0.3)        # crouch to launch
        return p
    if G < T_DAY47:
        v = speed(G)
        load = ramp(G, LAND_T["TIRED"], 0.25)
        p["phase"] = run_phase(G)
        p["mode"] = "run" if v > 900 else "walk"
        p["lean"] = (0.24 if v > 900 else 0.1) * (1 - load) + 0.42 * load + 0.25 * pulse(G, LAND_T["TIRED"] + 0.06, 0.2)
        p["streak"] = clamp((v - 1500) / 2200)
        p["tired"] = load
        p["head_down"] = 0.35 * load
        p["stride"] = 1.0 - 0.35 * load
        p["carry"] = G >= LAND_T["TIRED"]
        p["phase"] += 0  # phase drives the legs
        return p
    if G < R0:
        p.update(lean=0.42 - 0.35 * pulse(G, LAND_T["STOP"] + 0.1, 0.3), tired=1.0, head_down=0.35, carry=True,
                 phase=run_phase(G))
        return p
    if G < S(9) - 0.15:
        lk = ramp(G, T_LOOK, 0.5)
        straight = ramp(G, T_SHRUG, 0.35)
        p["carry"] = G < T_SHRUG + 0.1
        p["head_down"] = 0.35 * (1 - lk)
        p["look"] = 1.2 * lk
        p["tired"] = 1 - straight
        p["lean"] = 0.42 - 0.34 * straight + 0.12 * pulse(G, T_SHRUG + 0.12, 0.15)
        if G >= T_HANDS:
            step = ramp(G, T_HANDS, 0.3)
            p["x"] = X_YOU + 45 * step + 40 * ramp(G, T_TOPPLE + 0.05, 0.4)
            if G < T_TOPPLE + 0.12:
                th = stop_theta(G)
                p["hands"] = (wall_face(th, 0.33), wall_face(th, 0.42))
                p["lean"] = 0.08 + 0.3 * step + 0.12 * ramp(G, T_TILT, 0.4)
                p["mode"] = "walk"
                p["phase"] = 4.5 * max(0.0, G - T_TILT)
                p["stride"] = 0.5
            else:
                p["lean"] = 0.38 * (1 - ramp(G, T_TOPPLE + 0.12, 0.35))
        if G >= T_WATCH - 0.3:
            k = ramp(G, T_WATCH - 0.3, 0.3) * (1 - ramp(G, T_SHUDDER + 0.3, 0.3))
            if k > 0.02:
                sx, sy = p["x"] + 0.06 * CH, p["y"] - 0.75 * CH
                p["hands"] = ((p["x"] - 0.02 * CH, p["y"] - 0.42 * CH),
                              (sx + 0.32 * CH * k, sy - 0.25 * CH * k + 0.3 * CH * (1 - k)))
            p["look"] = 1.3
            p["mouth"] = 0.15
        return p
    x_after = X_YOU + 85
    p["x"] = x_after
    if G < S(11) - 0.2:
        p.update(look=1.2, mouth=0.1)
        return p
    if G < C0:
        fl = 0.0
        for k in ("NOT GOOD ENOUGH", "AHEAD OF YOU", "TOO LATE"):
            dt = G - LAND_T[k] + 0.12
            if 0 <= dt < 0.7:
                fl = max(fl, math.sin(math.pi * min(1.0, dt / 0.7)))
        p["lean"] = -0.22 * fl
        p["head_down"] = 0.25 * fl
        p["look"] = 1.0 * (1 - fl) + 0.4 * ramp(G, LAND_T["TOO LATE"] + 0.4, 0.4)
        if fl > 0.05:
            hx, hy = p["x"] + 0.12 * CH, p["y"] - 0.95 * CH
            p["hands"] = ((hx - 0.02 * CH, hy + 0.05 * CH), (hx + 0.1 * CH * fl, hy - 0.02 * CH))
        p["mouth"] = -0.1 * fl
        return p
    # ---- the climb
    t = G - C0
    p["look"] = 1.0
    a = (x_after, 0.0)
    w0 = (PIV_X - 60, 0.0)
    if t < 0.2:
        return p
    if t < 0.55:
        u = (t - 0.2) / 0.35
        p.update(x=lerp(a[0], w0[0], sstep(u)), mode="walk", phase=t * 11, lean=0.1)
        return p
    hops = [(0.55, 0.95, w0, STEPS[0]), (1.0, 1.4, STEPS[0], STEPS[1]), (1.45, 1.85, STEPS[1], STEPS[2]),
            (1.9, 2.3, STEPS[2], STEPS[3])]
    for (h0, h1, pa, pb) in hops:
        if t < h1:
            if t < h0:   # brief crouch between hops
                p.update(x=pa[0], y=pa[1], mode="crouch", lean=0.25)
                return p
            x, y, u = _hop(G, C0 + h0, C0 + h1, pa, pb, arc=abs(pb[1] - pa[1]) * 0.4 + 60)
            p.update(x=x, y=y, mode="run", phase=u * 6.0, lean=0.2, stride=0.8)
            return p
    top = (X_TOP, TL_TOP)
    if t < 2.5:
        u = (t - 2.3) / 0.2
        p.update(x=lerp(STEPS[3][0], top[0], sstep(u)), y=TL_TOP, mode="walk", phase=t * 10)
        return p
    grip_y = TL_TOP - 1.22 * CH
    if t < T_GRAB - C0 + 0.1:
        u = ramp(t, 2.5, 0.3)
        p.update(x=top[0], y=TL_TOP, look=1.5)
        hx = top[0] + 0.06 * CH
        p["hands"] = ((hx - 0.05 * CH, lerp(TL_TOP - 0.45 * CH, grip_y, u)), (hx + 0.05 * CH, lerp(TL_TOP - 0.5 * CH, grip_y - 15, u)))
        return p
    if G < T_HANG:
        u = (G - (T_GRAB + 0.1)) / (T_HANG - T_GRAB - 0.1)
        npull = 7
        prog = clamp(u - 0.025 * math.sin(2 * math.pi * npull * u))
        y = lerp(TL_TOP, Y_DESK + 1.02 * CH, prog)
        s = 0.5 + 0.5 * math.sin(math.pi * npull * u * 2)
        hx = top[0] + 0.06 * CH
        p.update(x=top[0], y=y, mode="walk", phase=u * npull * math.pi * 2, stride=0.45, look=1.4)
        p["hands"] = ((hx - 0.04 * CH, y - CH * (1.1 + 0.22 * s)), (hx + 0.05 * CH, y - CH * (1.1 + 0.22 * (1 - s))))
        return p
    if G < T_DESK:
        x, y, u = _hop(G, T_HANG, T_DESK, (top[0], Y_DESK + 1.02 * CH), (X_DESK, Y_DESK), arc=90)
        p.update(x=x, y=y, mode="crouch" if u > 0.7 else "run", phase=u * 5, lean=0.25 * (1 - u), look=1.2)
        if u < 0.55:
            p["hands"] = ((x - 0.1 * CH, Y_DESK - 6), (x + 0.1 * CH, Y_DESK - 6))
        return p
    # ---- the attic
    p.update(x=X_DESK, y=Y_DESK, face=-1, look=1.6)
    if G < S(16):
        p["mouth"] = 0.0
        return p
    tx = 360.0
    if G < T_PALM:
        u = ramp(G, S(16), 0.5)
        p.update(face=1 if u > 0.15 else -1, x=lerp(X_DESK, tx, sstep(u)), mode="walk" if 0.05 < u < 0.95 else "stand",
                 phase=(G - S(16)) * 9, look=1.3)
        if G >= T_TOUCH:   # a hand on the old hand
            hx, hy, _ = hand_pos(1, G)
            k = ramp(G, T_TOUCH, 0.3)
            p["hands"] = ((p["x"] - 0.03 * CH, p["y"] - 0.42 * CH),
                          (lerp(p["x"] + 0.2 * CH, hx - 62, k), lerp(p["y"] - 0.5 * CH, hy + 8, k)))
        return p
    t = G - T_PALM
    if t < 0.5:            # the old hands lift away; you look up at the page
        p.update(x=tx, face=1, look=1.6 * ramp(t, 0.1, 0.3))
        if t < 0.15:
            hx, hy, _ = hand_pos(1, G)
            p["hands"] = ((p["x"] - 0.03 * CH, p["y"] - 0.42 * CH), (hx - 62, hy + 8))
        return p
    if t < 0.85:
        x, y, u = _hop(G, T_PALM + 0.5, T_PALM + 0.85, (tx, Y_DESK), KEY1, arc=80)
        p.update(x=x, y=y, mode="run", phase=u * 5, face=-1)
        return p
    if t < 0.92:
        p.update(x=KEY1[0], y=KEY1[1], mode="crouch", face=-1, lean=0.2)
        return p
    if t < 1.25:
        x, y, u = _hop(G, T_PALM + 0.92, T_PALM + 1.25, KEY1, KEY2, arc=80)
        p.update(x=x, y=y, mode="run", phase=u * 5, face=-1)
        return p
    if t < 2.3:            # along the keys to the word
        u = (t - 1.25) / 1.05
        p.update(x=lerp(KEY2[0], SPOT[0], sstep(u)), y=KEY2[1], mode="walk", phase=t * 10, face=-1, look=0.6)
        return p
    p.update(x=SPOT[0], y=SPOT[1], face=-1, look=1.6)
    if G < S(18):
        return p
    # ---- the rewrite
    qx, qy = PX0 + 6 * ADV, P_Y[1]
    sh = (p["x"], p["y"] - 0.74 * CH)
    if G < T_TOSS + 0.4:
        reach = ramp(G, S(18) + 0.05, 0.35)
        hand = (lerp(sh[0] + 0.1 * CH, qx + 8, reach), lerp(sh[1] + 0.3 * CH, qy + 22, reach))
        if G >= T_PEEL:
            q = quit_pos(G)
            hand = (q[0], q[1] + 20)
        p["hands"] = ((p["x"] + 0.06 * CH, p["y"] - 0.42 * CH), hand)
        p["look"] = 1.8
        return p
    gp = gold_progress(G)
    if G < T_DING:         # you walk under the line as the gold writes itself
        wx = PX0 + 4 * ADV - 8 + gp * GOLD_W
        p["x"] = lerp(SPOT[0], 40.0, sstep(gp))
        p["face"] = 1
        if 0.02 < gp < 0.98:
            p["mode"], p["phase"] = "walk", G * 8
        k = ramp(G, T_WRITE - 0.25, 0.3)
        sh = (p["x"], p["y"] - 0.74 * CH)
        p["hands"] = ((p["x"] - 0.05 * CH, p["y"] - 0.42 * CH),
                      (lerp(sh[0] + 0.1 * CH, wx, k), lerp(sh[1] + 0.3 * CH, qy + 24, k)))
        p["look"] = 1.8
        return p
    p.update(x=40.0, face=1, look=1.4, mouth=0.6 * ramp(G, T_DING, 0.4))
    k = ramp(G, T_DING + 0.1, 0.35)
    p["hands"] = ((p["x"] - 0.1 * CH, p["y"] - lerp(0.42, 1.15, k) * CH), (p["x"] + 0.12 * CH, p["y"] - lerp(0.42, 1.2, k) * CH))
    return p


# ---------------------------------------------------------------- the strip
def nf(G):
    return sum(sstep((G - r["ts"]) / 0.2) for r in ROWS)


def strip_dy(G):
    k = (G - (WIN[0][0] + 0.22)) / 0.7
    dy = -1500.0 if k <= 0 else (-1500 * (1 - ease_back(k)) if k < 1 else 0.0)
    dy -= 10 * pulse(G, S(9) + 0.06, 0.12)
    for name in ("NOT GOOD ENOUGH", "AHEAD OF YOU", "TOO LATE", "TIRED", "STOP"):
        dy += 5 * pulse(G, TEAR_T[name] + 0.03, 0.1)
    if G > T_GRAB:
        dt = G - T_GRAB
        dy += 16 * math.exp(-dt * 4.5) * math.cos(dt * 16)
    return dy


def strip_dx(G):
    dx = 0.0
    if T_SHUDDER - 0.05 < G < T_SHUDDER + 0.6:
        dx += 9 * math.sin((G - T_SHUDDER) * 70) * (1 - ramp(G, T_SHUDDER, 0.6))
    dx += 5 * math.sin(G * 80) * pulse(G, S(9) + 0.1, 0.25)
    if S(11) - 0.2 < G < E(13) + 0.6:
        dx += 1.6 * math.sin(G * 61)
    return dx


def row_y(k, G, n=None):
    n = nf(G) if n is None else n
    return Y_NEW - (n - 1 - k) * ROW + strip_dy(G)


def frag_center(name):
    k, i0, i1 = TEAR_ROW[name]
    tt = TEAR_T[name]
    return X0 + (i0 + i1) / 2 * ADV, row_y(k, tt)


def frag_size(name):
    _, i0, i1 = TEAR_ROW[name]
    return (i1 - i0) * ADV + 26, ROW - 8


def _jag_rect(w, h, seed, amp):
    r = random.Random(seed)
    pts = []
    n = max(4, int(w / 14))
    for i in range(n + 1):
        pts.append((w * i / n, r.uniform(0, amp)))
    m = max(2, int(h / 12))
    for i in range(1, m):
        pts.append((w - r.uniform(0, amp), h * i / m))
    for i in range(n, -1, -1):
        pts.append((w * i / n, h - r.uniform(0, amp)))
    for i in range(m - 1, 0, -1):
        pts.append((r.uniform(0, amp), h * i / m))
    return pts


def frag_img(name):
    key = ("frag", name)
    if key not in _cache:
        k, i0, i1 = TEAR_ROW[name]
        r = ROWS[k]
        sc = 1.5
        fw, fh = frag_size(name)
        im = Image.new("RGBA", (int(fw * sc), int(fh * sc)), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.polygon([(x * sc, y * sc) for x, y in _jag_rect(fw, fh, hash(name) % 997, 5)], fill=PAPER + (255,))
        f = ff(MONO, FS * sc)
        for j in range(i0, i1):
            ch = r["txt"][j]
            c = RED if (r["red"] and r["red"][0] <= j < r["red"][1]) else INK
            dd.text(((13 + (j - i0) * ADV) * sc, fh * sc / 2), ch, font=f, fill=c + (255,), anchor="lm")
        _cache[key] = im
    return _cache[key]


def hand_img(text, size):
    key = ("hand", text, size)
    if key not in _cache:
        sc = 1.5
        f = ff(HAND, size * sc)
        w = int(f.getlength(text) + 20 * sc)
        h = int(size * 1.5 * sc)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((10 * sc, h / 2), text, font=f, fill=GINK + (255,), anchor="lm",
                                stroke_width=max(1, int(1.2 * sc)), stroke_fill=(120, 66, 0, 255))
        _cache[key] = im
    return _cache[key]


WATCH_SIZE = 60
GOLD_SIZE = 62
GOLD_W = ff(HAND, GOLD_SIZE * 1.5).getlength("KEEP GOING.") / 1.5 + 20


def draw_hole(d, cam, x0, x1, yc, seed, glow_a=0.0):
    r = random.Random(seed)
    pts = []
    n = max(5, int((x1 - x0) / 16))
    top, bot = yc - 30, yc + 30
    for i in range(n + 1):
        pts.append((lerp(x0, x1, i / n), top + r.uniform(-6, 6)))
    pts.append((x1 + r.uniform(2, 9), yc))
    for i in range(n, -1, -1):
        pts.append((lerp(x0, x1, i / n), bot + r.uniform(-6, 6)))
    pts.append((x0 - r.uniform(2, 9), yc))
    sp = [cam.p(*q) for q in pts]
    rim = [cam.p(q[0] + (2 if q[0] > (x0 + x1) / 2 else -2), q[1] + (3 if q[1] > yc else -3)) for q in pts]
    d.polygon(rim, fill=(196, 184, 160, 255))
    d.polygon(sp, fill=(0, 0, 0, 0))
    if glow_a > 0.01:
        tpoly(d, sp, (255, 196, 90, int(200 * glow_a)))


def draw_strip(d, cam, G, g, end_state=False):
    dy, dx = strip_dy(G), strip_dx(G)
    top_y = Y_DESK - 26
    bot_y = Y_EDGE + dy
    a0, b0 = cam.p(SL + dx, top_y), cam.p(SR + dx, bot_y)
    if b0[1] < -20 or a0[1] > H + 20 or b0[0] < 0 or a0[0] > W:
        return
    paper = mix(PAPER, PAPER_G, g)
    y0s, y1s = max(-10, a0[1]), min(H + 10, b0[1])
    d.rectangle([a0[0], y0s, b0[0], y1s], fill=paper + (255,))
    ew = max(2, int(4 * cam.z))
    edge = mix(paper, (150, 140, 120), 0.35)
    d.line([(a0[0] + ew / 2, y0s), (a0[0] + ew / 2, y1s)], fill=edge + (255,), width=ew)
    d.line([(b0[0] - ew / 2, y0s), (b0[0] - ew / 2, y1s)], fill=edge + (255,), width=ew)
    if b0[1] < H + 10:
        d.line([(a0[0], b0[1] - ew / 2), (b0[0], b0[1] - ew / 2)], fill=edge + (255,), width=ew)
    n = nf(G)
    fade_age = 1 - ramp(G, C0 + 1.2, 1.0)
    f = ff(MONO, FS * cam.z)
    newest = max([k for k, r in enumerate(ROWS) if G >= r["ts"]], default=-1)
    for k, r in enumerate(ROWS):
        if G < r["ts"]:
            continue
        y = Y_NEW - (n - 1 - k) * ROW + dy
        sy = cam.p(0, y)[1]
        if sy < -50 or sy > H + 50 or y > bot_y - 20:
            continue
        age = (n - 1 - k)
        inkmix = clamp(age * 0.2, 0, 0.5) * fade_age
        hole = None
        if r["tear"] and G >= TEAR_T[r["tear"][2]]:
            hole = r["tear"]
        if r["hand"]:
            prog = clamp((G - r["t0"]) / (r["t1"] - r["t0"]))
            if prog > 0:
                im = hand_img(r["txt"], WATCH_SIZE)
                cw = max(1, int(im.width * prog))
                piece = im.crop((0, 0, cw, im.height))
                ww, hh = piece.width / 1.5, im.height / 1.5
                blit(d, cam, piece, X0 - 6 + ww / 2 + dx, y, ww, hh, 0, 1 - inkmix * 0.6)
                if prog < 1:
                    glow(d, *cam.p(X0 - 6 + ww + dx, y), 60 * cam.z, (255, 200, 90), 0.8)
            continue
        nv = typed(r, G)
        for j in range(nv):
            ch = r["txt"][j]
            if ch == " ":
                continue
            if hole and hole[0] <= j < hole[1]:
                continue
            c = RED if (r["red"] and r["red"][0] <= j < r["red"][1]) else INK
            rr = random.Random(k * 131 + j)
            c = mix(c, paper, inkmix + 0.1 * rr.random())
            jx = rr.uniform(-1, 1) * 1.0 * r["jit"]
            jy = rr.uniform(-1, 1) * 1.6 * r["jit"]
            sx, sy2 = cam.p(X0 + dx + j * ADV + jx, y + jy)
            d.text((sx, sy2), ch, font=f, fill=c + (255,), anchor="lm")
        if hole:
            draw_hole(d, cam, X0 + dx + hole[0] * ADV - 8, X0 + dx + hole[1] * ADV + 6, y, k * 17, glow_a=g)
        # cursor
        if k == newest and G < C0 + 1.0 and not end_state:
            busy = r["t0"] - 0.05 <= G <= r["t1"] + 0.05
            if busy or (G * 2.2) % 1 < 0.55:
                cx = X0 + dx + nv * ADV + 4
                q0, q1 = cam.p(cx, y - 0.36 * FS), cam.p(cx + 0.55 * ADV, y + 0.36 * FS)
                d.rectangle([q0[0], q0[1], q1[0], q1[1]], fill=mix(INK, paper, 0.25) + (255,))
    if newest < 0 and G < S(1):    # before the first line: a blinking cursor
        if (G * 2.2) % 1 < 0.55:
            q0, q1 = cam.p(X0 + dx + 4, Y_NEW + dy - 0.36 * FS), cam.p(X0 + dx + 4 + 0.55 * ADV, Y_NEW + dy + 0.36 * FS)
            d.rectangle([q0[0], q0[1], q1[0], q1[1]], fill=mix(INK, paper, 0.25) + (255,))


# ---------------------------------------------------------------- blocks
def block_img(name, g, var=""):
    gq = round(clamp(g) * 8) / 8
    key = ("blk", name, gq, var)
    if key not in _cache:
        b = BLOCKS[name]
        sc = 1.25
        w, h = int(b["w"] * sc), int(b["h"] * sc)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        stone = mix(b["stone"], (190, 146, 66), gq)
        ink = mix(b["ink"], (255, 228, 140), gq)
        rad = int(min(w, h) * 0.12)
        dd.rounded_rectangle([0, 0, w - 1, h - 1], rad, fill=mix(stone, (0, 0, 0), 0.35) + (255,))
        dd.rounded_rectangle([0, 0, w - 1, h - int(h * 0.09)], rad, fill=stone + (255,))
        dd.line([(rad, 3), (w - rad, 3)], fill=mix(stone, (255, 255, 255), 0.3) + (255,), width=4)
        rr = random.Random(hash(name) % 1000)
        for _ in range(int(w * h / 1800)):
            x, y = rr.uniform(8, w - 8), rr.uniform(8, h - 14)
            s = rr.uniform(1.5, 3.5)
            dd.ellipse([x - s, y - s, x + s, y + s], fill=mix(stone, (0, 0, 0), rr.uniform(0.12, 0.3)) + (255,))
        for _ in range(2):
            x, y = rr.uniform(0.1, 0.9) * w, rr.uniform(0.1, 0.4) * h
            pts = [(x, y)]
            for _ in range(4):
                x += rr.uniform(-12, 12)
                y += rr.uniform(6, 16)
                pts.append((x, y))
            dd.line(pts, fill=mix(stone, (0, 0, 0), 0.4) + (255,), width=2)
        if var == "crack":
            x = w * 0.52
            pts = [(x, 0)]
            y = 0
            while y < h:
                y += rr.uniform(10, 22)
                x += rr.uniform(-16, 16)
                pts.append((x, min(h, y)))
            dd.line(pts, fill=(30, 6, 8, 255), width=6)
        f = font(int(b["fs"] * sc))
        n = len(b["lines"])
        lh = b["fs"] * sc * 1.02
        y0 = (h - h * 0.09) / 2 - (n - 1) * lh / 2
        for i, s in enumerate(b["lines"]):
            dd.text((w / 2 + 3, y0 + i * lh + 4), s, font=f, fill=mix(stone, (0, 0, 0), 0.5) + (255,), anchor="mm")
            dd.text((w / 2, y0 + i * lh), s, font=f, fill=ink + (255,), anchor="mm")
        _cache[key] = im
    return _cache[key]


def _flight(name, G, target):
    tt, dur = TEAR_T[name], FALL_DUR[name]
    x0, y0 = frag_center(name)
    u = (G - tt) / dur
    if u < 0.16:
        k = u / 0.16
        return dict(x=x0 + math.sin(G * 90) * 3, y=y0 + 6 * k, ang=math.sin(G * 70) * 3, m=0.0, s=1 + 0.1 * k)
    v = (u - 0.16) / 0.84
    x1, y1, a1 = target
    spin = 14 if name in ("TIRED", "AHEAD OF YOU") else -12
    return dict(x=lerp(x0, x1, sstep(v)), y=y0 + (y1 - y0) * v * v, ang=a1 * sstep(v) + spin * math.sin(math.pi * v),
                m=sstep((v - 0.02) / 0.42), s=1.1)


def block_state(name, G):
    tt = TEAR_T[name]
    if G < tt:
        return None
    lt = LAND_T[name]
    if name == "TIRED":
        if G < lt:
            return _flight(name, G, back_anchor(you_pose(G)))
        t_off = T_SHRUG + 0.1
        if G < t_off:
            bx, by, ba = back_anchor(you_pose(G))
            sq = 0.12 * pulse(G, lt + 0.04, 0.15)
            return dict(x=bx, y=by, ang=ba, m=1.0, sx=1 + sq, sy=1 - sq)
        bx, by, ba = back_anchor(you_pose(t_off))
        u = clamp((G - t_off) / (T_TIRED_OFF - t_off))
        x1, y1, a1 = TIRED_REST
        sq = 0.1 * pulse(G, T_TIRED_OFF + 0.03, 0.12)
        return dict(x=lerp(bx, x1, sstep(u)), y=lerp(by, y1, u * u) - 50 * math.sin(math.pi * u),
                    ang=lerp(ba, a1, sstep(u)) + 25 * math.sin(math.pi * u), m=1.0, sx=1 + sq, sy=1 - sq)
    if name == "STOP":
        if G < lt:
            cx, cy = stop_center(90)
            return _flight(name, G, (cx, cy, 90.0))
        th = stop_theta(G)
        cx, cy = stop_center(th)
        sq = 0.06 * pulse(G, lt + 0.03, 0.14)
        return dict(x=cx, y=cy, ang=th, m=1.0, sx=1 - sq, sy=1 + sq, var="crack" if G >= T_CRASH else "")
    x1, y1, a1 = REST[name]
    if G < lt:
        return _flight(name, G, (x1, y1, a1))
    sq = 0.1 * pulse(G, lt + 0.04, 0.15)
    return dict(x=x1, y=y1 + BLOCKS[name]["h"] * sq / 2, ang=a1, m=1.0, sx=1 + sq * 0.6, sy=1 - sq)


def draw_block(d, cam, name, st, g):
    b = BLOCKS[name]
    m = st["m"]
    fw, fh = frag_size(name)
    s = st.get("s", 1.0)
    w = lerp(fw * s, b["w"], m) * st.get("sx", 1.0)
    h = lerp(fh * s, b["h"], m) * st.get("sy", 1.0)
    if m < 0.999:
        blit(d, cam, frag_img(name), st["x"], st["y"], w, h, st["ang"], 1.0 if m < 0.5 else 2 * (1 - m))
    if m > 0.001:
        blit(d, cam, block_img(name, g, st.get("var", "")), st["x"], st["y"], w, h, st["ang"], min(1.0, 2 * m))


def dust_burst(d, cam, G, t0, x, y, spread, n=26, seed=3, color=(225, 220, 235)):
    k = (G - t0) / 0.9
    if 0 < k < 1:
        sx, sy = cam.p(x, y)
        particles(d, sx, sy, spread * cam.z, k, color, n=n, seed=seed, rise=0.6, a=0.8, size=max(2, int(5 * cam.z)))


# ---------------------------------------------------------------- the ground (page line)
def draw_ground(d, cam, G, g):
    sy = cam.p(0, 0)[1]
    if sy < -60 or sy > H + 60:
        return
    c = mix(LINE, (255, 214, 120), g)
    d.line([(0, sy), (W, sy)], fill=c + (255,), width=max(2, int(4 * cam.z)))
    day = 1 + scroll(G) / 150
    v = speed(G)
    ta = clamp(1 - (v - 250) / 700) * (1 - ramp(G, C0 + 2.5, 0.8))
    if ta > 0.02:
        xmin, xmax = cam.cx - W / 2 / cam.z, cam.cx + W / 2 / cam.z
        k0 = int(math.floor(day + (xmin - X_YOU) / 150)) - 1
        k1 = int(math.ceil(day + (xmax - X_YOU) / 150)) + 1
        fsml = font(max(8, int(22 * cam.z)), False)
        for k in range(max(1, k0), k1 + 1):
            sx = cam.p(X_YOU + (k - day) * 150, 0)[0]
            d.line([(sx, sy), (sx, sy + 16 * cam.z)], fill=col(c + (255,), 0.7 * ta), width=max(1, int(2 * cam.z)))
            if k % 5 == 0 or k == 1:
                d.text((sx, sy + 38 * cam.z), str(k), font=fsml, fill=col(c + (255,), 0.35 * ta), anchor="mm")
    # speed lines while you sprint
    sl = clamp((v - 900) / 1800)
    if sl > 0.02:
        rr = random.Random(5)
        for i in range(9):
            yy = sy - rr.uniform(20, 260) * cam.z
            ln = rr.uniform(140, 420) * cam.z
            xx = (rr.uniform(0, W + 600) - scroll(G) * 0.9 * cam.z * rr.uniform(0.7, 1.2)) % (W + 600) - 300
            d.line([(xx, yy), (xx + ln, yy)], fill=col(c + (255,), 0.25 * sl), width=max(1, int(3 * cam.z)))
    # day counter under you
    ca = ramp(G, WIN[0][0] + 0.6, 0.6) * (1 - ramp(G, C0 + 1.0, 0.6))
    if ca > 0.02:
        n = int(min(47, max(1, math.floor(day + 1e-6))))
        pop = 1 + 0.25 * pulse(G, T_DAY47, 0.3)
        sx = cam.p(X_YOU, 0)[0]
        d.text((sx, sy + 62 * cam.z), f"DAY {n}", font=font(max(8, int(30 * cam.z * pop))),
               fill=col(c + (255,), 0.9 * ca), anchor="mm")


# ---------------------------------------------------------------- the attic
HEAD = (0.0, Y_DESK - 1060.0)
RH = 195.0
SHX, SHY = 500.0, Y_DESK - 800.0          # the giant's shoulders
PAGE_TOP = Y_DESK - 700
KEY_ROWS = ((Y_DESK - 70, 11), (Y_DESK - 150, 10), (Y_DESK - 230, 9))
KEY1 = (336.0, Y_DESK - 97.0)             # key tops you hop onto
KEY2 = (294.0, Y_DESK - 177.0)
SPOT = (-200.0, Y_DESK - 177.0)           # under QUIT


def hood_k(G):
    return sstep((G - T_HOOD) / 1.1)


def gold_progress(G):
    return clamp((G - T_WRITE) / 1.2)


def quit_pos(G):
    """The peeled QUIT label: world (x, y, angle)."""
    qx0, qy0 = PX0 + 6 * ADV, P_Y[1]
    if G < T_PEEL:
        return qx0, qy0, 0.0
    if G < T_TOSS:
        u = sstep((G - T_PEEL) / (T_TOSS - T_PEEL))
        return qx0 + 40 * u, qy0 + 40 * u, -14 * u
    t = G - T_TOSS
    if t < 0.8:
        u = t / 0.8
        x = lerp(qx0 + 40, -820, sstep(u))
        y = lerp(qy0 + 40, Y_DESK - 600, u) - 170 * math.sin(math.pi * u)
        return x, y, -14 + 330 * sstep(u)
    tau = t - 0.8
    return -820 + 70 * math.sin(tau * 1.8), Y_DESK - 600 + 300 * tau + 36 * tau * tau, 316 + 28 * math.sin(tau * 2.2)


def draw_giant_back(d, cam, G, g):
    """Torso, hood and head of the narrator, behind the typewriter."""
    body = mix(OLDC, (255, 196, 96), 0.6 * g)
    br = 6 * math.sin(G * 1.5)
    tor = [(-SHX, SHY - 50 + br), (SHX, SHY - 50 + br), (370, Y_DESK + 60), (-370, Y_DESK + 60)]
    d.polygon([cam.p(*q) for q in tor], fill=body + (255,))
    for sx_ in (-SHX, SHX):
        q = cam.p(sx_, SHY + 40 + br)
        rr = 110 * cam.z
        d.ellipse([q[0] - rr, q[1] - rr, q[0] + rr, q[1] + rr], fill=body + (255,))
    hx, hy = cam.p(HEAD[0], HEAD[1] + br * 0.6)
    limb(d, (hx, hy), cam.p(0, SHY), body + (255,), 170 * cam.z)
    r = RH * cam.z
    k = hood_k(G)
    k1, k2 = sstep(k * 2), sstep(k * 2 - 1)
    hood = (64, 60, 76, 255)
    rim = (96, 90, 110, 255)
    dy = (-0.3 * k1 + 1.75 * k2) * r     # the hood slides back, then drops behind the shoulders
    hood_pts = [(0, -1.95), (0.55, -1.62), (1.08, -1.05), (1.32, -0.3), (1.38, 0.5), (1.62, 1.25), (0.95, 1.15),
                (0.0, 1.05), (-0.95, 1.15), (-1.62, 1.25), (-1.38, 0.5), (-1.32, -0.3), (-1.08, -1.05), (-0.55, -1.62)]
    d.polygon([(hx + a * r, hy + b * r + dy) for a, b in hood_pts], fill=hood)
    face = mix((16, 14, 22), body, sstep(k * 1.5))
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=face + (255,))
    # eyes: two glints in the dark, then your eyes, tired
    yx = X_DESK if G < S(16) else 360.0
    if G > T_PALM + 0.5:
        yx = you_pose(G)["x"]
    ldx = clamp((yx - HEAD[0]) / 1500, -0.13, 0.13)
    ldy = 0.1
    ec = (16, 14, 20, 255)
    if k < 0.5:
        gl = mix((170, 170, 190), (16, 14, 20), sstep(k * 2))
        for o in (-0.3, 0.3):
            ex, ey = hx + (o + ldx) * r, hy + (ldy - 0.02) * r
            er = 0.055 * r
            d.ellipse([ex - er, ey - er * 0.7, ex + er, ey + er * 0.7], fill=gl + (255,))
    else:
        tired = 1 - ramp(G, S(16) + 0.35, 0.6)
        for o in (-0.3, 0.3):
            ex, ey = hx + (o + ldx) * r, hy + (ldy - 0.05) * r
            er = 0.085 * r
            if tired > 0.5:
                d.line([(ex - er * 1.2, ey), (ex + er * 1.2, ey)], fill=ec, width=max(2, int(er * 0.7)))
            else:
                ho = er * 1.25 * (1 - 0.35 * tired)
                d.ellipse([ex - er, ey - ho, ex + er, ey + ho], fill=ec)
        mouth = -0.45 + 1.15 * ramp(G, T_DING + 0.1, 0.6)
        mx, my = hx + ldx * r * 0.6, hy + 0.45 * r
        w = 0.25 * r
        d.line([(mx - w, my - mouth * 0.16 * r), (mx, my + mouth * 0.1 * r), (mx + w, my - mouth * 0.16 * r)],
               fill=ec, width=max(2, int(0.045 * r)), joint="curve")
    if k1 < 0.999:   # the hood's front edge framing the dark face, pushed back as it falls
        rw = int(0.3 * r * (1 - k1))
        if rw >= 2:
            off = -0.75 * k1 * r
            d.arc([hx - 1.1 * r, hy - 1.12 * r + off, hx + 1.1 * r, hy + 1.1 * r + off], 180 + 25 * k1, 360 - 25 * k1,
                  fill=rim, width=rw)
            if k1 < 0.05:
                d.arc([hx - 1.1 * r, hy - 1.12 * r, hx + 1.1 * r, hy + 1.1 * r], 0, 180, fill=hood, width=rw)


def draw_page(d, cam, G, g):
    paper = mix(PAPER, PAPER_G, ramp(G, T_DING, 0.5))
    a, b = cam.p(-430, PAGE_TOP), cam.p(430, Y_DESK - 380)
    if b[1] < 0 or a[1] > H:
        return
    d.rectangle([a[0], a[1], b[0], b[1]], fill=paper + (255,))
    f = ff(MONO, FS * cam.z)
    for i, r in enumerate(P_ROWS):
        nv = typed(r, G)
        for j in range(nv):
            ch = r["txt"][j]
            if ch == " ":
                continue
            isq = r["red"] and r["red"][0] <= j < r["red"][1]
            if isq and G >= T_PEEL:
                continue
            c = RED if isq else INK
            rr = random.Random(900 + i * 50 + j)
            sx, sy = cam.p(PX0 + j * ADV + rr.uniform(-1, 1), P_Y[i] + rr.uniform(-1.5, 1.5))
            d.text((sx, sy), ch, font=f, fill=mix(c, paper, 0.08 * rr.random()) + (255,), anchor="lm")
    if G >= T_PEEL:   # a faint ghost where the label was
        q0, q1 = cam.p(PX0 + 4 * ADV - 6, P_Y[1] - 30), cam.p(PX0 + 8 * ADV + 6, P_Y[1] + 30)
        tpoly(d, [(q0[0], q0[1]), (q1[0], q0[1]), (q1[0], q1[1]), (q0[0], q1[1])], (150, 120, 100, 40))
    prog = gold_progress(G)
    if prog > 0:
        im = hand_img("KEEP GOING.", GOLD_SIZE)
        cw = max(1, int(im.width * prog))
        piece = im.crop((0, 0, cw, im.height))
        ww, hh = piece.width / 1.5, im.height / 1.5
        gx = PX0 + 4 * ADV - 8
        if G > T_DING:
            glow(d, *cam.p(gx + GOLD_W / 2, P_Y[1]), 330 * cam.z, (255, 196, 90), 0.9 * pulse(G, T_DING + 0.25, 0.9))
        blit(d, cam, piece, gx + ww / 2, P_Y[1] + 2, ww, hh)
        if prog < 1:
            glow(d, *cam.p(gx + ww, P_Y[1]), 70 * cam.z, (255, 200, 90), 0.9)
    # cursor on the page while the narrator types
    if C0 + 3.0 < G < T_TYPE_STOP + 0.6:
        cur = 1 if G > P_ROWS[1]["t0"] - 0.2 else 0
        r = P_ROWS[cur]
        nv = typed(r, G)
        if (G * 2.2) % 1 < 0.6 or r["t0"] <= G <= r["t1"]:
            q0, q1 = cam.p(PX0 + nv * ADV + 4, P_Y[cur] - 0.36 * FS), cam.p(PX0 + nv * ADV + 4 + 0.55 * ADV, P_Y[cur] + 0.36 * FS)
            d.rectangle([q0[0], q0[1], q1[0], q1[1]], fill=mix(INK, paper, 0.25) + (255,))


def draw_typewriter(d, cam, G, g):
    body = mix((38, 38, 48), (96, 74, 40), 0.5 * g)
    hi = mix((86, 86, 104), (220, 170, 90), 0.5 * g)
    pts = [(-570, Y_DESK), (570, Y_DESK), (470, Y_DESK - 330), (-470, Y_DESK - 330)]
    d.polygon([cam.p(*q) for q in pts], fill=body + (255,))
    d.line([cam.p(-470, Y_DESK - 330), cam.p(470, Y_DESK - 330)], fill=hi + (255,), width=max(2, int(5 * cam.z)))
    typing = P_ROWS[0]["t0"] - 0.1 < G < T_TYPE_STOP
    rr = random.Random(int(G * 18))
    pressed = rr.randrange(30) if typing else -1
    you = you_pose(G) if G > T_PALM + 0.5 else None
    idx = 0
    for ky, n in KEY_ROWS:
        x0 = -(n - 1) / 2 * 84
        for j in range(n):
            dip = 7 if idx == pressed else 0
            if you and abs(you["y"] - (ky - 27)) < 4 and abs(you["x"] - (x0 + j * 84)) < 42:
                dip = 6
            idx += 1
            sx, sy = cam.p(x0 + j * 84, ky + dip)
            r1, r2 = 27 * cam.z, 19 * cam.z
            d.ellipse([sx - r1, sy - r1, sx + r1, sy + r1], fill=(206, 200, 186, 255))
            d.ellipse([sx - r2, sy - r2 - 2 * cam.z, sx + r2, sy + r2 - 2 * cam.z], fill=(58, 56, 66, 255))
    # platen roller with knobs, and the return lever
    a, b = cam.p(-520, Y_DESK - 412), cam.p(520, Y_DESK - 330)
    d.rounded_rectangle([a[0], a[1], b[0], b[1]], int(30 * cam.z), fill=(24, 24, 30, 255))
    d.line([cam.p(-500, Y_DESK - 395), cam.p(500, Y_DESK - 395)], fill=hi + (255,), width=max(1, int(3 * cam.z)))
    for sxw in (-560, 560):
        q = cam.p(sxw, Y_DESK - 371)
        rk = 48 * cam.z
        d.ellipse([q[0] - rk, q[1] - rk, q[0] + rk, q[1] + rk], fill=body + (255,), outline=hi + (255,), width=max(1, int(4 * cam.z)))
    lev = 14 * pulse(G, T_DING - 0.05, 0.25)
    limb(d, cam.p(-600, Y_DESK - 400), cam.p(-700 + lev, Y_DESK - 480 - lev), hi + (255,), 18 * cam.z)
    limb(d, cam.p(-700 + lev, Y_DESK - 480 - lev), cam.p(-790 + lev, Y_DESK - 470 - lev), hi + (255,), 18 * cam.z)


def draw_hand(d, cam, x, y, body, up=0.0, side=1):
    sx, sy = cam.p(x, y)
    z = cam.z
    rx, ry = lerp(80, 125, up) * z, lerp(64, 44, up) * z
    d.ellipse([sx - rx, sy - ry, sx + rx, sy + ry], fill=body + (255,))
    # thumb
    tx = sx - side * rx * lerp(0.75, 0.95, up)
    ty = sy - ry * lerp(0.2, 0.9, up)
    tr = 26 * z
    d.ellipse([tx - tr * 1.3, ty - tr, tx + tr * 1.3, ty + tr], fill=body + (255,))
    if up > 0.5:  # curled fingertips on the far side of an open palm
        fx = sx + side * rx * 0.85
        d.ellipse([fx - 30 * z, sy - ry - 22 * z, fx + 30 * z, sy + 10 * z], fill=body + (255,))


def draw_giant_arms(d, cam, G, g):
    body = mix(OLDC, (255, 196, 96), 0.6 * g)
    w = 108 * cam.z
    for side in (-1, 1):
        c = mix(body, (0, 0, 0), 0.22) if side < 0 else body
        hx, hy, opn = hand_pos(side, G)
        sh = (side * SHX, SHY + 40)
        el = ik(sh, (hx, hy), 440, 430, -side)
        limb(d, cam.p(*sh), cam.p(*el), c + (255,), w)
        limb(d, cam.p(*el), cam.p(hx, hy), c + (255,), w * 0.92)
        draw_hand(d, cam, hx, hy, c, opn, -side)


def draw_desk_and_lamp(d, cam, G, g, front=False):
    if not front:
        desk = mix((46, 40, 44), (120, 90, 50), 0.4 * g)
        a, b = cam.p(-1700, Y_DESK), cam.p(1700, Y_DESK + 80)
        d.rectangle([a[0], a[1], b[0], b[1]], fill=desk + (255,))
        d.line([a, (b[0], a[1])], fill=mix(desk, (255, 210, 150), 0.35) + (255,), width=max(2, int(4 * cam.z)))
        return
    lc = (70, 66, 78, 255)
    base = cam.p(1080, Y_DESK - 16)
    d.ellipse([base[0] - 120 * cam.z, base[1] - 22 * cam.z, base[0] + 120 * cam.z, base[1] + 16 * cam.z], fill=lc)
    j1, j2 = cam.p(1010, Y_DESK - 640), cam.p(800, Y_DESK - 940)
    limb(d, cam.p(1080, Y_DESK - 20), j1, lc, 22 * cam.z)
    limb(d, j1, j2, lc, 22 * cam.z)
    shade = [cam.p(*q) for q in ((690, Y_DESK - 1010), (880, Y_DESK - 930), (790, Y_DESK - 800), (610, Y_DESK - 880))]
    d.polygon(shade, fill=(90, 84, 98, 255))
    bulb = cam.p(690, Y_DESK - 850)
    glow(d, bulb[0], bulb[1], 120 * cam.z, (255, 214, 150), 0.9)


def attic_light(d, cam, G, g):
    c = cam.p(0, Y_DESK - 520)
    glow(d, c[0], c[1], 1100 * cam.z, (255, 190, 120), 0.32 + 0.4 * g)
    tpoly(d, [cam.p(700, Y_DESK - 860), cam.p(640, Y_DESK - 840), cam.p(-560, Y_DESK - 40), cam.p(560, Y_DESK - 40)],
          (255, 214, 150, 22))


def attic_on_screen(cam):
    return cam.p(0, Y_DESK + 100)[1] > 0


# ---------------------------------------------------------------- atmosphere
_MOTES = [(random.Random(i).uniform(0, W + 200), random.Random(i + 99).uniform(0, H + 200),
           random.Random(i + 7).uniform(6, 20), random.Random(i + 3).uniform(0, 6.3), random.Random(i + 5).uniform(1.2, 3.0))
          for i in range(46)]


def motes(d, cam, G, a=0.5, gold=0.0):
    c = mix((210, 215, 255), (255, 210, 120), gold)
    for bx, by, sp, ph, r in _MOTES:
        x = (bx - cam.cx * cam.z * 0.55 + 25 * math.sin(G * 0.4 + ph)) % (W + 200) - 100
        y = (by - cam.cy * cam.z * 0.55 - G * sp) % (H + 200) - 100
        rr = r * (0.6 + 0.4 * cam.z)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col(c + (255,), a * (0.4 + 0.6 * math.sin(G + ph) ** 2)))


def top_dark(d, a):
    if a <= 0.01:
        return
    if "topg" not in _cache:
        im = Image.new("RGBA", (W, 150))
        dd = ImageDraw.Draw(im)
        for y in range(150):
            dd.line([(0, y), (W, y)], fill=(0, 0, 0, int(255 * (1 - y / 150) ** 1.5)))
        _cache["topg"] = im
    d._image.alpha_composite(alpha_img(_cache["topg"], a), (0, 0))


# ---------------------------------------------------------------- camera
KEYS = [
    (WIN[0][0], -110, -700, 1.30),
    (S(2) - 0.05, -120, -690, 1.36),
    (S(3) - 0.1, -150, -390, 1.00),
    (E(7) + 0.3, -160, -385, 1.03),
    (E(8) - 0.3, -200, -385, 1.06),
    (S(11) - 0.1, -160, -400, 0.95),
    (E(13) + 0.7, -110, -420, 0.82),
    (C0 + 2.5, 40, -620, 0.84),
    (C0 + 4.6, 60, Y_DESK - 330, 0.76),
    (T_DESK + 0.05, 20, Y_DESK - 650, 0.64),
    (E(16) + 0.4, 60, Y_DESK - 640, 0.69),
    (S(17) + 2.4, -110, Y_DESK - 430, 1.06),
    (T_DING + 0.25, -80, Y_DESK - 440, 1.12),
    (S(18) + 4.4, 0, Y_DESK - 650, 0.72),
]
_KT = [k[0] for k in KEYS]
_KX = [k[1] for k in KEYS]
_KY = [k[2] for k in KEYS]
_KZ = [math.log(k[3]) for k in KEYS]
SHAKES = [(LAND_T["TIRED"], 7), (LAND_T["STOP"], 18), (T_TIRED_OFF, 6), (T_CRASH, 15), (S(9) + 0.05, 5),
          (LAND_T["NOT GOOD ENOUGH"], 13), (LAND_T["AHEAD OF YOU"], 13), (LAND_T["TOO LATE"], 14), (T_DING, 5)]


def shake_off(G, z):
    dx = dy = 0.0
    for gs, amp in SHAKES:
        dt = G - gs
        if 0 <= dt < 0.7:
            e = amp * math.exp(-dt * 8)
            dx += math.sin(dt * 71) * e / z
            dy += math.cos(dt * 63) * e / z
    return dx, dy


def cam_at(G):
    cx, cy, z = pchip(_KT, _KX, G), pchip(_KT, _KY, G), math.exp(pchip(_KT, _KZ, G))
    dx, dy = shake_off(G, z)
    return Cam(cx + dx, cy + dy, z)


# ---------------------------------------------------------------- the frame
def world(d, G, zp, cam=None):
    if G >= WIN[19][0]:
        epilogue(d, G, zp)
        return
    cam = cam_at(G) if cam is None else Cam(cam.cx, cam.cy, cam.z)
    cam.z /= zp
    g = ramp(G, T_DING + 0.15, 1.2)
    motes(d, cam, G, 0.45, g)
    attic = attic_on_screen(cam)
    if attic:
        attic_light(d, cam, G, g)
        draw_giant_back(d, cam, G, g)
        draw_desk_and_lamp(d, cam, G, g)
    draw_strip(d, cam, G, g)
    if attic:
        draw_page(d, cam, G, g)
        draw_typewriter(d, cam, G, g)
        draw_giant_arms(d, cam, G, g)
        draw_desk_and_lamp(d, cam, G, g, front=True)
        if T_DING < G < T_DING + 1.6:
            q = cam.p(PX0 + 4 * ADV + GOLD_W / 2, P_Y[1])
            particles(d, q[0], q[1], 500 * cam.z, (G - T_DING) / 1.6, (255, 206, 110), n=60, seed=11, rise=1.4, size=max(2, int(5 * cam.z)))
        if G > T_PEEL:
            qx, qy, qa = quit_pos(G)
            blit(d, cam, frag_img_quit(), qx, qy, 4 * ADV + 26, ROW - 8, qa)
    draw_ground(d, cam, G, g)
    p = you_pose(G)
    flying = []
    for name in ("STOP", "NOT GOOD ENOUGH", "AHEAD OF YOU", "TOO LATE", "TIRED"):
        st = block_state(name, G)
        if st is None:
            continue
        landed = G >= LAND_T[name]
        if name == "TIRED" and landed and G < T_SHRUG + 0.1:
            continue                      # drawn with you
        if landed:
            draw_block(d, cam, name, st, g)
        else:
            flying.append((name, st))
    dust_burst(d, cam, G, LAND_T["STOP"], PIV_X - T_S / 2, -10, 260, seed=4)
    dust_burst(d, cam, G, T_CRASH, PIV_X + L_S / 2, -10, 330, n=34, seed=5)
    dust_burst(d, cam, G, T_TIRED_OFF, TIRED_REST[0], -10, 200, seed=6)
    for name in ("NOT GOOD ENOUGH", "AHEAD OF YOU", "TOO LATE"):
        x1, y1, _ = REST[name]
        dust_burst(d, cam, G, LAND_T[name], x1, y1 + BLOCKS[name]["h"] / 2, 300, seed=len(name))
    if p["carry"] and G >= LAND_T["TIRED"]:
        st = block_state("TIRED", G)
        if st:
            draw_block(d, cam, "TIRED", st, g)
    sx, sy = cam.p(p["x"], p["y"])
    hands = tuple(cam.p(*q) for q in p["hands"]) if p["hands"] else None
    figure(d, sx, sy, CH * cam.z, GOLD, p["mode"], phase=p["phase"], face=p["face"], lean=p["lean"], look=p["look"],
           tired=p["tired"], head_down=p["head_down"], mouth=p["mouth"], hands=hands, streak=p["streak"], stride=p["stride"])
    for name, st in flying:
        draw_block(d, cam, name, st, g)
    top_dark(d, 0.85 * (1 - ramp(G, C0 + 1.6, 1.0)))
    if G < WIN[0][0] + 1.2:
        pass
    a = 0.35 * pulse(G, LAND_T["STOP"] + 0.02, 0.18) + 0.2 * pulse(G, T_CRASH + 0.02, 0.18)
    if a > 0.01:
        overlay(d, (255, 255, 255), a * 0.5)
    if T_DING - 0.05 < G < T_DING + 0.8:
        overlay(d, (255, 200, 110), 0.3 * pulse(G, T_DING + 0.05, 0.5))


def frag_img_quit():
    key = ("frag", "QUITPAGE")
    if key not in _cache:
        sc = 1.5
        fw, fh = 4 * ADV + 26, ROW - 8
        im = Image.new("RGBA", (int(fw * sc), int(fh * sc)), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.polygon([(x * sc, y * sc) for x, y in _jag_rect(fw, fh, 77, 3)], fill=PAPER + (255,))
        f = ff(MONO, FS * sc)
        for j, ch in enumerate("QUIT"):
            dd.text(((13 + j * ADV) * sc, fh * sc / 2), ch, font=f, fill=RED + (255,), anchor="lm")
        _cache[key] = im
    return _cache[key]


def epilogue(d, G, zp):
    """A new shot: the torn-off QUIT tumbles down past your golden story and the golden stairs, out of the world."""
    tq = G - WIN[19][0]
    qy = -1450 + 640 * tq + 70 * tq * tq
    qx = -760 + 90 * math.sin(tq * 1.9)
    qa = 35 * math.sin(tq * 2.3) + 20 * tq
    hold = 250.0
    cy = qy + 120
    if cy > hold - 200:     # ease into a hold just below the page line
        cy = hold - 200 + 200 * (1 - math.exp(-(cy - (hold - 200)) / 200))
    cam = Cam(-300 + 30 * tq, cy, 0.8 / zp)
    g = 1.0
    motes(d, cam, G, 0.5, 1.0)
    draw_strip(d, cam, G, g, end_state=True)
    draw_ground(d, cam, G, g)
    for name in ("STOP", "NOT GOOD ENOUGH", "AHEAD OF YOU", "TOO LATE", "TIRED"):
        st = block_state(name, G)
        if st:
            draw_block(d, cam, name, st, g)
    qa_ = 1 - ramp(qy, 250, 450)
    sx, sy = cam.p(qx, qy)
    glow(d, sx, sy, 130 * cam.z, (255, 90, 80), 0.35 * qa_)
    blit(d, cam, frag_img_quit(), qx, qy, 4 * ADV + 26, ROW - 8, qa, qa_)
    overlay(d, (0, 0, 0), 0.3 * ramp(tq, 1.5, 0.8))
    _on_layer(final_card, d, 1.0, tq - 1.7, 3.0, ["WHAT WORD WOULD YOU", "THROW AWAY?"], colors=[WHITE, GOLD],
              size=92, y=H / 2 + 160, glow_col=(255, 190, 90))


# ---------------------------------------------------------------- the hook: cold open on day 47, then rewind
CO_END = 1.85        # the cold open ends just after STOP slams down in front of you
RW_END = 2.85        # the rewind lands on the empty page; the story starts from there


def co_G(t):
    """Story time shown by the cold open at film time t: line 0 ("You stop.") plays over line 7's moment."""
    s0, e0 = S(0), E(0)
    if t <= e0:
        return S(7) + (t - s0) * (E(7) - S(7)) / max(0.1, e0 - s0)
    return E(7) + (t - e0)


def co_time(G):
    """Inverse of co_G: the film time at which the cold open shows story time G."""
    s0, e0 = S(0), E(0)
    if G <= E(7):
        return s0 + (G - S(7)) * (e0 - s0) / max(0.1, E(7) - S(7))
    return e0 + (G - E(7))


def hook_G(t):
    if t < CO_END:
        return co_G(t)
    if t < RW_END:
        return lerp(co_G(CO_END), RW_END, sstep((t - CO_END) / (RW_END - CO_END)))
    return t


def rw_time(G):
    """Film time at which the rewind passes story time G (for the sound design)."""
    hi = co_G(CO_END)
    y = clamp((hi - G) / (hi - RW_END))
    u = 0.5 - math.sin(math.asin(1 - 2 * y) / 3)      # inverse smoothstep
    return CO_END + u * (RW_END - CO_END)


def co_cam(t):
    """Tight on the page as YOU STOP. is typed, then down with the falling word to the tiny figure it lands in front of."""
    t_tear, t_land = co_time(TEAR_T["STOP"]), co_time(LAND_T["STOP"])
    a = (-40.0, Y_NEW - 40.0, 1.70 + 0.1 * sstep(clamp(t / t_tear)))      # the page, pushing in
    b = (-380.0, -330.0, 1.14 + 0.025 * clamp((t - t_land) / 0.6))       # you and the wall
    k = sstep(clamp((t - (t_tear - 0.05)) / (t_land - t_tear)))
    cx, cy = lerp(a[0], b[0], k), lerp(a[1], b[1], k)
    z = math.exp(lerp(math.log(a[2]), math.log(b[2]), k))
    dx, dy = shake_off(co_G(t), z)
    return Cam(cx + dx, cy + dy, z)


def vhs(d, t, k):
    """Tape-rewind look: desaturated picture, jumping bands, tracking lines and the rewind icon."""
    if k <= 0.01:
        return
    im = d._image
    rr = random.Random(int(t * 30) * 7 + 3)
    rgb = im.convert("RGB")
    out = Image.blend(rgb, ImageOps.grayscale(rgb).convert("RGB"), 0.7 * k)
    out.putalpha(im.getchannel("A"))
    for _ in range(6):
        y0, h = rr.randrange(0, H - 70), rr.randrange(6, 70)
        out.paste(out.crop((0, y0, W, y0 + h)), (int(rr.uniform(-1, 1) * 80 * k), y0))
    im.paste(out, (0, 0))
    for _ in range(3):
        y, h = rr.randrange(0, H), rr.randrange(2, 7)
        tpoly(d, [(0, y), (W, y), (W, y + h), (0, y + h)], (255, 255, 255, int(255 * 0.22 * k)))
    a = k * (0.8 + 0.2 * (int(t * 8) % 2))
    for i in range(2):
        x0 = 96 + i * 50
        tpoly(d, [(x0, 104), (x0 + 48, 76), (x0 + 48, 132)], (255, 255, 255, int(255 * a)))


def s_hook(d, t, dur):
    zp = 1 + CAMERA_PUSH * clamp(t / max(0.1, dur))
    G = hook_G(t)
    if t < CO_END:
        world(d, G, zp, cam=co_cam(t))
    elif t < RW_END:
        k = sstep(clamp((t - CO_END) / 0.35))
        c1, c2 = co_cam(CO_END), cam_at(G)
        cam = Cam(lerp(c1.cx, c2.cx, k), lerp(c1.cy, c2.cy, k), math.exp(lerp(math.log(c1.z), math.log(c2.z), k)))
        world(d, G, zp, cam=cam)
        u = (t - CO_END) / (RW_END - CO_END)
        vhs(d, t, min(1.0, u / 0.08, (1 - u) / 0.12))
    else:
        world(d, t, zp)


s_hook.seamless = True


def _scene(i):
    if i == 0:
        return s_hook

    def fn(d, t, dur):
        zp = 1 + CAMERA_PUSH * clamp(t / max(0.1, dur))
        world(d, WIN[i][0] + t, zp)
    fn.__name__ = f"s{i:02d}"
    fn.seamless = i not in (0, 19)
    return fn


SCENES = [_scene(i) for i in range(len(LINES) - 1)] + [s_follow]
