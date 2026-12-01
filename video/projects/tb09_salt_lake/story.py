"""TaleBros #9 "The lake that made everyone float": timeline, lake state (water ripples, the egg experiment) and the
2D performance of the bros.

Shared by scene.py (Blender: card positions/heights, sprites for shadows/reflections/refraction, 3D state) and
film.py (crisp vector bros, props, bubbles, overlays, mix). The bros wade in from the salt beach (+Y) and float in
the shallow swim area facing -Y (toward the cameras): Theo (left), Rex (middle), Jax (right). While floating the
cards sit low so the water line crosses at WL card units above the card origin; the legs are hidden (under water)
and the shoe soles pop out in front ("floating chair").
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
import lake as K  # noqa: E402

FPS = 30
PX_PER_M = 280.0
CARD_L, CARD_R, CARD_T, CARD_B = -300, 300, -700, 40
WHO = ("theo", "rex", "jax")
WL = 150                                   # water line height on a floating bro (card units above the origin)
FLOAT_Z = -WL / PX_PER_M                   # card origin height while floating

# ------------------------------------------------------------------ timeline (s)
START = {"n1": 0.1, "jax1": 5.45, "rex1": 7.75, "theo1": 11.85, "jax2": 18.85, "rex2": 20.65, "n2": 22.5}
SPEAKER = {"jax1": "jax", "rex1": "rex", "theo1": "theo", "jax2": "jax", "rex2": "rex"}
T_POP = {"jax": 3.25, "rex": 7.45, "theo": 9.4}        # each bro pops up into floating
T_EGG = 14.05                                           # both eggs dropped into the tanks
T_SINK = 15.0                                           # the plain-water egg reaches the bottom
T_CROWN = 18.7                                          # Jax: floats like royalty (music drop)
T_SPIN = (24.65, 25.35)                                 # final reaction: Jax spins like an office chair
T_FREEZE = 25.5
T_DROP = T_CROWN
F_END = int(round(T_FREEZE * FPS)) - 1

SHOTS = [(0.0, "C1"), (2.0, "C2"), (5.3, "C3"), (6.85, "C4"), (9.95, "C5"), (11.75, "C6"), (13.85, "C7"),
         (18.35, "C8"), (20.5, "C9"), (22.3, "C10")]

POS = {"theo": (-0.95, 0.35), "rex": (0.0, 0.2), "jax": (0.95, 0.1)}         # where each stops and floats
WALK = {"theo": (3.7, 0.15, 3.9), "rex": (3.4, 0.0, 3.5), "jax": (2.9, 0.0, 2.85)}   # start y, t0, t1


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


def blink(t, *times):
    return any(0 <= t - x < 0.12 for x in times)


def ground(x, y):
    return K.bed(y)


# ------------------------------------------------------------------ lake state (shared with scene.py)
def egg_z(kind, t):
    top = K.TANK_Z + K.WATER_IN
    if t < T_EGG:
        return K.TABLE_Z + 0.75                         # above the frame, waiting
    u = t - T_EGG
    z0 = K.TABLE_Z + 0.5
    fall = z0 - 4.9 * u * u
    if fall > top:
        return fall
    t_hit = math.sqrt((z0 - top) / 4.9)
    v = u - t_hit
    if kind == "plain":                                 # sinks to the bottom, slowing in the water
        bottom = K.TANK_Z + K.EGG[1]
        return max(bottom, top - (top - bottom) * (1 - math.exp(-v * 3.2)) * 1.04)
    # salty: plunges a little, bobs back up and floats with its top just out of the water
    rest = top - K.EGG[1] * 0.55
    return rest - 0.07 * math.exp(-v * 3.0) * math.cos(v * 7.0)


def lake_state(t):
    return dict(t=t, egg_plain=egg_z("plain", t), egg_salty=egg_z("salty", t),
                egg_rot_plain=min(1.3, max(0.0, t - T_EGG - 0.4) * 1.6), egg_rot_salty=0.25 * math.sin(t * 2))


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


# ------------------------------------------------------------------ 2D props
HANDS = {}
_BASE = {}


def _mark(c, who, x, y):
    dx, dy = c.user_to_device(x, y)
    m = cairo.Matrix(*_BASE[who])
    m.invert()
    HANDS[who] = m.transform_point(dx, dy)


def draw_paper(c, w=190, h=120):
    """Theo's newspaper, open, centred at the origin."""
    tb.poly(c, [(-w / 2, -h / 2), (w / 2, -h / 2 + 6), (w / 2 - 4, h / 2), (-w / 2 + 4, h / 2 - 5)])
    tb.fs(c, rgb("#f1ede2"), 5)
    c.move_to(0, -h / 2 + 3)
    c.line_to(0, h / 2 - 2)
    c.set_source_rgba(0, 0, 0, 0.35)
    c.set_line_width(3)
    c.stroke()
    tb.outlined_text(c, "DAILY FLOAT", -w / 4, -h / 2 + 22, 20, INK, INK, 0)
    tb.rrect(c, w / 4 - 30, -h / 2 + 12, 60, 40, 3)
    c.set_source_rgb(*rgb("#7fb6d6"))
    c.fill()
    for k in range(4):
        for side in (-1, 1):
            x0 = -w / 2 + 14 if side < 0 else 14
            y = -h / 2 + 44 + k * 16 if side < 0 else -h / 2 + 62 + k * 14
            c.move_to(x0, y)
            c.line_to(x0 + w / 2 - 30, y)
            c.set_source_rgba(0.2, 0.2, 0.2, 0.6)
            c.set_line_width(4)
            c.stroke()


