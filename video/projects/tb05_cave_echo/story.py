"""TaleBros #5 "Why the cave answers back": timeline + the 2D performance of Rex, Theo and Jax.

Shared by scene.py (Blender: card positions, sprites for shadows/reflections, Theo's lantern light, sound-wave
meshes) and film.py (crisp vector bros, bubbles, echo words, mix).
`state(who, t)` -> (floor position (m), facing direction, pose dict, extras); `draw(ctx, who, t, back)` draws the
bro in card units (feet at 0,0; 1 m = PX_PER_M units).
"""
import json, math, os, sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import talebros as tb  # noqa: E402
from talebros import rgb, ease, adir, INK  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -260, 260, -660, 40
WHO = ("theo", "rex", "jax")

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.1, "jax1": 3.25, "jax2": 6.3, "rex1": 8.15, "rex2": 10.4, "rex3": 12.6, "theo1": 14.45,
         "theo2": 16.35, "theo3": 19.95, "jax3": 21.7, "jax4": 23.5, "n2": 27.5}
SPEAKER = {"jax1": "jax", "jax2": "jax", "rex1": "rex", "rex2": "rex", "rex3": "rex", "theo1": "theo",
           "theo2": "theo", "theo3": "theo", "jax3": "jax", "jax4": "jax"}
# cave echoes: (clip, start, gain, text)
ECHOES = [("e_hello", 3.95, 0.62, "HELLO..."), ("e_hello", 4.65, 0.36, "hello..."), ("e_hello", 5.35, 0.2, "hello..."),
          ("e_there", 9.2, 0.55, "THERE..."), ("e_there", 9.8, 0.3, "there..."),
          ("e_copy", 11.75, 0.55, "COPYING ME..."),
          ("e_stop", 13.65, 0.5, "STOP..."), ("e_stop", 14.15, 0.22, "stop..."),
          ("e_smart", 25.3, 0.95, "SMART..."), ("e_bro", 26.05, 0.85, "BRO...")]
T_CLAP = 16.25
T_HIT = 17.25          # the clap's wave reaches the wall ...
T_BACK = 18.25         # ... and comes back to Jax
T_DROP = 25.3          # music drop on "SMART..."
T_FREEZE = 30.0
F_END = int(round(T_FREEZE * FPS)) - 1
JAX_MOUTH = (-1.0, 0.0, 1.55)

SHOTS = [  # (start, name)
    (0.0, "C1"), (3.2, "C2"), (4.5, "C2b"), (6.1, "C2c"), (8.1, "C3"), (10.3, "C3b"), (14.2, "C4"), (16.0, "C4b"),
    (19.8, "C4c"), (21.5, "C5"), (23.3, "C5b"), (25.3, "C5c"), (27.3, "C6")]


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
CUP = dict(la=120, le=122, ra=120, re=122)      # hands cupped round the mouth
FISTS = dict(la=60, le=100, ra=60, re=100)       # boxing stance
TUNNEL = (0.0, 1.0)                              # facing the dark tunnel
CAMWARD = (0.0, -1.0)


