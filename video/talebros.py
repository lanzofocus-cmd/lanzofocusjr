"""TaleBros drawing kit (pycairo): Rex, Theo and Jax in the look of talebros/trio_reference.png,
plus money bills, speech bubbles, captions and name ribbons. Reusable for every TaleBros short.

Characters are drawn in a design space where the head radius is 80 px and the feet are at (0, 0);
`draw_bro(ctx, who, pose)` scales/places them. Pose keys (all optional):
  x, y        feet position in world px          s      scale (1 = head radius 80 px)
  lean        body rotation (deg) about the feet  tilt   head tilt (deg)
  bob         vertical offset (px, + = up)        expr   smirk|skeptical|grin|shock|happy|panic|angry|deadpan|smile
  look        pupil offset in px (- = left)       talk   0..1 mouth openness while speaking
  la, le      left arm: shoulder angle, elbow bend (deg; 0 = hanging down, 90 = out sideways, 180 = up)
  ra, re      right arm (same convention, mirrored)   arms "cross" | "pockets" overrides both arms
  walk        walk-cycle phase (radians) or None  legs   "stand" | "jump"
  hold_l/r    "bill" | "fan" | "book" | None     blink  True closes the eyes
  looky       vertical pupil offset (- = up)      sweat  number of sweat drops (panic)
  back        True draws the character from behind (no face)
  expr also accepts "dizzy" (X eyes, wobbly mouth) and "neutral" (open eyes, calm mouth)
"""
import math
import cairo

INK = (0.07, 0.06, 0.07)
FONT = "Luckiest Guy"


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


SKIN, SKIN_SH = rgb("#f6e6d3"), rgb("#e3c9ae")
PANTS, PANTS_SH = rgb("#2f2d33"), rgb("#1f1e22")

LOOKS = {
    "rex": dict(top=rgb("#d8322a"), top_sh=rgb("#a42019"), hair=rgb("#3b2417"),
                shoe=rgb("#3a2c24"), sole=rgb("#d9a46a"), expr="smirk"),
    "theo": dict(top=rgb("#d9b98c"), top_sh=rgb("#b39064"), hair=rgb("#3a2619"),
                 shoe=rgb("#4a3022"), sole=rgb("#2a1d16"), expr="skeptical"),
    "jax": dict(top=rgb("#f6bb22"), top_sh=rgb("#d4920f"), hair=rgb("#3a2518"),
                shoe=rgb("#f6bb22"), sole=rgb("#f3efe6"), expr="grin"),
}


