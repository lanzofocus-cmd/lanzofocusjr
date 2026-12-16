"""YOUR BRAIN CAN INVENT MEMORIES — 9:16 Short, bespoke film.

Science (checked before writing): memory is reconstructive rather than a recording (Bartlett's tradition); the
misinformation effect (Loftus and colleagues): information given after an event can alter what people report
remembering, usually explained by source confusion / altered or less accessible traces (the mechanism is debated);
confidence is not accuracy (e.g. flashbulb memories feel more accurate than they are; Talarico & Rubin 2003).
Nothing in the visuals carries invented numbers.

All the effort goes into the hook (cold open + first line): a floating abandoned museum over an endless ocean, a
whip-zoom into its one lit window, a corridor, a rush toward the glass display, and a birthday party whose faces
start to change.
"""
import math, random
from render import (W, H, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, person, dashed_person, dashed,
                    pill, caption, font, s_follow)
import render as R
from kit import ftext

FORMAT = "9:16"
TITLE = ("YOUR BRAIN CAN", "INVENT MEMORIES")
OUTPUT = "335_Your_Brain_Can_Invent_Memories_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5            # cold open: the museum, the ocean, the impact, BEFORE any narration
SILENT_SECONDS = 1.9   # the closing statements
DROP_LINE = 14         # "And memory isn't history."
SILENCE = (11, 13)     # certainty... silence ... then the last two statements
FOLLOW_SUB = ("FOR DAILY IDEAS THAT MAKE YOU THINK", "AND BECOME 1% BETTER EVERY DAY.")
PAUSES = {i: 0.35 for i in range(15)}
PAUSES.update({0: 0.45, 2: 0.9, 4: 0.5, 10: 0.5, 12: 0.5, 13: 0.55})

GOLD = (255, 196, 84, 255)
WARM = (255, 204, 150, 255)
RED = (255, 80, 100, 255)
BLUE = (70, 130, 230, 255)
DIMW = (170, 170, 170, 255)
SOFT = (200, 200, 200, 255)
CX = W / 2


# ------------------------------------------------------------------ helpers
def tx(d, x, y, s, size=40, a=1.0, c=WHITE, anchor="mm"):
    d.text((x, y), s, font=font(size), fill=col(c, a), anchor=anchor)


def glow(d, x, y, r, c, a, layers=10):
    for i in range(layers):  # alpha grows toward the centre (pixels are overwritten, not blended)
        k = 1 - i / layers
        d.ellipse([x - r * k, y - r * k * 0.8, x + r * k, y + r * k * 0.8], fill=col(c, a * 0.2 * (i + 1) / layers))


def bar(d, x0, x1, y, h, v, a, fill=WHITE, outline=GREY):
    d.rounded_rectangle([x0, y - h / 2, x1, y + h / 2], int(h / 2), outline=col(outline, a), width=3)
    if v > 0.02:
        d.rounded_rectangle([x0 + 4, y - h / 2 + 4, x0 + 4 + (x1 - x0 - 8) * clamp(v), y + h / 2 - 4], max(2, int(h / 2) - 4), fill=col(fill, a))


def flash(d, a, c=WHITE):
    if a > 0.01:
        d.rectangle([0, 0, W, H], fill=col(c, min(0.85, a)))


# ------------------------------------------------------------------ faces + the birthday diorama
def face(d, x, hy, s, st, a=1.0):
    ink = (0, 0, 0, int(255 * a))
    lw = max(2, int(2.6 * s))
    e = 3.3 * s
    st %= 7
    if st == 0:      # smile
        for ex in (-9, 9):
            d.ellipse([x + ex * s - e, hy - 3 * s - e, x + ex * s + e, hy - 3 * s + e], fill=ink)
        d.arc([x - 11 * s, hy - 2 * s, x + 11 * s, hy + 14 * s], 20, 160, fill=ink, width=lw)
    elif st == 1:    # frown
        for ex in (-9, 9):
            d.ellipse([x + ex * s - e, hy - 3 * s - e, x + ex * s + e, hy - 3 * s + e], fill=ink)
        d.arc([x - 11 * s, hy + 8 * s, x + 11 * s, hy + 22 * s], 200, 340, fill=ink, width=lw)
    elif st == 2:    # wide-eyed, 'o' mouth
        for ex in (-9, 9):
            d.ellipse([x + ex * s - 5.5 * s, hy - 4 * s - 5.5 * s, x + ex * s + 5.5 * s, hy - 4 * s + 5.5 * s], outline=ink, width=lw)
        d.ellipse([x - 4 * s, hy + 6 * s, x + 4 * s, hy + 15 * s], outline=ink, width=lw)
    elif st == 3:    # three eyes
        for ex, ey in ((-10, -3), (10, -3), (0, -15)):
            d.ellipse([x + ex * s - e, hy + ey * s - e, x + ex * s + e, hy + ey * s + e], fill=ink)
        d.arc([x - 10 * s, hy, x + 10 * s, hy + 14 * s], 20, 160, fill=ink, width=lw)
    elif st == 4:    # eyes at different heights, crooked mouth
        d.ellipse([x - 9 * s - e, hy - 9 * s - e, x - 9 * s + e, hy - 9 * s + e], fill=ink)
        d.ellipse([x + 9 * s - 4.4 * s, hy + 1 * s - 4.4 * s, x + 9 * s + 4.4 * s, hy + 1 * s + 4.4 * s], fill=ink)
        d.line([(x - 10 * s, hy + 12 * s), (x + 10 * s, hy + 6 * s)], fill=ink, width=lw)
    elif st == 5:    # closed happy eyes, no mouth
        for ex in (-9, 9):
            d.arc([x + ex * s - 6 * s, hy - 8 * s, x + ex * s + 6 * s, hy + 3 * s], 200, 340, fill=ink, width=lw)
    else:            # blank face, big grin
        d.ellipse([x - 3 * s, hy - 4 * s, x + 3 * s, hy + 2 * s], fill=ink)
        d.arc([x - 14 * s, hy - 2 * s, x + 14 * s, hy + 18 * s], 10, 170, fill=ink, width=lw)