def state(who, t):
    """-> pos (x, y), facing (dx, dy), pose dict, extras {lantern, q, wave}"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {}
    face = TUNNEL
    if who == "jax":
        pos = (-1.0, 0.0)
        p.update(expr="grin", blink=blink(t, 1.1, 7.4, 12.0, 20.6))
        if t < 3.2:  # peeks into the dark ... then winds up a shout
            p.update(bob=abs(math.sin(t * 2 * math.pi * 1.6)) * 8, look=10 * math.sin(t * 2.2))
            k = ease(seg(t, 2.25, 2.7))
            if k:
                p.update(la=lerp(10, 120, k), le=lerp(6, 122, k), ra=lerp(10, 120, k), re=lerp(6, 122, k),
                         lean=-4 * k, bob=0)
        elif t < 4.3:  # HELLO!
            p.update(CUP, expr="grin", lean=-6, tilt=-4, bob=10 * seg(t, 3.2, 3.4))
        elif t < 8.1:  # who's copying me?? looks all around
            k = ease(seg(t, 4.3, 4.6))
            p.update(la=lerp(120, 10, k), le=lerp(122, 6, k), ra=lerp(120, 10, k), re=lerp(122, 6, k))
            p.update(expr="shock" if t < 5.0 else "skeptical", look=22 * math.sin((t - 4.4) * 3.6),
                     tilt=8 * math.sin((t - 4.4) * 3.6), looky=-2)
            if t >= 4.8:
                ex["q"] = seg(t, 4.8, 5.0)
            if 6.2 <= t < 7.6:
                p.update(expr="skeptical", ra=150, re=-40, look=-16, tilt=6)   # scratches his head
                ex["q"] = 1.0
        elif t < 14.2:  # watches Rex argue with the cave
            p.update(expr="grin", look=-18, looky=2, tilt=4 * math.sin(t * 2))
        elif t < 16.0:
            p.update(expr="neutral", look=-20)
        elif t < 19.8:  # the clap demo (seen from behind)
            face = (-1.0, 0.0)
            c = seg(t, T_CLAP - 0.25, T_CLAP)
            o = seg(t, T_CLAP, T_CLAP + 0.25)
            a = 70 * c * (1 - o) + 20
            p.update(la=a, ra=a, le=50 * c * (1 - o), re=50 * c * (1 - o), expr="happy")
            if t >= T_BACK:  # the echo hits him: little hop
                h = seg(t, T_BACK, T_BACK + 0.35)
                p.update(bob=math.sin(h * math.pi) * 40, expr="shock" if h < 1 else "grin")
        elif t < 21.5:
            p.update(expr="grin", look=-14)
        elif t < 23.3:  # whisper: leans in, hand by his mouth
            p.update(expr="smirk", la=120, le=122, ra=12, lean=-7, tilt=-8, look=-10, looky=4)
        elif t < 25.3:  # chest out, the smartest bro
            k = ease(seg(t, 23.3, 23.6))
            p.update(expr="grin", ra=lerp(12, 150, k), re=lerp(6, 30, k), la=lerp(120, 30, k), le=lerp(122, 60, k),
                     tilt=-6 * k, bob=6 * abs(math.sin((t - 23.3) * 7)))
        else:  # "SMART... BRO..." -> grin falters under the stares
            k = seg(t, 26.4, 26.8)
            p.update(expr="grin" if t < 26.6 else "happy", la=lerp(30, 10, k), le=lerp(60, 6, k), ra=lerp(150, 10, k),
                     re=lerp(30, 6, k), look=-10, sweat=1 if t > 26.6 else 0)
            if t > 28.9:  # caught: innocent shrug
                s = ease(seg(t, 28.9, 29.2))
                p.update(expr="happy", la=10 + 40 * s, ra=10 + 40 * s, le=6 + 80 * s, re=6 + 80 * s, sweat=2,
                         bob=-14 * s, tilt=-8 * s)
        return pos, face, p, ex

    if who == "rex":
        pos = (0.0, 0.15)
        p.update(expr="smirk", arms="cross", blink=blink(t, 2.0, 6.9, 19.0, 24.2))
        if t < 8.1:
            if t > 4.0:
                p.update(look=14 * min(1, (t - 4.0) / 0.4), expr="skeptical" if t < 6 else "smirk")
        elif t < 14.2:  # steps up and argues with the echo
            pos = lerp2((0.0, 0.15), (0.05, 0.95), ease(seg(t, 8.0, 8.4)))
            p.update(arms=None, **FISTS)
            p.update(expr="angry", bob=8 * abs(math.sin(t * 9)), lean=-3)
            if t < 9.2:
                p.update(la=120, le=122, ra=120, re=122, lean=-6)      # cupped hands: WHO'S THERE?!
            elif 9.2 <= t < 10.3:
                p.update(expr="shock", look=-10 * math.sin(t * 6), sweat=1)
            elif 10.3 <= t < 12.5:  # shakes a fist at the dark
                sh = math.sin((t - 10.3) * 18)
                p.update(ra=110 + 10 * sh, re=40 + 14 * sh, la=60, le=100)
            else:  # stomps
                st = abs(math.sin((t - 12.5) * 10))
                p.update(bob=-24 * st if t < 13.4 else 0, sweat=2, ra=60 + 70 * seg(t, 12.5, 12.7), re=-10)
        elif t < 21.5:  # listens to Theo, fists slowly drop
            k = ease(seg(t, 14.2, 15.0))
            p.update(arms=None, la=lerp(60, 10, k), le=lerp(100, 6, k), ra=lerp(60, 10, k), re=lerp(100, 6, k),
                     expr="skeptical", look=-16, looky=2)
            pos = (0.05, 0.95)
            if 16.0 <= t < 19.8:
                face = (-1.0, 0.0)
            if t >= 19.8:
                p.update(ra=150, re=-40, expr="neutral", look=-18)            # scratches his head
        else:
            pos = (0.05, 0.95)
            p.update(arms="cross", expr="smirk", look=14)
            if t > 25.6:  # slooow turn to Jax: unimpressed
                u = ease(seg(t, 25.6, 26.8))
                p.update(expr="deadpan", look=lerp(0, 20, u), looky=2 * u, tilt=6 * u)
        return pos, face, p, ex

    # theo: carries the lantern
    pos = (1.0, -0.05)
    p.update(expr="skeptical", hold_lantern=True, la=14, le=-30, ra=10, blink=blink(t, 1.6, 8.8, 13.2, 22.4))
    ex["lantern"] = True
    if t < 8.1:
        if t > 4.0:
            p.update(look=16 * min(1, (t - 4.0) / 0.4))
    elif t < 14.2:
        p.update(expr="deadpan" if t > 11 else "skeptical", look=16, looky=2)
        if t > 12.6:
            p.update(ra=150, re=-160)          # facepalm-ish: hand to forehead
    elif t < 16.0:  # explains to the camera
        face = TUNNEL
        p.update(expr="smile", ra=lerp(10, 110, ease(seg(t, 14.3, 14.6))), re=-20, look=0, tilt=-3)
    elif t < 19.8:
        face = (-1.0, 0.0)
        p.update(expr="smile", ra=110, re=-20)
    elif t < 21.5:
        face = TUNNEL
        p.update(expr="smirk", ra=lerp(10, 135, ease(seg(t, 19.9, 20.2))), re=-30, tilt=-4)
    else:
        p.update(expr="neutral", look=14)
        if t > 25.6:
            u = ease(seg(t, 25.9, 27.0))
            p.update(expr="deadpan", look=lerp(0, 22, u), looky=3 * u, tilt=5 * u)
    return pos, face, p, ex


# ------------------------------------------------------------------ extra 2D bits
def hand(p, sgn):
    a, e = p.get("la" if sgn < 0 else "ra", 8), p.get("le" if sgn < 0 else "re", 6)
    d1, d2 = adir(a, sgn), adir(a + e, sgn)
    ex, ey = sgn * 50 + 72 * d1[0], -304 + 72 * d1[1]
    return ex + 68 * d2[0], ey + 68 * d2[1]


def lantern_pos(p):
    hx, hy = hand(p, -1)
    return hx, hy + 70            # glass centre hangs below the hand


def draw_lantern(c, p, t):
    hx, hy = hand(p, -1)
    sw = math.sin(t * 3.0) * 0.12
    c.save()
    c.translate(hx, hy)
    c.rotate(sw)
    c.move_to(0, 0)
    c.line_to(0, 22)
    c.set_source_rgb(*INK)
    c.set_line_width(5)
    c.stroke()
    c.arc(0, 18, 14, math.pi, 2 * math.pi)
    c.set_line_width(5)
    c.stroke()
    gl = cairo.RadialGradient(0, 70, 4, 0, 70, 70)
    gl.add_color_stop_rgba(0, 1, 0.85, 0.45, 0.55)
    gl.add_color_stop_rgba(1, 1, 0.7, 0.3, 0)
    c.set_source(gl)
    c.arc(0, 70, 70, 0, 2 * math.pi)
    c.fill()
    tb.rrect(c, -20, 22, 40, 14, 4)
    tb.fs(c, rgb("#5a4632"), 4)
    tb.rrect(c, -16, 36, 32, 56, 8)
    tb.fs(c, rgb("#ffd98a"), 5)
    c.arc(0, 66, 9, 0, 2 * math.pi)
    c.set_source_rgb(1, 0.97, 0.85)
    c.fill()
    tb.rrect(c, -22, 90, 44, 12, 4)
    tb.fs(c, rgb("#5a4632"), 4)
    c.restore()


def draw_q(c, k, t):
    """Bobbing '?' over Jax's head."""
    if k <= 0:
        return
    c.save()
    c.translate(118, -570 + 8 * math.sin(t * 6))
    s = max(0.01, tb.back_out(k, 2.5))
    c.scale(s, s)
    tb.outlined_text(c, "?", 0, 0, 100, rgb("#ffd23a"), INK, 12)
    c.restore()


def draw(c, who, t, back=False):
    _, _, p, ex = state(who, t)
    p = dict(p)
    p.pop("hold_lantern", None)
    if back:
        p["back"] = True
        p["talk"] = 0
    tb.draw_bro(c, who, p)
    c.save()
    c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    c.rotate(math.radians(p.get("lean", 0)))
    if ex.get("lantern"):
        draw_lantern(c, p, t)
    if ex.get("q") and not back:
        draw_q(c, ex["q"], t)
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
        row = Image.new("RGBA", (3 * 260, 350), (60, 60, 75, 255))
        for i, who in enumerate(WHO):
            row.alpha_composite(sprite(who, t, 0.5), (i * 260, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (4 * 780, ((len(tiles) + 3) // 4) * 350))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 4) * 780, (i // 4) * 350))
    sheet.save(sys.argv[2], quality=85)