# ---------------------------------------------------------------- helpers
def fs(ctx, fill, lw=6.0, stroke=INK):
    ctx.set_source_rgb(*fill)
    ctx.fill_preserve()
    ctx.set_source_rgb(*stroke)
    ctx.set_line_width(lw)
    ctx.stroke()


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def ellipse(ctx, x, y, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(math.radians(rot))
    ctx.scale(rx, ry)
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def poly(ctx, pts, smooth=False):
    ctx.move_to(*pts[0])
    if not smooth:
        for p in pts[1:]:
            ctx.line_to(*p)
    else:  # quadratic-ish smoothing through midpoints
        n = len(pts)
        for i in range(n):
            p1, p2 = pts[i], pts[(i + 1) % n]
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            ctx.curve_to(p1[0], p1[1], p1[0], p1[1], mx, my)
    ctx.close_path()


def limb(ctx, pts, w, col, outline=10):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for lw, c in ((w + outline, INK), (w, col)):
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.set_source_rgb(*c)
        ctx.set_line_width(lw)
        ctx.stroke()


def adir(a, sgn):
    r = math.radians(a)
    return sgn * math.sin(r), math.cos(r)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def back_out(x, k=1.70158):
    x = max(0.0, min(1.0, x)) - 1
    return x * x * ((k + 1) * x + k) + 1


# ---------------------------------------------------------------- money
_BILL = {}


def bill_surface(shade=0):
    if shade in _BILL:
        return _BILL[shade]
    W, H = 200, 100
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.scale(2, 2)
    body = [rgb("#7cc463"), rgb("#69b052"), rgb("#8fd476")][shade]
    rrect(c, 3, 3, 94, 44, 5)
    fs(c, body, 3.2, rgb("#1e3d1a"))
    rrect(c, 10, 9, 80, 32, 3)
    c.set_source_rgb(*rgb("#3f8a39"))
    c.set_line_width(2)
    c.stroke()
    c.arc(50, 25, 11.5, 0, 2 * math.pi)
    fs(c, rgb("#b4e59a"), 2, rgb("#2f6e2a"))
    c.select_font_face(FONT)
    c.set_font_size(17)
    c.set_source_rgb(*rgb("#24521f"))
    c.move_to(44.5, 32)
    c.show_text("$")
    for cx in (19, 81):
        c.arc(cx, 25, 4, 0, 2 * math.pi)
        c.set_source_rgb(*rgb("#3f8a39"))
        c.fill()
    _BILL[shade] = s
    return s


def draw_bill(ctx, x, y, rot=0.0, s=1.0, shade=0, flip=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s * 0.5, s * 0.5 * flip)
    ctx.set_source_surface(bill_surface(shade), -100, -50)
    ctx.paint()
    ctx.restore()


# ---------------------------------------------------------------- face
def draw_face(ctx, who, expr, look=0.0, talk=0.0, blink=False, looky=0.0):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ex, ey = 28, 2 + looky
    lx = look
    # eyebrows
    brows = {
        "smirk": ((-46, -30, -14, -24), (14, -24, 46, -32)),
        "skeptical": ((-46, -28, -14, -26), (14, -34, 46, -40)),
        "grin": ((-46, -30, -14, -28), (14, -38, 46, -42)),
        "shock": ((-46, -44, -14, -50), (14, -50, 46, -44)),
        "happy": ((-46, -36, -14, -40), (14, -40, 46, -36)),
        "panic": ((-46, -34, -14, -46), (14, -46, 46, -34)),
        "angry": ((-46, -38, -12, -22), (12, -22, 46, -38)),
        "deadpan": ((-46, -26, -14, -26), (14, -26, 46, -26)),
        "smile": ((-46, -32, -14, -34), (14, -34, 46, -32)),
        "dizzy": ((-46, -40, -14, -34), (14, -34, 46, -40)),
        "neutral": ((-46, -32, -14, -32), (14, -32, 46, -32)),
    }[expr]
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(9)
    for x1, y1, x2, y2 in brows:
        ctx.move_to(x1, y1)
        ctx.line_to(x2, y2)
        ctx.stroke()
    # eyes
    for sx in (-1, 1):
        cx = sx * ex + lx
        if expr == "dizzy":
            ctx.set_line_width(6)
            for d in (-1, 1):
                ctx.move_to(cx - 10, ey - 10 * d)
                ctx.line_to(cx + 10, ey + 10 * d)
                ctx.stroke()
        elif blink or expr == "happy":
            ctx.set_line_width(6)
            if expr == "happy":
                ctx.arc(cx, ey + 6, 10, math.pi * 1.1, math.pi * 1.9)
            else:
                ctx.move_to(cx - 10, ey + 2)
                ctx.line_to(cx + 10, ey + 2)
            ctx.stroke()
        elif expr in ("shock", "panic"):
            ctx.arc(cx - lx * 0.4, ey, 15, 0, 2 * math.pi)
            fs(ctx, (1, 1, 1), 4.5)
            ctx.arc(cx, ey + 1, 5, 0, 2 * math.pi)
            ctx.set_source_rgb(*INK)
            ctx.fill()
        else:
            ellipse(ctx, cx, ey, 7.5, 11.5)
            ctx.set_source_rgb(*INK)
            ctx.fill()
            lid = {"smirk": -3, "skeptical": 0, "deadpan": 1, "angry": -2}.get(expr)
            if lid is not None:  # half-closed lid: cover the top of the eye
                ctx.rectangle(cx - 12, ey - 16, 24, 16 + lid)
                ctx.set_source_rgb(*SKIN)
                ctx.fill()
                ctx.set_source_rgb(*INK)
                ctx.set_line_width(4.5)
                ctx.move_to(cx - 11, ey + lid)
                ctx.line_to(cx + 11, ey + lid)
                ctx.stroke()
    # mouth
    my = 42
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(5.5)
    if talk > 0.08 and expr not in ("grin", "happy", "shock", "panic"):
        ellipse(ctx, 2, my, 11 + 4 * talk, 4 + 13 * talk)
        fs(ctx, rgb("#5a1a1a"), 5)
        return
    if expr == "smirk":
        ctx.move_to(-14, my - 2)
        ctx.curve_to(-4, my + 6, 10, my + 4, 18, my - 6)
        ctx.stroke()
    elif expr == "skeptical":
        ctx.move_to(-10, my + 2)
        ctx.curve_to(-3, my - 3, 5, my - 3, 12, my + 1)
        ctx.stroke()
    elif expr in ("grin", "happy"):
        o = 1.0 + 0.5 * talk
        ctx.move_to(-26, my - 8)
        ctx.curve_to(-20, my + 22 * o, 20, my + 22 * o, 28, my - 10)
        ctx.close_path()
        fs(ctx, rgb("#5a1a1a") if expr == "happy" else (1, 1, 1), 5)
        if expr == "grin":
            ctx.set_line_width(3)
            for tx in (-10, 3, 15):
                ctx.move_to(tx, my - 6)
                ctx.line_to(tx, my + 8)
                ctx.stroke()
        else:
            ellipse(ctx, 2, my + 10, 10, 5)
            ctx.set_source_rgb(*rgb("#e0605a"))
            ctx.fill()
    elif expr == "shock":
        ellipse(ctx, 2, my + 4, 11 + 3 * talk, 15 + 6 * talk)
        fs(ctx, rgb("#5a1a1a"), 5)
    elif expr == "panic":
        h = 10 + 10 * talk
        ctx.move_to(-22, my)
        for i in range(1, 9):
            ctx.line_to(-22 + i * 5.5, my - 4 if i % 2 else my + 3)
        ctx.line_to(22, my + h)
        ctx.line_to(-22, my + h)
        ctx.close_path()
        fs(ctx, rgb("#5a1a1a"), 4.5)
    elif expr == "angry":
        rrect(ctx, -20, my - 6, 40, 16 + 10 * talk, 5)
        fs(ctx, (1, 1, 1), 4.5)
        ctx.move_to(-20, my + 2 + 5 * talk)
        ctx.line_to(20, my + 2 + 5 * talk)
        ctx.set_line_width(3)
        ctx.stroke()
    elif expr == "dizzy":
        ctx.move_to(-18, my)
        for i in range(1, 7):
            ctx.line_to(-18 + i * 6, my + (5 if i % 2 else -5))
        ctx.stroke()
    elif expr == "neutral":
        ctx.move_to(-10, my)
        ctx.curve_to(-4, my + 3, 4, my + 3, 10, my)
        ctx.stroke()
    elif expr == "deadpan":
        ctx.move_to(-12, my)
        ctx.line_to(12, my)
        ctx.stroke()
    else:  # smile
        ctx.move_to(-16, my - 2)
        ctx.curve_to(-6, my + 10, 8, my + 10, 18, my - 3)
        ctx.stroke()


# ---------------------------------------------------------------- heads
def head_back(ctx, who, L):
    if who == "jax":  # backward cap brim sticks out behind the head (viewer's left)
        ellipse(ctx, -78, -84, 48, 19, -32)
        fs(ctx, L["top"], 6)
        ellipse(ctx, -80, -83, 30, 9, -32)
        ctx.set_source_rgb(*L["top_sh"])
        ctx.fill()


def head_front(ctx, who, L, p):
    if who == "rex":
        spikes = [(-84, 2), (-98, -36), (-80, -46), (-104, -84), (-64, -80), (-76, -126), (-34, -98),
                  (-14, -146), (10, -102), (42, -138), (46, -96), (90, -112), (72, -64), (102, -52),
                  (84, -18), (84, 2), (60, -32), (-60, -32)]
        poly(ctx, spikes)
        fs(ctx, L["hair"], 6)
        # headband across the forehead, clipped to a slightly enlarged head
        ctx.save()
        ctx.arc(0, 0, 85, 0, 2 * math.pi)
        ctx.clip()
        ctx.move_to(-95, -40)
        ctx.curve_to(-40, -58, 40, -58, 95, -40)
        ctx.line_to(95, -12)
        ctx.curve_to(40, -30, -40, -30, -95, -12)
        ctx.close_path()
        fs(ctx, rgb("#d8322a"), 5)
        ctx.move_to(-80, -30)
        ctx.curve_to(-30, -44, 30, -44, 80, -30)
        ctx.set_source_rgb(*rgb("#a42019"))
        ctx.set_line_width(3)
        ctx.stroke()
        ctx.restore()
        # knot tails on his right side
        poly(ctx, [(78, -34), (112, -44), (106, -22)])
        fs(ctx, rgb("#d8322a"), 4.5)
        # goggles resting on top
        ctx.move_to(-70, -74)
        ctx.curve_to(-30, -92, 30, -92, 70, -74)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(13)
        ctx.stroke()
        for gx in (-27, 27):
            ctx.arc(gx, -84, 25, 0, 2 * math.pi)
            fs(ctx, rgb("#5f6066"), 5.5)
            ctx.arc(gx, -84, 15, 0, 2 * math.pi)
            fs(ctx, rgb("#262b33"), 3)
            ellipse(ctx, gx - 5, -90, 5, 3.5, -30)
            ctx.set_source_rgb(0.85, 0.9, 0.95)
            ctx.fill()
        rrect(ctx, -8, -90, 16, 10, 3)
        fs(ctx, rgb("#5f6066"), 3.5)
    elif who == "theo":
        hair = [(-86, 18), (-104, -16), (-92, -44), (-112, -72), (-76, -92), (-84, -126), (-40, -108),
                (-22, -144), (8, -114), (40, -140), (48, -102), (90, -118), (78, -76), (108, -60),
                (90, -30), (104, 2), (84, 20), (76, -42), (58, -58), (46, -46), (28, -64), (10, -48),
                (-6, -66), (-26, -48), (-42, -66), (-60, -48), (-74, -36), (-78, 14)]
        poly(ctx, hair)
        fs(ctx, L["hair"], 6)
        ctx.set_source_rgb(*rgb("#5a3d2a"))
        ctx.set_line_width(3)
        for a, b in (((-50, -95), (-30, -70)), ((20, -100), (30, -72)), ((-80, -55), (-62, -40))):
            ctx.move_to(*a)
            ctx.line_to(*b)
            ctx.stroke()
        # pencil tucked into the hair
        ctx.save()
        ctx.translate(58, -96)
        ctx.rotate(math.radians(-38))
        rrect(ctx, -10, -40, 20, 62, 3)
        fs(ctx, rgb("#f6c42a"), 4.5)
        rrect(ctx, -10, -50, 20, 14, 4)
        fs(ctx, rgb("#ee8c96"), 4)
        poly(ctx, [(-10, 22), (10, 22), (0, 40)])
        fs(ctx, rgb("#f2d6ae"), 4)
        ctx.restore()
    elif who == "jax":
        for sx in (-1, 1):
            poly(ctx, [(sx * 84, 6), (sx * 96, -18), (sx * 82, -26), (sx * 92, -46), (sx * 60, -40)])
            fs(ctx, L["hair"], 5)
        ctx.move_to(-88, -40)
        ctx.curve_to(-86, -124, 86, -124, 88, -40)
        ctx.curve_to(40, -54, -40, -54, -88, -40)
        ctx.close_path()
        fs(ctx, L["top"], 6)
        ctx.move_to(30, -96)
        ctx.curve_to(60, -88, 76, -66, 80, -48)
        ctx.set_source_rgb(*L["top_sh"])
        ctx.set_line_width(10)
        ctx.stroke()
        # snapback opening at the front + strap
        ctx.arc(0, -47, 20, math.pi, 2 * math.pi)
        ctx.close_path()
        fs(ctx, L["hair"], 4.5)
        rrect(ctx, -22, -53, 44, 8, 3)
        fs(ctx, rgb("#3b3b40"), 3)
        ellipse(ctx, 0, -107, 9, 5)
        fs(ctx, L["top"], 4)
        # cheek bandage
        ctx.save()
        ctx.translate(-44, 30)
        ctx.rotate(math.radians(-24))
        rrect(ctx, -20, -9, 40, 18, 6)
        fs(ctx, rgb("#e9c29c"), 3.5)
        ctx.set_source_rgb(*rgb("#b98a62"))
        for dx in (-4, 4):
            for dy in (-3, 3):
                ctx.arc(dx, dy, 1.6, 0, 2 * math.pi)
                ctx.fill()
        ctx.restore()


# ---------------------------------------------------------------- body
def draw_hand(ctx, x, y, kind=None, ang=0.0):
    if kind == "thumb":
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(ang)
        rrect(ctx, -18, -14, 36, 30, 10)
        fs(ctx, SKIN, 5)
        rrect(ctx, -9, -44, 15, 36, 7)
        fs(ctx, SKIN, 5)
        ctx.restore()
        return
    ctx.arc(x, y, 15, 0, 2 * math.pi)
    fs(ctx, SKIN, 5)


def draw_arm(ctx, L, who, sgn, a, e, hold=None, front=True):
    sx, sy = sgn * 50, -304
    d1 = adir(a, sgn)
    ex_, ey_ = sx + 72 * d1[0], sy + 72 * d1[1]
    d2 = adir(a + e, sgn)
    hx, hy = ex_ + 68 * d2[0], ey_ + 68 * d2[1]
    limb(ctx, [(sx, sy), (ex_, ey_), (hx - 6 * d2[0], hy - 6 * d2[1])], 30, L["top"])
    if who == "rex":  # white track stripe down the sleeve
        ox, oy = -d1[1] * sgn * 8, d1[0] * sgn * 8
        ctx.set_source_rgb(1, 1, 1)
        ctx.set_line_width(5)
        ctx.move_to(sx + ox * 0.5, sy + 10)
        ctx.line_to(ex_ + ox, ey_ + oy)
        ctx.line_to(hx - 16 * d2[0] + ox, hy - 16 * d2[1] + oy)
        ctx.stroke()
    # cuff
    limb(ctx, [(hx - 16 * d2[0], hy - 16 * d2[1]), (hx - 10 * d2[0], hy - 10 * d2[1])], 32,
         L["top_sh"], 8)
    if callable(hold):   # episode-specific prop: hold(ctx, hand_x, hand_y, forearm_dir)
        hold(ctx, hx, hy, d2)
    elif hold == "bill":
        draw_bill(ctx, hx + 18 * d2[0], hy + 14 * d2[1], math.atan2(d2[1], d2[0]) + 0.3, 0.9)
    elif hold == "fan":
        for i, r in enumerate((-0.5, -0.15, 0.2, 0.55)):
            draw_bill(ctx, hx + 6 * math.cos(r - 1.2), hy - 22, r - 1.57 + 1.2, 0.85, i % 3)
    elif hold == "pencil":
        ctx.save()
        ctx.translate(hx + 6 * d2[0], hy + 6 * d2[1])
        ctx.rotate(math.atan2(d2[1], d2[0]) - math.pi / 2)
        rrect(ctx, -7, 0, 14, 54, 3)
        fs(ctx, rgb("#f6c42a"), 4)
        poly(ctx, [(-7, 54), (7, 54), (0, 70)])
        fs(ctx, rgb("#f2d6ae"), 3.5)
        ctx.restore()
    elif isinstance(hold, tuple) and hold[0] == "slice":  # ("slice", size 0..1)
        if hold[1] > 0.02:
            draw_slice(ctx, hx + 10 * d2[0], hy + 10 * d2[1] - 20, hold[1] * 0.75, -0.5)
    elif hold == "book":
        ctx.save()
        ctx.translate(hx, hy - 14)
        ctx.rotate(-0.15 * sgn)
        rrect(ctx, -40, -50, 80, 96, 6)
        fs(ctx, rgb("#6b3f26"), 5)
        ctx.move_to(0, -48)
        ctx.line_to(0, 44)
        ctx.set_line_width(3)
        ctx.stroke()
        ctx.arc(20, -2, 11, 0, 2 * math.pi)
        fs(ctx, rgb("#a8774e"), 3)
        ctx.restore()
    draw_hand(ctx, hx, hy, "thumb" if hold == "thumb" else None)
    return hx, hy


def draw_bro(ctx, who, p):
    L = LOOKS[who]
    s = p.get("s", 1.0)
    ctx.save()
    ctx.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    ctx.rotate(math.radians(p.get("lean", 0)))
    ctx.scale(s, s)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    expr = p.get("expr", L["expr"])

    # backpack peeking out behind the torso (Rex, Jax)
    if who in ("rex", "jax"):
        rrect(ctx, -70, -300, 140, 120, 26)
        fs(ctx, rgb("#2b2a2f"), 6)

    # legs + shoes
    walk = p.get("walk")
    legs = p.get("legs", "stand")
    for sgn in ((-1, 1) if legs != "none" else ()):   # "none": hidden (e.g. under water)
        hipx, hipy = sgn * 22, -182
        if legs == "kneel":   # front view, left knee down, right foot planted; caller lowers the body (y=+75)
            if sgn < 0:
                pts, (fx, fy) = [(hipx, hipy), (-38, -92)], (-46, -76)
            else:
                pts, (fx, fy) = [(hipx, hipy), (54, -142), (52, -98)], (58, -76)
            limb(ctx, pts, 36, PANTS)
            ellipse(ctx, fx, fy - 14, 34 if sgn > 0 else 26, 18 if sgn > 0 else 14)
            fs(ctx, L["shoe"], 5.5)
            continue
        if walk is not None:
            sw = math.sin(walk + (0 if sgn < 0 else math.pi))
            fx, fy = sgn * 24 + 34 * sw, -max(0.0, -math.cos(walk + (0 if sgn < 0 else math.pi))) * 22
        elif legs == "jump":
            fx, fy = sgn * 44, -26
        else:
            fx, fy = sgn * 27, 0
        ax, ay = fx, fy - 24
        limb(ctx, [(hipx, hipy), (ax, ay)], 36, PANTS)
        rrect(ctx, hipx + (2 if sgn > 0 else -20), -130, 18, 22, 3)  # cargo pocket
        fs(ctx, PANTS_SH, 3)
        ellipse(ctx, fx + sgn * 8, fy - 14, 34, 18)
        fs(ctx, L["shoe"], 5.5)
        ctx.move_to(fx + sgn * 8 - 32, fy - 6)
        ctx.line_to(fx + sgn * 8 + 32, fy - 6)
        ctx.set_source_rgb(*L["sole"])
        ctx.set_line_width(6)
        ctx.stroke()

    # torso
    coat = who == "theo"
    bottom = -100 if coat else -176
    if who in ("rex", "jax"):  # hood behind the neck
        ellipse(ctx, 0, -326, 62, 24)
        fs(ctx, L["top_sh"], 5.5)
    ctx.move_to(-28, -334)
    ctx.curve_to(-50, -330, -60, -316, -60, -296)
    ctx.line_to(-56 - (14 if coat else 0), bottom)
    ctx.curve_to(-30, bottom + 8, 30, bottom + 8, 56 + (14 if coat else 0), bottom)
    ctx.line_to(60, -296)
    ctx.curve_to(60, -316, 50, -330, 28, -334)
    ctx.close_path()
    path = ctx.copy_path()
    fs(ctx, L["top"], 6)
    ctx.save()
    ctx.append_path(path)
    ctx.clip()
    ctx.rectangle(26, -340, 60, 260)
    ctx.set_source_rgb(*L["top_sh"])
    ctx.fill()
    ctx.restore()
    ctx.append_path(path)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(6)
    ctx.stroke()
    if who == "rex":
        ctx.move_to(0, -330)
        ctx.line_to(0, bottom + 4)
        ctx.set_line_width(4)
        ctx.stroke()
        rrect(ctx, -58, bottom - 16, 116, 16, 6)
        fs(ctx, L["top_sh"], 4)
    elif who == "jax":
        rrect(ctx, -40, -240, 80, 44, 10)
        fs(ctx, L["top_sh"], 4)
        for dx in (-12, 12):
            ctx.move_to(dx, -322)
            ctx.line_to(dx - 2, -276)
            ctx.set_line_width(4)
            ctx.stroke()
        rrect(ctx, -58, bottom - 16, 116, 16, 6)
        fs(ctx, L["top_sh"], 4)
    else:  # Theo: dark sweater in the coat opening, satchel strap
        poly(ctx, [(-20, -330), (20, -330), (8, -200), (-8, -200)])
        fs(ctx, rgb("#3a3036"), 4)
        ctx.move_to(0, -200)
        ctx.line_to(0, bottom + 6)
        ctx.set_line_width(4)
        ctx.stroke()
        limb(ctx, [(-48, -318), (40, -170)], 10, rgb("#6b4128"), 7)

    # neck pieces
    if who == "rex":  # backpack straps
        for sgn in (-1, 1):
            limb(ctx, [(sgn * 36, -326), (sgn * 40, -236)], 10, rgb("#2b2a2f"), 6)
    if who == "theo":  # scarf
        rrect(ctx, -50, -348, 100, 34, 14)
        fs(ctx, rgb("#3d2b25"), 5)
        limb(ctx, [(18, -320), (30, -262)], 24, rgb("#3d2b25"), 9)

    # arms
    arms = p.get("arms")
    hands = {}
    if arms == "cross":
        for sgn in (-1, 1):
            limb(ctx, [(sgn * 50, -304), (sgn * 58, -246)], 30, L["top"])
        limb(ctx, [(-58, -246), (34, -262)], 30, L["top"])
        limb(ctx, [(58, -252), (-34, -268)], 30, L["top_sh"])
        if who == "rex":
            ctx.set_source_rgb(1, 1, 1)
            ctx.set_line_width(5)
            ctx.move_to(-50, -238)
            ctx.line_to(30, -252)
            ctx.stroke()
        draw_hand(ctx, 40, -262)
        draw_hand(ctx, -40, -270)
    elif arms == "pockets":
        for sgn in (-1, 1):
            limb(ctx, [(sgn * 50, -304), (sgn * 66, -246), (sgn * 30, -218)], 30, L["top"])
    else:
        for sgn, ka, ke, kh in ((-1, "la", "le", "hold_l"), (1, "ra", "re", "hold_r")):
            hands[sgn] = draw_arm(ctx, L, who, sgn, p.get(ka, 8), p.get(ke, 6), p.get(kh))

    if who == "jax":  # headphones around the neck
        ctx.move_to(-52, -312)
        ctx.curve_to(-40, -288, 40, -288, 52, -312)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(12)
        ctx.stroke()
        for sgn in (-1, 1):
            ellipse(ctx, sgn * 54, -322, 22, 26)
            fs(ctx, rgb("#222226"), 5)
            ellipse(ctx, sgn * 54, -322, 12, 15)
            ctx.set_source_rgb(*rgb("#3a3a40"))
            ctx.fill()
        poly(ctx, [(56, -338), (46, -320), (55, -320), (50, -305), (64, -326), (55, -326), (60, -338)])
        ctx.set_source_rgb(*rgb("#f6c42a"))
        ctx.fill()

    # head
    ctx.save()
    ctx.translate(0, -400)
    ctx.rotate(math.radians(p.get("tilt", 0)))
    if p.get("back"):
        draw_head_from_behind(ctx, who, L)
        ctx.restore()
        ctx.restore()
        return hands
    head_back(ctx, who, L)
    ctx.arc(0, 0, 80, 0, 2 * math.pi)
    fs(ctx, SKIN, 7)
    ctx.save()
    ctx.arc(0, 0, 76.5, 0, 2 * math.pi)
    ctx.clip()
    ctx.arc(34, 30, 70, 0, 2 * math.pi)
    ctx.arc_negative(14, 6, 74, 2 * math.pi, 0)
    ctx.set_source_rgba(*SKIN_SH, 0.65)
    ctx.fill()
    ctx.restore()
    draw_face(ctx, who, expr, p.get("look", 0), p.get("talk", 0), p.get("blink", False), p.get("looky", 0))
    if who == "theo":  # round glasses on top of the eyes
        ctx.set_source_rgb(*INK)
        for gx in (-28, 28):
            ctx.arc(gx + p.get("look", 0) * 0.3, 2, 21, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.12)
            ctx.fill_preserve()
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(5)
            ctx.stroke()
        ctx.move_to(-8, 0)
        ctx.curve_to(-4, -5, 4, -5, 8, 0)
        ctx.stroke()
        for sgn in (-1, 1):
            ctx.move_to(sgn * 49, -2)
            ctx.line_to(sgn * 78, -8)
            ctx.stroke()
    head_front(ctx, who, L, p)
    if p.get("puff"):  # cheeks stuffed with food
        for sgn in (-1, 1):
            ctx.arc(sgn * 64, 34, 30 * p["puff"], 0, 2 * math.pi)
            fs(ctx, SKIN, 6)
            ctx.arc(sgn * 64, 34, 14 * p["puff"], 0, 2 * math.pi)
            ctx.set_source_rgba(0.95, 0.5, 0.45, 0.35)
            ctx.fill()
    for i in range(p.get("sweat", 0)):  # panic sweat drops
        sx, sy = (96, -40 + i * 46) if i % 2 == 0 else (-98, -30 + i * 40)
        ctx.move_to(sx, sy - 22)
        ctx.curve_to(sx + 14, sy - 2, sx + 12, sy + 12, sx, sy + 12)
        ctx.curve_to(sx - 12, sy + 12, sx - 14, sy - 2, sx, sy - 22)
        fs(ctx, rgb("#8fd3ff"), 4)
    ctx.restore()
    ctx.restore()
    return hands


def draw_head_from_behind(ctx, who, L):
    """Back of the head: hair (or cap) instead of a face."""
    ctx.arc(0, 0, 80, 0, 2 * math.pi)
    fs(ctx, SKIN, 7)
    ctx.save()
    ctx.arc(0, 0, 77, 0, 2 * math.pi)
    ctx.clip()
    if who == "jax":
        ctx.rectangle(-90, -90, 180, 130)
    else:
        ctx.rectangle(-90, -90, 180, 150)
    ctx.set_source_rgb(*L["hair"])
    ctx.fill()
    ctx.restore()
    ctx.arc(0, 0, 80, 0, 2 * math.pi)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(7)
    ctx.stroke()
    if who == "rex":
        poly(ctx, [(-84, -10), (-96, -50), (-70, -60), (-80, -110), (-40, -92), (-20, -140), (8, -100),
                   (40, -132), (48, -92), (90, -104), (72, -56), (96, -40), (84, -10)])
        fs(ctx, L["hair"], 6)
        ctx.save()
        ctx.arc(0, 0, 85, 0, 2 * math.pi)
        ctx.clip()
        ctx.rectangle(-95, -46, 190, 26)
        fs(ctx, rgb("#d8322a"), 5)
        ctx.restore()
        poly(ctx, [(-10, -30), (-40, 10), (-22, 14)])
        fs(ctx, rgb("#d8322a"), 4)
        poly(ctx, [(10, -30), (36, 14), (18, 16)])
        fs(ctx, rgb("#d8322a"), 4)
        ctx.move_to(-82, -70)
        ctx.curve_to(-30, -88, 30, -88, 82, -70)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(13)
        ctx.stroke()
    elif who == "theo":
        poly(ctx, [(-86, 30), (-104, -16), (-92, -50), (-110, -76), (-70, -96), (-76, -128), (-36, -110),
                   (-16, -146), (12, -114), (44, -140), (50, -100), (92, -116), (80, -72), (108, -56),
                   (92, -20), (100, 20), (60, 52), (20, 40), (-20, 54), (-60, 44)])
        fs(ctx, L["hair"], 6)
        ctx.move_to(-78, -6)
        ctx.line_to(-50, -10)
        ctx.move_to(78, -6)
        ctx.line_to(50, -10)
        ctx.set_source_rgb(*INK)
        ctx.set_line_width(5)
        ctx.stroke()
    else:  # Jax: back of the cap, brim pointing at us
        ctx.move_to(-88, -10)
        ctx.curve_to(-86, -124, 86, -124, 88, -10)
        ctx.curve_to(40, -24, -40, -24, -88, -10)
        ctx.close_path()
        fs(ctx, L["top"], 6)
        ellipse(ctx, 0, -6, 92, 26)
        fs(ctx, L["top"], 6)
        ellipse(ctx, 0, -10, 70, 13)
        ctx.set_source_rgb(*L["top_sh"])
        ctx.fill()
        ellipse(ctx, 0, -110, 9, 5)
        fs(ctx, L["top"], 4)


def to_world(p, local):
    """Design-space point of a posed character -> world coordinates (ignores lean)."""
    s = p.get("s", 1.0)
    return p.get("x", 0) + local[0] * s, p.get("y", 0) - p.get("bob", 0) + local[1] * s


# ---------------------------------------------------------------- text / UI
def text_size(ctx, txt, size):
    ctx.select_font_face(FONT)
    ctx.set_font_size(size)
    e = ctx.text_extents(txt)
    return e.x_advance, e.height


def outlined_text(ctx, txt, x, y, size, fill=(1, 1, 1), stroke=INK, lw=10, center=True):
    ctx.select_font_face(FONT)
    ctx.set_font_size(size)
    w = ctx.text_extents(txt).x_advance
    ctx.move_to(x - (w / 2 if center else 0), y)
    ctx.text_path(txt)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(*stroke)
    ctx.set_line_width(lw)
    ctx.stroke_preserve()
    ctx.set_source_rgb(*fill)
    ctx.fill()
    return w


def wrap(ctx, words, size, maxw):
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and text_size(ctx, trial, size)[0] > maxw:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def speech_bubble(ctx, text, tx, ty, side=1, prog=1.0, size=54, maxw=520, above=230):
    """White comic bubble whose tail points at (tx, ty) (screen px). side: +1 bubble to the right."""
    if prog <= 0:
        return
    words = text.upper().split()
    lines = wrap(ctx, words, size, maxw)
    lh = size * 1.08
    bw = max(text_size(ctx, " ".join(l), size)[0] for l in lines) + 70
    bh = lh * len(lines) + 46
    cx = tx + side * (bw / 2 - 40)
    cx = max(bw / 2 + 24, min(1080 - bw / 2 - 24, cx))
    cy = ty - above - bh / 2
    sc = max(0.01, back_out(prog, 2.2))
    ctx.save()
    ctx.translate(tx, ty - 40)
    ctx.scale(sc, sc)
    ctx.translate(-tx, -(ty - 40))
    rrect(ctx, cx - bw / 2, cy - bh / 2, bw, bh, 34)
    path = ctx.copy_path()
    ctx.new_path()
    bx = max(cx - bw / 2 + 50, min(cx + bw / 2 - 50, tx))
    ctx.move_to(bx - 26, cy + bh / 2 - 6)
    ctx.line_to(tx + side * 4, ty - 44)
    ctx.line_to(bx + 26, cy + bh / 2 - 6)
    tail = ctx.copy_path()
    for lw in (14, 0):
        ctx.new_path()
        ctx.append_path(path)
        ctx.append_path(tail)
        if lw:
            ctx.set_source_rgb(*INK)
            ctx.set_line_width(lw)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke()
        else:
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill()
    ctx.set_source_rgb(*INK)
    y = cy - bh / 2 + 23 + size * 0.86
    for l in lines:
        t = " ".join(l)
        w = text_size(ctx, t, size)[0]
        ctx.move_to(cx - w / 2, y)
        ctx.show_text(t)
        y += lh
    ctx.restore()


def ribbon(ctx, text, cx, cy, col, size=96, prog=1.0, txt_col=INK):
    """Name banner with notched ends, like the reference sheet."""
    if prog <= 0:
        return
    w = text_size(ctx, text, size)[0] + 120
    h = size * 1.25
    sc = max(0.01, back_out(prog, 2.0))
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)
    ctx.rotate(math.radians(-3))
    for sgn in (-1, 1):  # back tails
        x0 = sgn * (w / 2 - 20)
        poly(ctx, [(x0, -h / 2 + 22), (x0 + sgn * 90, -h / 2 + 22), (x0 + sgn * 60, h / 2 / 2 + 22),
                   (x0 + sgn * 90, h / 2 + 22), (x0, h / 2 + 22)])
        fs(ctx, tuple(c * 0.75 for c in col), 7)
    ctx.move_to(-w / 2, -h / 2)
    ctx.curve_to(-w / 4, -h / 2 - 14, w / 4, -h / 2 + 14, w / 2, -h / 2)
    ctx.line_to(w / 2, h / 2)
    ctx.curve_to(w / 4, h / 2 + 14, -w / 4, h / 2 - 14, -w / 2, h / 2)
    ctx.close_path()
    fs(ctx, col, 8)
    ctx.select_font_face(FONT)
    ctx.set_font_size(size)
    tw = ctx.text_extents(text).x_advance
    ctx.move_to(-tw / 2, size * 0.36)
    ctx.set_source_rgb(*txt_col)
    ctx.show_text(text)
    ctx.restore()