FIG_X = (175, 305, 500, 630)
FIG_S = (1.15, 0.8, 0.85, 1.2)


def diorama(d, cx, cy, w, t, a=1.0, faces=None, morph=0.0, extras=None, c=WHITE, case=True, flame=True, seed=0):
    """The birthday party in a glass case. morph>0 makes the faces keep changing; extras = {name: (appear, solid)}."""
    sc = w / 800.0
    x0, y0 = cx - w / 2, cy - w * 0.35

    def L(x, y):
        return (x0 + x * sc, y0 + y * sc)

    lw = max(2, int(4.5 * sc))
    if case:
        d.rounded_rectangle([x0 - 14 * sc, y0 - 14 * sc, x0 + w + 14 * sc, y0 + 574 * sc], int(24 * sc), fill=col(c, a * 0.05), outline=col(c, a), width=max(3, int(6 * sc)))
        d.line([L(40, 30), L(110, 520)], fill=col(c, a * 0.12), width=max(2, int(4 * sc)))
    # bunting
    for i in range(9):
        u = i / 8
        x, y = 60 + 680 * u, 95 + 48 * (1 - (2 * u - 1) ** 2)
        d.polygon([L(x - 20, y), L(x + 20, y), L(x, y + 44)], outline=col(c, a * 0.8), width=max(2, int(3 * sc)))
    polyline(d, [L(60 + 680 * u, 95 + 48 * (1 - (2 * u - 1) ** 2)) for u in [i / 16 for i in range(17)]], a, col(c, 0.7), lw)
    # balloons
    for bx, by in ((105, 210), (165, 175), (665, 190), (725, 235)):
        px, py = L(bx, by)
        r = 34 * sc
        d.ellipse([px - r, py - r, px + r, py + r], outline=col(c, a * 0.9), width=lw)
        d.line([(px, py + r), L(bx + 14, 400)], fill=col(c, a * 0.4), width=max(1, int(2 * sc)))
    # floor + figures
    polyline(d, [L(20, 500), L(780, 500)], a, col(c, 0.5), lw)
    for i, (fx, fs) in enumerate(zip(FIG_X, FIG_S)):
        px, py = L(fx, 340)
        s = fs * sc * 1.05
        person(d, px, py, s, a, col(c, 1.0))
        if faces is not None:
            st = faces[i]
        elif morph > 0:
            slot = int(t * 3.4 + i * 0.37 + seed)
            st = (random.Random(slot * 31 + i * 7 + seed).randint(0, 6)) if (slot % 5) else 0
            st = st if morph >= 1 else (st if random.Random(slot + i).random() < morph else 0)
        else:
            st = 0
        face(d, px, py - 100 * s, s, st, a)
    # table and cake
    polyline(d, [L(150, 340), L(650, 340), L(700, 500), L(100, 500)] + [L(150, 340)], a, c, lw)
    polyline(d, [L(250, 340), L(240, 500)], a, col(c, 0.35), max(1, int(2 * sc)))
    polyline(d, [L(550, 340), L(560, 500)], a, col(c, 0.35), max(1, int(2 * sc)))
    d.rectangle([*L(335, 292), *L(465, 340)], outline=col(c, a), width=lw)
    d.rectangle([*L(362, 252), *L(438, 292)], outline=col(c, a), width=lw)
    for i in range(5):
        cxn = 372 + i * 14
        d.line([L(cxn, 252), L(cxn, 226)], fill=col(c, a), width=max(2, int(3 * sc)))
        if flame:
            fl = 8 + 3 * math.sin(t * 11 + i * 1.7)
            fx, fy = L(cxn, 214)
            d.ellipse([fx - 3.5 * sc, fy - fl * sc, fx + 3.5 * sc, fy + 4 * sc], fill=col(GOLD, a))
    # things that were never there: they come from elsewhere, then blend in
    if extras:
        for name, (ap, so) in extras.items():
            if ap <= 0.01:
                continue
            ec = col(GOLD, a * ap) if so < 0.5 else col(c, a * ap)
            wd = max(2, int((3 + 2 * so) * sc))
            if name == "dog":
                pts = [L(40, 500), L(40, 455), L(70, 440), L(110, 442), L(130, 420), L(150, 425), L(152, 450), L(135, 460), L(135, 500)]
                (dashed(d, pts, ec, wd, 10 * sc + 4, 7 * sc + 3) if so < 0.5 else polyline(d, pts, 1, ec, wd))
                d.line([L(40, 455), L(14, 425)], fill=ec, width=wd)
            elif name == "gift":
                pts = [L(690, 500), L(690, 425), L(770, 425), L(770, 500), L(690, 500)]
                (dashed(d, pts, ec, wd, 10 * sc + 4, 7 * sc + 3) if so < 0.5 else polyline(d, pts, 1, ec, wd))
                d.line([L(730, 425), L(730, 500)], fill=ec, width=wd)
                d.line([L(690, 462), L(770, 462)], fill=ec, width=wd)
            elif name == "hats":
                for fx, fs in zip(FIG_X, FIG_S):
                    s = fs * sc * 1.05
                    px, py = L(fx, 340)
                    top = py - 126 * s
                    pts = [(px - 16 * s, top + 8 * s), (px, top - 40 * s), (px + 16 * s, top + 8 * s)]
                    (dashed(d, pts + [pts[0]], ec, wd, 8 * sc + 3, 6 * sc + 2) if so < 0.5 else polyline(d, pts + [pts[0]], 1, ec, wd))