def prop_paper(who, dx=-32, dy=-30, ang=0.0):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx + dx, hy + dy)
        c.rotate(math.radians(ang))
        draw_paper(c)
        c.restore()
    return f


def draw_crown(c, s=1.0):
    c.save()
    c.scale(s, s)
    pts = [(-52, 0), (-58, -50), (-30, -22), (0, -62), (30, -22), (58, -50), (52, 0)]
    tb.poly(c, pts)
    tb.fs(c, rgb("#ffd23a"), 6)
    tb.rrect(c, -54, -12, 108, 16, 5)
    tb.fs(c, rgb("#e8a917"), 5)
    for x, y, col in ((-58, -54, "#e2412e"), (0, -66, "#2a8fe0"), (58, -54, "#5cc33a")):
        c.arc(x, y, 9, 0, 2 * math.pi)
        tb.fs(c, rgb(col), 4)
    c.restore()


# ------------------------------------------------------------------ performance
FWD = (0.0, -1.0)


def walk_pos(who, t):
    y0, t0, t1 = WALK[who]
    x, y1 = POS[who]
    u = seg(t, t0, t1)
    return (x, lerp(y0, y1, u)), 0.0 < u < 1.0


def float_z(who, t, extra=0.0):
    """Card origin height: standing on the bed, then popping up into floating (overshoot), then bobbing."""
    (x, y), _ = walk_pos(who, t)
    zs = K.bed(y)
    tp = T_POP[who]
    if t < tp:
        return zs
    u = seg(t, tp, tp + 0.4)
    z = zs + (FLOAT_Z - zs) * back_out(u, 4.0)
    bob = 0.014 * math.sin((t - tp) * 2.6 + {"rex": 0, "theo": 2.1, "jax": 4.2}[who])
    return z + bob * min(1.0, (t - tp) / 0.6) + extra