def draw_bro_arm(ctx, who, p, sgn):
    """Redraw one arm (sgn -1 = left, +1 = right) of a posed character on top of the scene,
    e.g. reaching over a table that hides the rest of the body."""
    L = LOOKS[who]
    s = p.get("s", 1.0)
    ctx.save()
    ctx.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    ctx.rotate(math.radians(p.get("lean", 0)))
    ctx.scale(s, s)
    k = "l" if sgn < 0 else "r"
    hand = draw_arm(ctx, L, who, sgn, p.get(k + "a", 8), p.get(k + "e", 6), p.get("hold_" + k))
    ctx.restore()
    return hand


def draw_slice(ctx, x, y, s=1.0, rot=0.0, bites=0):
    """A pizza slice, tip pointing down, centred near (x, y)."""
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)
    ctx.move_to(-62, -70)
    ctx.curve_to(-20, -86, 20, -86, 62, -70)
    ctx.line_to(0, 90)
    ctx.close_path()
    fs(ctx, rgb("#f7c548"), 6)
    ctx.move_to(-64, -72)
    ctx.curve_to(-20, -92, 20, -92, 64, -72)
    ctx.set_source_rgb(*rgb("#c98a3a"))
    ctx.set_line_width(20)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    ctx.move_to(-64, -72)
    ctx.curve_to(-20, -92, 20, -92, 64, -72)
    ctx.set_source_rgb(*INK)
    ctx.set_line_width(4)
    ctx.stroke()
    for px, py, r in ((-24, -40, 14), (22, -36, 13), (0, 10, 12), (-6, 52, 8)):
        ctx.arc(px, py, r, 0, 2 * math.pi)
        fs(ctx, rgb("#d6402e"), 3.5)
    ctx.move_to(-30, -10)
    ctx.curve_to(-26, 20, -18, 30, -20, 46)
    ctx.set_source_rgba(1, 0.92, 0.6, 0.9)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.restore()