# ------------------------------------------------------------------ the hook: floating museum, corridor, the glass
def museum_ext(d, T, a=1.0, z=1.0, fx=540, fy=650):
    def P(x, y):
        return (fx + (x - fx) * z, fy + (y - fy) * z)
    rnd = random.Random(4)
    for i in range(40):  # stars + moon
        x, y = rnd.uniform(0, W), rnd.uniform(200, 760)
        p = P(x, y)
        d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=col(WHITE, a * (0.3 + 0.3 * math.sin(T * 2 + i))))
    mx, my = P(850, 390)
    glow(d, mx, my, 130 * z, SOFT, a * 0.5, 8)
    d.ellipse([mx - 62 * z, my - 62 * z, mx + 62 * z, my + 62 * z], outline=col(WHITE, a * 0.9), width=3)
    # ocean (endless)
    for i in range(16):
        yy = 905 + 190 * (i / 15) ** 1.7
        pts = [P(x, yy + (6 + i * 0.6) * math.sin(x / (50 + i * 6) + T * 1.4 + i)) for x in range(-100, W + 120, 40)]
        d.line(pts, fill=col(BLUE, a * (0.25 + 0.04 * i)), width=max(2, int(2 + i * 0.25)))
    bob = 9 * math.sin(T * 1.2)
    # the museum, floating, a little broken
    body = [(220, 470), (540, 322), (860, 470)]
    d.polygon([P(x, y + bob) for x, y in body], outline=col(WHITE, a), width=5)
    pts_gap = [(655, 395), (690, 372), (705, 412), (735, 420)]  # a chunk of roof missing
    d.line([P(x, y + bob) for x, y in pts_gap], fill=col(WHITE, a), width=5)
    d.rectangle([*P(200, 470 + bob), *P(880, 512 + bob)], outline=col(WHITE, a), width=5)
    for i in range(8):
        cx_ = 245 + i * 86
        top = 512 + (40 if i == 5 else 0)
        pts = [P(cx_ - 17, 760 + bob), P(cx_ - 17, top + bob), P(cx_ + 17, top + bob), P(cx_ + 17, 760 + bob)]
        d.line(pts, fill=col(WHITE, a * 0.9), width=4)
        if i == 5:  # a broken column
            d.line([P(cx_ - 17, top + bob), P(cx_ - 3, top - 18 + bob), P(cx_ + 6, top - 4 + bob), P(cx_ + 17, top - 26 + bob)], fill=col(WHITE, a * 0.9), width=4)
    d.rectangle([*P(170, 760 + bob), *P(910, 802 + bob)], outline=col(WHITE, a), width=5)
    under = [(170, 802), (250, 842), (310, 826), (400, 872), (470, 850), (540, 884), (610, 852), (680, 874), (760, 836), (830, 846), (910, 802)]
    d.line([P(x, y + bob) for x, y in under], fill=col(WHITE, a), width=5)
    for (x, y) in ((330, 826), (470, 850), (610, 852), (760, 836)):
        d.line([P(x, y + bob), P(x + 20, y - 40 + bob)], fill=col(WHITE, a * 0.4), width=3)
    for i in range(4):  # ivy hanging
        vx = 300 + i * 150
        d.line([P(vx + 12 * math.sin(T + j * 0.8 + i), 802 + j * 14 + bob) for j in range(6)], fill=col(WHITE, a * 0.45), width=3)
    # the one lit window (the display) and its beam down onto the sea
    wx0, wx1 = 495, 585
    glow(d, *P(540, 650 + bob), 150 * z, GOLD, a * 0.9, 8)
    d.rectangle([*P(wx0, 575 + bob), *P(wx1, 745 + bob)], fill=col(GOLD, a * 0.95), outline=col(WARM, a), width=3)
    d.polygon([P(wx0, 745 + bob), P(wx1, 745 + bob), P(660, 1010), P(420, 1010)], fill=col(GOLD, a * 0.10))
    d.ellipse([*P(430, 1000), *P(650, 1040)], outline=col(GOLD, a * 0.5), width=3)
    # debris, floating up
    for i in range(14):
        ang = i * 0.9 + T * 0.15
        x = 540 + (360 + 60 * (i % 3)) * math.cos(ang)
        y = 640 + (210 + 30 * (i % 4)) * math.sin(ang) * 0.7 + 8 * math.sin(T + i)
        s = 8 + (i % 4) * 5
        d.polygon([P(x, y), P(x + s, y + s * 0.4), P(x + s * 0.3, y + s)], outline=col(WHITE, a * 0.7), width=2)
    # the stone slabs that lead up to the entrance, and the tiny figure climbing them
    for i in range(8):
        sx, sy = 70 + i * 48, 1050 - i * 34 + 4 * math.sin(T + i)
        d.rectangle([*P(sx, sy), *P(sx + 66, sy + 12)], outline=col(WHITE, a * 0.8), width=3)
    k = ease((T - 0.2) / 2.0)
    i_f = k * 5.5
    px = 70 + i_f * 48 + 33
    py = 1050 - i_f * 34
    cxp, cyp = P(px, py)
    person(d, cxp, cyp - 2, 0.42 * z, a, WHITE)
    return P