def state(who, t):
    """-> pos (x, y), facing (dx, dy), pose dict, extras (z: card height, float: recline 0..1)"""
    p = dict(expr=tb.LOOKS[who]["expr"], la=10, le=6, ra=10, re=6, talk=talk(who, t))
    ex = {}
    pos, walking = walk_pos(who, t)
    if walking:
        p["walk"] = (t - WALK[who][1]) * 9.0
    floating = t >= T_POP[who]
    if floating:
        k = ease(seg(t, T_POP[who], T_POP[who] + 0.3))
        p["legs"] = "none"
        ex["float"] = k
        p["drift"] = 0.025 * math.sin(t * 0.9 + len(who))
        pos = (pos[0] + p["drift"], pos[1])
    elif t > WALK[who][2]:
        p["legs"] = "none"            # standing in the water up to the hips: legs are under water anyway
    extra = 0.0

    if who == "jax":
        p.update(blink=blink(t, 1.4, 6.9, 12.6, 16.8, 22.0))
        if t < T_POP["jax"]:          # wades in, excited
            p.update(expr="grin", la=30, le=20, ra=30, re=20, look=0)
            if t > 2.9:
                p.update(expr="neutral", la=60, le=10, ra=60, re=10)
        elif t < 5.3:                 # POP: a floating chair
            p.update(expr="shock", la=70, le=-10, ra=70, re=-10, look=0, looky=-4)
            if t > 4.1:
                p.update(expr="grin", la=78, le=-30, ra=78, re=-30)
        elif t < 6.85:                # WHY AM I FLOATING LIKE THIS?! - flails, tries to sink, bobs back up
            osc = math.sin((t - 5.3) * 2 * math.pi * 3.2)
            p.update(expr="panic", la=110 + 40 * osc, le=-20 - 30 * osc, ra=110 - 40 * osc, re=-20 + 30 * osc,
                     sweat=2, look=0, looky=-4, tilt=4 * osc)
            push = max(0.0, math.sin((t - 5.3) * 2 * math.pi * 1.1))
            extra = -0.07 * push
        elif t < 9.95:                # watches Rex, then enjoys it
            p.update(expr="happy", la=80, le=-20, ra=80, re=-20, look=-16)
        elif t < 18.35:
            p.update(expr="grin", la=85, le=-25, ra=85, re=-25, look=-18, looky=2)
        elif t < 22.3:                # royalty: reclines, hands behind the head, crown
            k = ease(seg(t, 18.4, 18.65))
            p.update(expr="smirk", la=lerp(85, 150, k), le=lerp(-25, 48, k), ra=lerp(85, 150, k), re=lerp(-25, 48, k),
                     look=0, looky=-2)
            ex["recline"] = 0.6 * k
            if t > START["jax2"] + _DUR["jax2"] + 0.2:
                p.update(expr="smirk", look=-14)
            ex["crown"] = seg(t, T_CROWN, T_CROWN + 0.3)
        else:                         # "please don't try this in random lakes": royal wave, then the spin
            k = ease(seg(t, 22.4, 22.7))
            wave = math.sin(t * 7)
            p.update(expr="happy", la=150, le=48, ra=lerp(150, 165, k), re=lerp(48, -30 + 25 * wave, k), look=0,
                     tilt=-4 * wave * k)
            ex["recline"] = 0.6
            ex["crown"] = 1.0
            if T_SPIN[0] <= t < T_SPIN[1]:
                ph = (t - T_SPIN[0]) / (T_SPIN[1] - T_SPIN[0]) * 2     # two full spins
                fr = ph % 1.0
                if 0.25 < fr < 0.75:
                    p["back"] = True
                p["sx"] = abs(math.cos(fr * 2 * math.pi)) * 0.85 + 0.15
            if t >= T_SPIN[1]:
                p.update(expr="dizzy", ra=150, re=48, tilt=6)
        ex["z"] = float_z(who, t, extra)
        return pos, FWD, p, ex

    if who == "rex":
        p.update(expr="smirk", blink=blink(t, 2.2, 6.0, 10.9, 15.4, 19.9, 23.4))
        if t < 2.0:
            p.update(look=0, la=20, le=10, ra=20, re=10)
        elif t < T_POP["rex"] - 0.25:     # watches Jax, skeptical
            p.update(expr="skeptical", arms="cross", look=18, looky=4)
            if t > 3.3:
                p.update(expr="shock", arms=None, la=30, le=40, ra=30, re=40)
            if t > 5.5:
                p.update(expr="skeptical", arms="cross")
        elif t < T_POP["rex"]:           # leans back to try it...
            p.update(expr="skeptical", la=50, le=10, ra=50, re=10, lean=-6 * seg(t, T_POP["rex"] - 0.25, T_POP["rex"]))
        elif t < 9.95:                    # ...and pops up. Okay... this is actually amazing.
            p.update(expr="shock", la=80, le=-20, ra=80, re=-20, look=0)
            if t > START["rex1"] + 0.6:
                p.update(expr="happy", la=88, le=-30, ra=88, re=-30)
        elif t < 18.35:
            p.update(expr="smile", la=85, le=-25, ra=85, re=-25, look=-16 if t > 11.8 else 0)
        elif t < 20.5:                    # watches Jax's royal moment
            p.update(expr="skeptical", arms="cross", look=18, looky=2)
        elif t < 22.3:                    # It respects your buoyancy.
            p.update(expr="deadpan", arms="cross", look=16, tilt=3)
        else:                             # looks into the camera, deadpan
            p.update(expr="deadpan", arms="cross", look=0)
            if t > T_SPIN[0]:
                p.update(look=18)
        ex["z"] = float_z(who, t)
        return pos, FWD, p, ex

    # theo
    p.update(expr="skeptical", blink=blink(t, 1.8, 7.3, 13.1, 17.5, 21.6))
    if t < T_POP["theo"]:
        p.update(la=20, le=10, ra=20, re=10, look=12)
        if t > 3.3:
            p.update(expr="smirk", look=20, arms="cross")
    elif t < 11.75:                       # reads the newspaper while floating (unbothered)
        k = ease(seg(t, T_POP["theo"], T_POP["theo"] + 0.3))
        p.update(expr="neutral", ra=40, re=-150, la=40, le=-150, hold_r=prop_paper("theo"), looky=12 * k, look=-4)
    elif t < 13.85:                       # lowers the paper and explains
        k = ease(seg(t, 11.75, 12.05))
        p.update(expr="smile", ra=40, re=-150, hold_r=prop_paper("theo", -32, -30 + 40 * k, -8 * k),
                 la=lerp(40, 130, k), le=lerp(-150, 10, k), look=lerp(-4, 0, k), looky=lerp(12, 0, k))
    elif t < 18.35:
        p.update(expr="smile", ra=40, re=-150, hold_r=prop_paper("theo", -32, 10, -8), la=110, le=10, look=0)
    elif t < 22.3:
        p.update(expr="smirk", ra=40, re=-150, hold_r=prop_paper("theo", -32, 10, -8), look=-18)
        if t > 20.6:
            p.update(look=-20, expr="smirk")
    else:
        p.update(expr="deadpan", ra=40, re=-150, hold_r=prop_paper("theo", -32, 10, -8), look=0)
        if t > T_SPIN[0]:
            p.update(look=-20)
    ex["z"] = float_z("theo", t)
    return pos, FWD, p, ex