def corridor_to_case(d, T, a=1.0):
    """T = seconds since the whip into the window; the corridor, the character, and the lit display growing."""
    VPY = 780
    adv = T * 0.55
    for sgn in (-1, 1):  # glass cases on both walls rushing past
        for k in range(7):
            zz = 1.0 + ((k * 0.7 - adv * 1.0) % 4.9)
            if zz < 1.1:
                continue
            f = 1.0 / zz
            x = CX + sgn * 470 * f
            top, bot = VPY - 300 * f, VPY + 360 * f
            wd = 120 * f
            d.rectangle([x - wd, top + 40 * f, x + wd, bot], outline=col(WHITE, a * 0.8 * clamp((6 - zz) / 3)), width=max(2, int(4 * f)),
                        fill=col(WHITE, a * 0.04))
            person(d, x, bot - 8 * f, 0.7 * f * 1.2, a * 0.35 * clamp((6 - zz) / 3), DIMW)
    for sgn in (-1, 1):
        d.line([(CX + sgn * 520, VPY + 380), (CX + sgn * 40, VPY + 8)], fill=col(WHITE, a * 0.3), width=3)
        d.line([(CX + sgn * 520, VPY - 330), (CX + sgn * 40, VPY - 8)], fill=col(WHITE, a * 0.3), width=3)
    for m in range(8):
        zz = 1.0 + ((m * 0.6 - adv * 1.0) % 4.8)
        y = VPY + 380 / zz
        d.line([(CX - 520 / zz, y), (CX + 520 / zz, y)], fill=col(WHITE, a * 0.2), width=2)
    # the lit display ahead, growing as we rush it
    k = ease(T / 2.1)
    w = lerp(150, 880, k ** 1.6)
    cy = lerp(780, 760, k)
    glow(d, CX, cy, w * 0.9, GOLD, a * 0.6 * (1 - k), 8)
    diorama(d, CX, cy, w, T, a, faces=(0, 0, 0, 0), flame=True, extras=None, c=WARM if k < 0.8 else WHITE)
    # the character, from behind, walking toward the glass
    if k < 0.55:
        ch = lerp(1.3, 0.85, k / 0.55)
        person(d, CX, 1090 - 7 * abs(math.sin(T * 7)), ch, a * (1 - k / 0.55), WHITE)


def hook_shot(d, T, total, hook=False):
    """T: 0 .. ~6.8 s. 0-2.3 s the museum from outside; whip into the lit window; corridor + rush; faces change."""
    WHIP0, WHIP1, GLASS = 2.3, 2.75, 5.0
    if T < WHIP0:
        museum_ext(d, T, z=lerp(1.0, 1.35, ease(T / WHIP0)))
    elif T < WHIP1:
        museum_ext(d, T, z=lerp(1.35, 9.0, ease((T - WHIP0) / (WHIP1 - WHIP0)) ** 2))
        flash(d, ramp(T, WHIP1 - 0.2, 0.2) * 0.7)
    else:
        tt = T - WHIP1
        if T < GLASS:
            corridor_to_case(d, tt)
        else:
            # the party, up close; the people start changing faces
            glow(d, CX, 740, 560, GOLD, 0.35, 8)
            m = ramp(T, GLASS + 0.35, 0.6)
            diorama(d, CX, 760, 880, T, 1.0, morph=m if m > 0 else 0.0, faces=None if m > 0 else (0, 0, 0, 0), c=WHITE, seed=3)
            g = clamp((T - GLASS - 0.8) / 1.4)
            if g > 0:  # glitch slices as the faces go wrong
                rnd = random.Random(int(T * 12))
                for _ in range(int(3 + 6 * g)):
                    yy = rnd.randint(330, 1060)
                    hh = rnd.randint(6, 22)
                    xo = rnd.randint(-30, 30)
                    d.rectangle([90, yy, 990, yy + hh], fill=col(GOLD, 0.10 + 0.12 * g))
                    d.rectangle([90 + xo, yy + hh + 2, 990 + xo, yy + hh + 4], fill=col(WHITE, 0.18 * g))
    if T >= 5.5:  # the question lands
        q = ramp(T, 5.5, 0.18)
        s_ = 1.0 + 0.06 * (1 - ease((T - 5.5) / 0.4))
        d.rounded_rectangle([CX - 470 * s_, 215, CX + 470 * s_, 395], 30, fill=(0, 0, 0, int(235 * q)), outline=col(GOLD, q), width=5)
        tx(d, CX, 270, "WHAT IF YOUR", int(66 * s_), q, WHITE)
        tx(d, CX, 350, "MEMORY IS WRONG?", int(66 * s_), q, GOLD)


def s_cold_open(d, T, dur):
    hook_shot(d, T, 8.0, hook=True)
    flash(d, clamp(1 - T / 0.2) * 0.9)  # the first frame hits like glass breaking
    if 0.2 < T < 0.7:  # shock ring
        q = (T - 0.2) / 0.5
        r = 80 + 700 * q
        d.ellipse([CX - r, 700 - r * 0.6, CX + r, 700 + r * 0.6], outline=col(WHITE, 0.6 * (1 - q)), width=4)


def sc_hook(d, t, dur):
    hook_shot(d, t + INTRO, dur + INTRO)


# ------------------------------------------------------------------ the explanation
def sc_details(d, t, dur):  # "You might remember the place. The people. Even the smallest details."
    glow(d, CX, 700, 520, GOLD, 0.3, 8)
    diorama(d, CX, 700, 860, t, 1.0, faces=(0, 0, 0, 0), c=WHITE)
    third = dur / 3.2
    items = (("THE PLACE", (280, 330), (160, 905)), ("THE PEOPLE", (430, 520), (540, 1060)), ("EVEN THE SMALLEST DETAILS", (540, 520), (540, 1060)))
    pill(d, 190, 1010, "THE PLACE", ramp(t, 0.2, 0.3), 30)
    pill(d, CX, 1075, "THE PEOPLE", ramp(t, third, 0.3), 30)
    pill(d, CX + 160, 295, "THE SMALLEST DETAILS", ramp(t, 2 * third, 0.3), 30)
    dashed(d, [(190, 975), (240, 860)], col(WHITE, ramp(t, 0.3, 0.3)), 3, 10, 7)
    dashed(d, [(CX, 1040), (CX, 900)], col(WHITE, ramp(t, third + 0.1, 0.3)), 3, 10, 7)
    dashed(d, [(CX + 80, 325), (CX + 10, 520)], col(WHITE, ramp(t, 2 * third + 0.1, 0.3)), 3, 10, 7)


def sc_disturbing(d, t, dur):  # "But here's the disturbing part:"
    jit = 8 * math.sin(t * 45) * ramp(t, 0.2, 0.3)
    diorama(d, CX + jit, 700, 860, t, 0.55, faces=(0, 1, 0, 2), c=GOLD)
    diorama(d, CX - jit, 700, 860, t, 0.55, faces=(2, 0, 4, 0), c=WHITE, case=False, flame=False)
    for i in range(5):
        rnd = random.Random(int(t * 10) + i)
        yy = rnd.randint(300, 1050)
        d.rectangle([90, yy, 990, yy + rnd.randint(8, 26)], fill=col(RED, 0.10 + 0.1 * ramp(t, 0.5, 0.8)))
    tx(d, CX, 1070, "?", 90, 0.4 + 0.4 * math.sin(t * 6), GOLD)


def camera_icon(d, cx, cy, s, a, c=WHITE):
    d.rounded_rectangle([cx - 190 * s, cy - 110 * s, cx + 130 * s, cy + 110 * s], int(26 * s), outline=col(c, a), width=max(3, int(7 * s)))
    d.polygon([(cx + 130 * s, cy - 40 * s), (cx + 220 * s, cy - 80 * s), (cx + 220 * s, cy + 80 * s), (cx + 130 * s, cy + 40 * s)], outline=col(c, a), width=max(3, int(7 * s)))
    for rx in (-100, 20):
        d.ellipse([cx + rx * s - 56 * s, cy - 190 * s, cx + rx * s + 56 * s, cy - 78 * s], outline=col(c, a), width=max(3, int(6 * s)))
    d.ellipse([cx - 60 * s, cy - 40 * s, cx + 20 * s, cy + 40 * s], outline=col(c, a), width=max(3, int(6 * s)))


def sc_camera(d, t, dur):  # "Your brain doesn't record memories like a camera."
    camera_icon(d, CX - 20, 700, 1.7, 1.0)
    blink = (math.sin(t * 6) > 0)
    d.ellipse([CX + 250, 440, CX + 290, 480], fill=col(RED, 1.0 if blink else 0.3))
    tx(d, CX + 270, 520, "REC", 30, 0.9, RED)
    k = ease((t - dur * 0.45) / (dur * 0.3))
    if k > 0:
        polyline(d, [(190, 380), (190 + 700 * k, 1020)], 1, RED, 20)
        polyline(d, [(890, 380), (890 - 700 * k, 1020)], 1, RED, 20)


def fragments(d, p, cx, cy, w, a=1.0, seed=1, c=GOLD, n=80):
    """Triangles flying between random places (p=0) and their spot in the party scene (p=1)."""
    rnd = random.Random(seed)
    for i in range(n):
        tx_ = cx + rnd.uniform(-w * 0.5, w * 0.5)
        ty_ = cy + rnd.uniform(-w * 0.34, w * 0.34)
        ang = rnd.uniform(0, 6.28)
        dist = rnd.uniform(380, 800)
        sx, sy = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist * 0.9
        e = ease(p)
        x, y = lerp(sx, tx_, e), lerp(sy, ty_, e)
        sz = rnd.uniform(16, 46)
        rot = rnd.uniform(-3, 3) * (1 - e)
        pts = []
        for q in range(3):
            aa = rot + q * 2.094 + i
            pts.append((x + math.cos(aa) * sz, y + math.sin(aa) * sz))
        d.polygon(pts, outline=col(c, a * 0.9), width=3)


def sc_reconstructs(d, t, dur):  # "It reconstructs them."
    p = ease((t - 0.25) / (dur * 0.62))
    fragments(d, p, CX, 700, 840, seed=2)
    if p > 0.93:
        diorama(d, CX, 700, 840, t, ramp(t, dur * 0.7, 0.3), faces=(0, 0, 0, 0), c=WHITE)
    q = ramp(t, 0.4, 0.3)
    d.rounded_rectangle([CX - 460, 205, CX + 460, 365], 28, fill=(0, 0, 0, int(230 * q)), outline=col(GOLD, q), width=5)
    tx(d, CX, 255, "YOUR BRAIN", 62, q, WHITE)
    tx(d, CX, 325, "REBUILDS MEMORIES.", 62, q, GOLD)