# ------------------------------------------------------------------ drawing
def draw_soles(c, who, k, recline=0.0):
    """The shoe soles popping out of the water in front of a floating bro."""
    L = tb.LOOKS[who]
    lift = 26 * k + 40 * recline
    for sgn in (-1, 1):
        x, y = sgn * 48, -WL - 8 - lift
        tb.ellipse(c, x, y, 26, 36, sgn * 0.18)
        tb.fs(c, L["shoe"], 5.5)
        tb.ellipse(c, x, y + 3, 18, 27, sgn * 0.18)
        c.set_source_rgb(*L["sole"])
        c.fill()
        for j in range(3):                          # tread
            c.move_to(x - 10, y - 10 + j * 10)
            c.line_to(x + 10, y - 10 + j * 10)
            c.set_source_rgba(*INK, 0.35)
            c.set_line_width(3)
            c.stroke()


def draw(c, who, t, back=False):
    _, _, p, ex = state(who, t)
    p = dict(p)
    if back or p.get("back"):
        p["back"] = True
        p["talk"] = 0
    _BASE[who] = tuple(c.get_matrix())
    HANDS.pop(who, None)
    k = ex.get("float", 0.0)
    rec = ex.get("recline", 0.0)
    c.save()
    sx = p.pop("sx", 1.0)
    if sx != 1.0:
        c.scale(sx, 1.0)
    # recline about the water line
    c.translate(0, -WL)
    c.rotate(math.radians(-(7 * k + 9 * rec)))
    c.translate(0, WL)
    tb.draw_bro(c, who, p)
    if not p.get("back") and ex.get("crown", 0) > 0:
        c.save()
        c.translate(0, -400)
        c.rotate(math.radians(p.get("tilt", 0)))
        c.translate(4, -96)
        draw_crown(c, 0.8 * back_out(min(1, ex["crown"]), 3))
        c.restore()
    c.restore()
    if k > 0 and not p.get("back"):
        draw_soles(c, who, k, rec)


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
    from PIL import Image, ImageDraw
    ts = [float(x) for x in sys.argv[1].split(",")]
    tiles = []
    for t in ts:
        row = Image.new("RGBA", (3 * 300, 370), (90, 140, 90, 255))
        ImageDraw.Draw(row).rectangle((0, int((-WL - CARD_T) * 0.5), 900, 370), fill=(60, 170, 170, 255))
        for i, who in enumerate(WHO):
            row.alpha_composite(sprite(who, t, 0.5), (i * 300, 0))
        tiles.append(row)
    sheet = Image.new("RGB", (4 * 900, ((len(tiles) + 3) // 4) * 370))
    for i, im in enumerate(tiles):
        sheet.paste(im.convert("RGB"), ((i % 4) * 900, (i // 4) * 370))
    sheet.save(sys.argv[2], quality=85)