def sc_rebuild_loop(d, t, dur):  # "Every time you remember something..." — the rebuild keeps happening
    cyc = dur / 3.0
    k = int(t / cyc)
    ph = (t % cyc) / cyc
    if ph < 0.18:
        diorama(d, CX, 700, 820, t, 1.0, faces=(0, 0, 0, 0), c=WHITE)
    elif ph < 0.5:
        fragments(d, 1 - ease((ph - 0.18) / 0.32), CX, 700, 820, seed=3 + k)
    elif ph < 0.84:
        fragments(d, ease((ph - 0.5) / 0.34), CX, 700, 820, seed=7 + k)
    else:
        diorama(d, CX, 700, 820, t, 1.0, faces=((0, 0, 0, 0), (0, 0, 2, 0), (0, 5, 0, 0))[min(k, 2)], c=WHITE)
    pill(d, CX, 1050, "RECALL" if ph < 0.5 else "REBUILD", 1, 36, inverted=ph >= 0.5)
    for i in range(3):
        tx(d, CX - 120 + i * 120, 285, "×" + str(i + 1), 44, 1.0 if i <= k else 0.2, GOLD if i == k else SOFT)


def piece(d, x, y, a, lbl="?", c=GOLD):
    d.rounded_rectangle([x - 52, y - 52, x + 52, y + 52], 16, fill=(0, 0, 0, int(230 * a)), outline=col(c, a), width=5)
    tx(d, x, y, lbl, 56, a, c)


def sc_pieces(d, t, dur):  # "And those pieces can come from places you wouldn't expect."
    diorama(d, CX, 700, 700, t, 1.0, faces=(0, 0, 0, 0), c=WHITE)
    for i, (sx, sy, ex, ey) in enumerate(((-120, 400, 200, 560), (1200, 560, 880, 520), (540, 1200, 540, 1060))):
        p = ease((t - 0.3 - i * 0.35) / (dur * 0.6))
        px, py = lerp(sx, ex, p), lerp(sy, ey, p)
        piece(d, px, py, 1.0)
        dashed(d, [(px, py), (lerp(px, CX, 0.6), lerp(py, 700, 0.6))], col(GOLD, 0.5), 3, 10, 8)


def sc_sources(d, t, dur):  # "A photograph. Someone else's version. Something you imagined later."
    th = dur / 3.0
    ap_dog = ramp(t, th * 0.7, 0.4)
    ap_gift = ramp(t, th * 1.7, 0.4)
    ap_hat = ramp(t, th * 2.6, 0.4)
    diorama(d, CX, 560, 700, t, 1.0, faces=(0, 0, 0, 0), c=WHITE, extras={"dog": (ap_dog, 0.0), "gift": (ap_gift, 0.0), "hats": (ap_hat, 0.0)})
    # 1: a photograph
    a1 = ramp(t, 0.1, 0.3)
    x1 = lerp(-160, 190, ease(t / 0.6))
    d.rectangle([x1 - 100, 905, x1 + 100, 1075], fill=col(WHITE, a1 * 0.07), outline=col(WHITE, a1), width=5)
    d.rectangle([x1 - 84, 920, x1 + 84, 1030], outline=col(SOFT, a1 * 0.7), width=3)
    pts = [(x1 - 50, 1010), (x1 - 50, 975), (x1 - 25, 962), (x1 + 15, 964), (x1 + 30, 945), (x1 + 46, 950), (x1 + 48, 975), (x1 + 34, 985), (x1 + 34, 1010)]
    polyline(d, pts, a1, GOLD, 4)
    pill(d, x1, 1130, "A PHOTOGRAPH", a1, 28, inverted=False)
    # 2: someone else's version
    a2 = ramp(t, th, 0.3)
    person(d, 900, 1070, 0.9, a2 * 0.9, DIMW)
    d.rounded_rectangle([590, 905, 960, 1005], 22, fill=(0, 0, 0, int(230 * a2)), outline=col(WHITE, a2), width=4)
    tx(d, 775, 945, "THAT'S NOT HOW", 28, a2, SOFT)
    tx(d, 775, 980, "IT HAPPENED!", 28, a2, SOFT)
    pill(d, 790, 1130, "SOMEONE ELSE'S VERSION", a2, 28, inverted=False)
    # 3: something you imagined later
    a3 = ramp(t, 2 * th, 0.3)
    for j, (bx, by, br) in enumerate(((CX - 140, 880, 18), (CX - 90, 840, 30), (CX - 20, 790, 44))):
        d.ellipse([bx - br, by - br, bx + br, by + br], outline=col(GOLD, a3 * 0.7), width=3)
    person(d, CX - 200, 1070, 0.9, a3, WHITE)
    pill(d, CX - 20, 1195, "SOMETHING YOU IMAGINED", a3, 28, inverted=False) if False else None


def sc_blend(d, t, dur):  # "Over time, those details blend together until you're completely convinced..."
    p = ease((t - 0.4) / (dur * 0.62))
    so = p
    diorama(d, CX, 640, 760, t, 1.0, morph=0.35 * ramp(t, dur * 0.3, 0.6), c=WHITE,
            extras={"dog": (1, so), "gift": (1, so), "hats": (1, so)}, faces=None if t > dur * 0.3 else (0, 0, 0, 0))
    tx(d, 90, 990, "CONVINCED", 36, 1.0, GOLD, "lm")
    bar(d, 90, 930, 1040, 34, 0.1 + 0.9 * p, 1.0, GOLD)
    q = ramp(t, dur - 1.6, 0.3)
    if q > 0:
        d.rounded_rectangle([CX - 470, 205, CX + 470, 365], 28, fill=(0, 0, 0, int(230 * q)), outline=col(GOLD, q), width=5)
        tx(d, CX, 255, "NEW INFORMATION.", 60, q, WHITE)
        tx(d, CX, 325, "OLD MEMORY.", 60, q, GOLD)


def sc_lab(d, t, dur):  # "Psychologists have demonstrated that memories can be influenced..."
    d.rounded_rectangle([50, 235, 1030, 1100], 30, outline=col(WHITE, 0.12), width=2)
    pill(d, CX, 285, "THE MISINFORMATION EFFECT", ramp(t, 0.2, 0.3), 28, inverted=False)
    diorama(d, CX + 70, 440, 440, t, ramp(t, 0.3, 0.4), faces=(0, 0, 0, 0), c=WHITE, extras=None)
    pill(d, CX + 70, 628, "ORIGINAL EVENT", ramp(t, 0.5, 0.3), 28)
    p = ease((t - 1.4) / 1.4)
    diorama(d, CX + 70, 815, 440, t, ramp(t, 0.5, 0.4), faces=(0, 4, 0, 5) if p > 0.6 else (0, 0, 0, 0), c=WHITE,
            extras={"dog": (clamp(p * 2), 0.8), "gift": (clamp(p * 2 - 0.3), 0.8), "hats": (clamp(p * 2 - 0.6), 0.8)})
    pill(d, CX + 70, 1000, "AFTER NEW INFORMATION", ramp(t, 0.5, 0.3), 26)
    # the new information drifts in
    d.rounded_rectangle([850, 640 + 60 * p, 940, 720 + 60 * p], 12, outline=col(GOLD, ramp(t, 1.2, 0.3)), width=4)
    tx(d, 895, 680 + 60 * p, "NEW", 28, ramp(t, 1.2, 0.3), GOLD)
    # the researcher compares
    person(d, 120, 690, 0.95, 1.0, WHITE)
    dashed(d, [(150, 600), (CX - 150, 440)], col(WHITE, 0.6), 3, 10, 8)
    dashed(d, [(150, 600), (CX - 150, 815)], col(WHITE, 0.6), 3, 10, 8)
    d.rectangle([140, 640, 180, 690], outline=col(WHITE, 1.0), width=4)  # clipboard
    q = ramp(t, dur - 1.8, 0.3)
    if q > 0:
        d.rounded_rectangle([CX - 470, 1040, CX + 470, 1110], 26, fill=(0, 0, 0, int(235 * q)), outline=col(GOLD, q), width=4)
        tx(d, CX, 1075, "MEMORIES CAN BE ALTERED.", 44, q, GOLD)


def sc_think(d, t, dur):  # "So think about that."
    person(d, CX, 960, 1.6, 1.0, WHITE)
    for i in range(3):
        r = 40 + i * 28
        a = 0.6 * (1 - i * 0.25)
        d.ellipse([CX - 150 + i * 70 - r, 500 - i * 80 - r, CX - 150 + i * 70 + r, 500 - i * 80 + r], outline=col(GOLD, a * ramp(t, 0.1 + i * 0.15, 0.3)), width=4)
    tx(d, CX, 440, "?", 150, 0.8 * ramp(t, 0.4, 0.4), GOLD)


def sc_certain(d, t, dur):  # "You can feel absolutely certain about something…"
    p = ease((t - 0.2) / 1.2)
    glow(d, CX, 690, 480, GOLD, 0.25, 8)
    diorama(d, CX, 600, 560, t, 1.0, faces=(0, 0, 0, 0), c=WARM)
    tx(d, 90, 970, "CERTAINTY", 40, 1.0, GOLD, "lm")
    bar(d, 90, 930, 1030, 44, p, 1.0, GOLD)
    tx(d, 930, 970, "100%", 40, ramp(t, 1.3, 0.3), WHITE, "rm")


def sc_incorrect(d, t, dur):  # "And still remember it incorrectly."
    a = ramp(t, 0.1, 0.4)
    diorama(d, 290, 640, 430, t, a, faces=(0, 0, 0, 0), c=DIMW, flame=False)
    diorama(d, 790, 640, 430, t, a, faces=(0, 4, 2, 5), c=WARM,
            extras={"dog": (1, 1.0), "gift": (1, 1.0), "hats": (1, 1.0)})
    pill(d, 290, 905, "WHAT HAPPENED", a, 28, inverted=False)
    pill(d, 790, 905, "WHAT YOU REMEMBER", a, 28)
    tx(d, CX, 640, "≠", 110, ramp(t, 0.8, 0.3), RED)


# ------------------------------------------------------------------ the museum, once more
def hall(d, a, s=1.0, oy=0.0):
    VPX, VPY = CX, 760

    def fy(f):
        return VPY + 380 * f

    def P(x, y):
        return (CX + (x - CX) * s, 880 + (y + oy - 880) * s)
    f = 1.0
    for k in range(7):
        x0, x1, y0, y1 = VPX - 520 * f, VPX + 520 * f, VPY - 330 * f, fy(f)
        d.line([P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1), P(x0, y0)], fill=col(WHITE, a * (0.05 + 0.18 * f)), width=3)
        f *= 0.7
    return P


def museum_cases(d, t, vanish, a=1.0, s=1.0, oy=0.0, keep=(0, -1)):
    P = hall(d, a, s, oy)
    VPX, VPY = CX, 760
    f = 0.95
    order = [(i, side) for i in range(5) for side in (-1, 1)]
    rnd = random.Random(8)
    times = {k: rnd.uniform(0.0, 0.9) for k in order}
    for i in range(5):
        for side in (-1, 1):
            x = VPX + side * 330 * f
            base = VPY + 380 * f
            w, h = 120 * f, 250 * f
            gone = clamp((vanish - times[(i, side)]) / 0.18) if (i, side) != keep else 0.0
            if gone >= 1:
                f_ = f
                continue
            x0, y0 = P(x - w / 2, base - h)
            x1, y1 = P(x + w / 2, base)
            aa = a * (1 - gone)
            d.rectangle([x0, y0, x1, y1], fill=col(WHITE, aa * 0.05), outline=col(WHITE, aa * 0.9), width=max(2, int(4 * f * s)))
            px, py = P(x, base - 12 * f)
            person(d, px, py, 0.55 * f * s * 1.4, aa * 0.5, DIMW)
            if gone > 0:  # it turns to dust
                for j in range(10):
                    dx = (j - 5) * 14 * f * s
                    d.ellipse([x0 + (x1 - x0) * (j / 10) + dx * gone, y0 + (y1 - y0) * ((j * 7 % 10) / 10) - 90 * gone * f - 2,
                               x0 + (x1 - x0) * (j / 10) + dx * gone + 5, y0 + (y1 - y0) * ((j * 7 % 10) / 10) - 90 * gone * f + 3], fill=col(WHITE, aa * 0.7))
        f *= 0.74
    # the one that stays
    return P


def final_text(d, lines, t, y=1260, size=70):
    for i, ln in enumerate(lines):
        q = ramp(t, 0.15 + i * 0.35, 0.3)
        d.text((CX, y + i * (size + 14)), ln, font=font(size), fill=col(WHITE if i == 0 else WARM, q), anchor="mm")


def sc_confidence(d, t, dur):  # "Because confidence isn't proof."
    museum_cases(d, t, ease(t / (dur * 0.85)), 1.0)
    person(d, CX - 150, 1100, 1.1, 1.0, WHITE)
    final_text(d, ["CONFIDENCE", "ISN'T PROOF."], t, 1235, 78)


def sc_history(d, t, dur):  # "And memory isn't history." — a different birthday; pull back into the dark
    k = ease((t - 0.9) / (dur * 0.9))
    w = lerp(780, 110, k)
    a = 1 - 0.55 * k
    glow(d, CX, lerp(640, 800, k), w * 0.8, GOLD, 0.35 * a, 8)
    diorama(d, CX, lerp(640, 800, k), w, t, a, faces=(5, 2, 0, 4), c=WARM,
            extras={"dog": (1, 1.0), "gift": (1, 1.0), "hats": (1, 1.0)})
    person(d, CX + lerp(0, -10, k), lerp(1100, 1000, k), lerp(1.1, 0.4, k), 1.0, WHITE)
    final_text(d, ["MEMORY", "ISN'T HISTORY."], t, 1235, 78)


def sc_endcard(d, t, dur):
    a = ramp(t, 0.1, 0.4) * (1 - ramp(t, dur - 0.35, 0.35))
    glow(d, CX, 900, 520, WARM, a * 0.5, 10)
    tx(d, CX, 800, "CONFIDENCE ISN'T PROOF.", 62, a, WHITE)
    tx(d, CX, 920, "MEMORY ISN'T HISTORY.", 62, a, WARM)


# ------------------------------------------------------------------ captions + script
_lines = {}


def cap_lines(text, size, maxw=920):
    key = (text, size)
    if key not in _lines:
        f = font(size)
        words = text.upper().replace("’", "'").replace("...", "…").split()
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if f.getlength(trial) <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
        _lines[key] = lines
    return _lines[key]


def with_caption(fn, text, acc):
    n = len(text)
    size = 84 if n <= 34 else 72 if n <= 70 else 62 if n <= 100 else 54
    while len(cap_lines(text, size)) > (3 if size >= 62 else 6) and size > 48:
        size -= 4
    lines = cap_lines(text, size)
    lh = size * 1.18
    yc = 1160 + size * 0.6 + (len(lines) - 1) * lh / 2
    accent = {w for w in acc.upper().split()} if acc else None

    def scene(d, t, dur):
        fn(d, t, dur)
        caption(d, lines, t, dur, y=yc, size=size, accent=accent)
    scene.__name__ = fn.__name__
    return scene


SPEC = [
    ("What if one of your favorite childhood memories never actually happened the way you remember it?", sc_hook, "CHILDHOOD NEVER HAPPENED REMEMBER"),
    ("You might remember the place. The people. Even the smallest details.", sc_details, "PLACE PEOPLE SMALLEST DETAILS"),
    ("But here's the disturbing part:", sc_disturbing, "DISTURBING"),
    ("Your brain doesn't record memories like a camera.", sc_camera, "DOESN'T RECORD CAMERA"),
    ("It reconstructs them.", sc_reconstructs, "RECONSTRUCTS"),
    ("Every time you remember something, your brain rebuilds that experience using pieces of information.", sc_rebuild_loop, "EVERY TIME REBUILDS PIECES"),
    ("And those pieces can come from places you wouldn't expect.", sc_pieces, "PLACES EXPECT"),
    ("A photograph. Someone else's version of the story. Even something you imagined later.", sc_sources, "PHOTOGRAPH SOMEONE ELSE'S IMAGINED"),
    ("Over time, those details can blend together until you're completely convinced they were part of the original memory.", sc_blend, "BLEND CONVINCED ORIGINAL"),
    ("Psychologists have demonstrated that memories can be influenced by information introduced after an event.", sc_lab, "PSYCHOLOGISTS INFLUENCED AFTER"),
    ("So think about that.", sc_think, "THINK"),
    ("You can feel absolutely certain about something…", sc_certain, "ABSOLUTELY CERTAIN"),
    ("And still remember it incorrectly.", sc_incorrect, "INCORRECTLY"),
    ("Because confidence isn't proof.", sc_confidence, None),
    ("And memory isn't history.", sc_history, None),
    ("", sc_endcard, None),
    ("Follow LanzoFocus for daily ideas that make you think, and help you become 1% better every day.", s_follow, None),
]

LINES = [s[0] for s in SPEC]
SCENES = [fn if (acc is None) else with_caption(fn, text, acc) for text, fn, acc in SPEC]
HOOK = s_cold_open
