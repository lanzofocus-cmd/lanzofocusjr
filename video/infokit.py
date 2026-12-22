"""infokit: 9:16 line-art explainer scenes in the style of the user's iPhone-battery reference
(black, white vector line art + one red accent, draw-on strokes, springy pop-ins, staggered entrances,
small lowercase caption at the bottom, drifting dust). Every scene is f(d, t, dur) drawing on an RGBA layer."""
import math
from render import (W, H, WHITE, col, ramp, clamp, lerp, polyline, rrect, arc_pts, circle, person, font)

CX = W / 2
RED = (255, 72, 86, 255)
DIM = (120, 120, 126, 255)
SOFT = (205, 205, 210, 255)
STAGE_Y0, STAGE_Y1 = 250, 1080


# ------------------------------------------------------------------ motion helpers
def spring(x):
    """0 -> 1 with a springy overshoot."""
    x = clamp(x)
    return 1 - math.exp(-7 * x) * math.cos(11 * x) if x < 1 else 1.0


def pop(t, start, dur=0.55):
    return spring((t - start) / dur) if t > start else 0.0


def draw(t, start, dur=0.7):
    return clamp((t - start) / dur) ** 0.8 if t > start else 0.0


def fall(t, start, y0, y1, dur=0.55, bounce=0.28):
    """gravity drop with one bounce: returns y."""
    x = clamp((t - start) / dur) if t > start else 0.0
    if t <= start:
        return y0
    if x < 1:
        return lerp(y0, y1, x * x)
    e = t - start - dur
    return y1 - abs(math.sin(e * 9)) * 60 * bounce * math.exp(-e * 5)


def txt(d, x, y, s, size=34, a=1.0, c=WHITE, anchor="mm", bold=True):
    if a > 0.01:
        d.text((x, y), s, font=font(size, bold), fill=col(c, a), anchor=anchor)


def line(d, pts, p=1.0, c=WHITE, w=5):
    polyline(d, pts, p, c, w)


def dust(d, t):
    for i in range(46):
        x = (i * 211.7 + t * (6 + i % 5 * 3)) % W
        y = (i * 397.3 + math.sin(t * .4 + i) * 20 + t * (3 + i % 3)) % H
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col(WHITE, .10 + .12 * ((i * 7) % 5) / 5))


def box(d, x0, y0, x1, y1, p=1.0, c=WHITE, w=5, r=26):
    rrect(d, (x0, y0, x1, y1), r, p, c, w)


def heart(cx, cy, s, n=40):
    pts = []
    for i in range(n + 1):
        a = i / n * 2 * math.pi
        pts.append((cx + s * 16 * math.sin(a) ** 3, cy - s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))))
    return pts


def gauge(d, cx, cy, r, needle, a=1.0, c=WHITE, q=False, w=5, sweep=(200, 340)):
    pts = arc_pts(cx, cy, r, sweep[0], sweep[1], 40)
    line(d, pts, a, col(c, 1), w)
    for i in range(7):
        ang = math.radians(lerp(sweep[0], sweep[1], i / 6))
        d.line([(cx + math.cos(ang) * r * .84, cy + math.sin(ang) * r * .84), (cx + math.cos(ang) * r * .96, cy + math.sin(ang) * r * .96)], fill=col(c, a), width=3)
    ang = math.radians(lerp(sweep[0], sweep[1], clamp(needle)))
    d.line([(cx, cy), (cx + math.cos(ang) * r * .78, cy + math.sin(ang) * r * .78)], fill=col(RED, a), width=6)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=col(c, a))
    if q:
        txt(d, cx, cy + r * .45, "?", int(r * .6), a, RED)


def phone(d, cx, cy, w, h, p=1.0, c=WHITE, wd=5):
    box(d, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, p, c, wd, int(w * .16))
    if p > .9:
        d.rounded_rectangle([cx - w * .16, cy - h / 2 + 12, cx + w * .16, cy - h / 2 + 24], 6, fill=col(c, .8))


def battery(d, cx, cy, w, h, fillp, p=1.0, c=WHITE, red=False):
    box(d, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, p, c, 5, int(h * .3))
    d.rounded_rectangle([cx + w / 2 + 4, cy - h * .16, cx + w / 2 + 16, cy + h * .16], 5, fill=col(c, p))
    if fillp > 0.01:
        d.rounded_rectangle([cx - w / 2 + 9, cy - h / 2 + 9, cx - w / 2 + 9 + (w - 18) * fillp, cy + h / 2 - 9], int(h * .2), fill=col(RED if red else c, .95))


def calendar(d, cx, cy, s, label, a=1.0, red=False, p=1.0):
    w, h = 150 * s, 150 * s
    box(d, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, p, WHITE, 5, int(18 * s))
    if p > .8:
        d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + 42 * s], int(18 * s), fill=col(RED, a))
        txt(d, cx, cy - h / 2 + 21 * s, label[0], int(26 * s), a, WHITE)
        txt(d, cx, cy + 22 * s, label[1], int(64 * s), a, WHITE)


def coil(d, x, y0, y1, turns=7, wd=46, c=WHITE, wdth=6):
    pts = [(x, y0)]
    for i in range(turns * 2):
        pts.append((x + (wd if i % 2 == 0 else -wd), lerp(y0, y1, (i + 0.5) / (turns * 2))))
    pts.append((x, y1))
    line(d, pts, 1.0, c, wdth)


def cap(d, text, t, dur, accent=(), y=1330, size=56, speak=0.62, times=None):
    """small lowercase word-by-word caption (the reference's bottom subtitle)."""
    from vkit import wrap
    lines = wrap(text, size, 900)
    words = [w for ln in lines for w in ln.split()]
    n = len(words)
    f = font(size, False)
    fb = font(size, True)
    lh = size * 1.25
    y0 = y - (len(lines) - 1) * lh / 2
    idx = 0
    win = max(.4, dur * speak)
    for li, ln in enumerate(lines):
        ws = ln.split()
        widths = [d.textlength(w, font=fb if w.strip(".,?!'’:").lower() in accent else f) for w in ws]   # bold words are wider
        sp = d.textlength(" ", font=f)
        x = CX - (sum(widths) + sp * (len(ws) - 1)) / 2
        for w, wd in zip(ws, widths):
            ws0 = (times[idx][1] - .04) if times and len(times) == n else win * idx / max(1, n)
            a = clamp((t - ws0) / .14)
            key = w.strip(".,?!'’:").lower()
            hot = key in accent
            if a > 0:
                d.text((x, y0 + li * lh + (1 - a) * 12), w, font=fb if hot else f, fill=col(RED if hot else WHITE, a), anchor="lm")
            x += wd + sp
            idx += 1


def scene(fn, text, accent=(), size=56, times=None):
    """wrap a stage function with dust + the small caption."""
    def s(d, t, dur):
        dust(d, t)
        fn(d, t, dur)
        cap(d, text, t, dur, accent, size=size, times=times)
    s.__name__ = fn.__name__
    return s


# ================================================================= scenes for v01 (the trampoline)
def sc_hits(d, t, dur):
    """you, then three life hits drop on you one by one"""
    CXP, base = CX, 1060
    squash = 0.0
    items = [("BREAKUP", .35), ("FAILED EXAM", 1.45), ("THE YEAR THAT BROKE YOU", 2.55)]
    for i, (lab, s0) in enumerate(items):
        yrest = 560 - i * 0 + (2 - i) * 0
    ys = []
    for i, (lab, s0) in enumerate(items):
        rest = 520 + i * 0
        ys.append(rest)
    # person (squashes a little with each hit)
    for i, (lab, s0) in enumerate(items):
        if t > s0 + .45:
            squash += .08 * math.exp(-(t - s0 - .45) * 1.0) + .05
    sc = 3.0 * (1 - clamp(squash, 0, .3))
    person(d, CXP, base, sc, .95, WHITE)
    txt(d, CX, 1050, "YOU", 40, pop(t, .1), RED)
    # cards stack above the head
    stack_y = [660, 520, 380]
    for i, (lab, s0) in enumerate(items):
        yy = fall(t, s0, -120, stack_y[i] - squash * 70, .5)
        if t < s0 - .05:
            continue
        wcard, hcard = 640, 118
        if i == 0:
            box(d, CX - wcard / 2, yy - hcard / 2, CX + wcard / 2, yy + hcard / 2, 1, WHITE, 5, 22)
            line(d, heart(CX - 220, yy + 2, 2.5), 1, RED, 5)
            line(d, [(CX - 224, yy - 28), (CX - 214, yy - 4), (CX - 232, yy + 8), (CX - 220, yy + 34)], 1, WHITE, 4)
            txt(d, CX + 40, yy, lab, 44)
        elif i == 1:
            box(d, CX - wcard / 2, yy - hcard / 2, CX + wcard / 2, yy + hcard / 2, 1, WHITE, 5, 22)
            d.rounded_rectangle([CX - 280, yy - 42, CX - 200, yy + 42], 8, outline=col(WHITE, 1), width=4)
            txt(d, CX - 240, yy, "F", 56, 1, RED)
            txt(d, CX + 40, yy, lab, 44)
        else:
            box(d, CX - wcard / 2 - 30, yy - hcard / 2, CX + wcard / 2 + 30, yy + hcard / 2, 1, RED, 5, 22)
            txt(d, CX, yy, lab, 40, 1, WHITE)
    if t > 3.1:
        txt(d, CX, 250, "THIS IS ABOUT YOU", 40, pop(t, 3.1), RED)


def sc_track(d, t, dur):
    """a timeline of years, a researcher magnifier tracking a crowd of people through a shock"""
    # timeline axis
    ax = draw(t, .2, 1.2)
    line(d, [(110, 900), (970, 900)], ax, WHITE, 5)
    for i, yr in enumerate(["1990", "2000", "2010", "2020"]):
        x = 150 + i * 260
        if t > .4 + i * .25:
            line(d, [(x, 885), (x, 915)], 1, WHITE, 4)
            txt(d, x, 955, yr, 30, pop(t, .4 + i * .25), SOFT)
    # lots of people dots drifting along, the shock marker
    n = 36
    for i in range(n):
        x = 120 + (i * 53 + t * 40) % 800
        y = 640 + 110 * math.sin(i * 1.7) + 6 * math.sin(t * 2 + i)
        rr = 7
        dim = .35 + .5 * ((i * 7) % 3) / 2
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col(WHITE, dim * pop(t, .8 + i * .03)))
    # magnifier follows
    mx = 220 + 600 * draw(t, 1.0, dur - 1.6)
    my = 640 + 30 * math.sin(t * 1.4)
    circle(d, mx, my, 120, 1, WHITE, 6)
    line(d, [(mx + 84, my + 84), (mx + 150, my + 150)], 1, WHITE, 10)
    # loss marker
    if t > 2.3:
        a = pop(t, 2.3)
        line(d, heart(560, 400, 4.6 * a), 1, RED, 5)
        line(d, [(558, 358), (570, 398), (550, 410), (562, 456)], a, WHITE, 4)
        r = 70 + 30 * ((t * 1.2) % 1)
        d.ellipse([560 - r, 410 - r, 560 + r, 410 + r], outline=col(RED, .6 * (1 - (t * 1.2) % 1)), width=4)
        txt(d, 560, 300, "LOSS", 36, a, RED)
    txt(d, 270, 270, "BONANNO", 38, pop(t, .3), WHITE)
    txt(d, 270, 320, "decades of tracking", 26, pop(t, .6), SOFT, bold=False)


def sc_outcomes(d, t, dur):
    """most common outcome: bar chart, 'collapse' is the small one"""
    bars = [("collapse", .16, True), ("slow recovery", .32, False), ("resilience", .92, False)]
    x0, base = 220, 960
    line(d, [(160, base), (920, base)], draw(t, .1, .6), WHITE, 5)
    line(d, [(160, base), (160, 330)], draw(t, .1, .6), WHITE, 5)
    txt(d, 160, 290, "HOW PEOPLE ENDED UP", 30, pop(t, .2), SOFT, "lm")
    txt(d, 920, 290, "illustrative", 24, pop(t, .4), DIM, "rm", bold=False)
    for i, (lab, h, red) in enumerate(bars):
        x = x0 + i * 250
        g = draw(t, .6 + i * .35, .9)
        hh = 600 * h * g
        d.rounded_rectangle([x, base - hh, x + 150, base], 14, outline=col(RED if red else WHITE, 1), width=5)
        if i == 2 and g > .95:
            d.rounded_rectangle([x + 8, base - hh + 8, x + 142, base - 8], 10, fill=col(WHITE, .18 + .1 * math.sin(t * 5)))
        txt(d, x + 75, base + 52, lab, 28, pop(t, .8 + i * .35), RED if red else WHITE)
    if t > 2.2:
        a = pop(t, 2.2)
        txt(d, x0 + 500 + 75, base - 600 * .92 - 50, "MOST COMMON", 34, a, WHITE)
        d.polygon([(x0 + 575, base - 600 * .92 - 22), (x0 + 560, base - 600 * .92 - 38), (x0 + 590, base - 600 * .92 - 38)], fill=col(WHITE, a))
    # cross out collapse
    if t > 1.2:
        p = draw(t, 1.2, .35)
        line(d, [(x0 + 20, base - 130), (x0 + 130, base - 50)], p, RED, 6)
        line(d, [(x0 + 130, base - 130), (x0 + 20, base - 50)], p, RED, 6)


def sc_twothirds(d, t, dur):
    """about two thirds: 12 people, 8 stay lit, ring gauge fills to 66%"""
    cx, cy, r = CX, 520, 190
    circle(d, cx, cy, r, draw(t, .1, .5), WHITE, 6)
    p = .66 * draw(t, .6, 1.4)
    pts = arc_pts(cx, cy, r - 18, -90, -90 + 360 * p, 80)
    if len(pts) > 1:
        d.line(pts, fill=col(RED, 1), width=18, joint="curve")
    txt(d, cx, cy - 10, f"{int(66 * draw(t, .6, 1.4))}%", 96, pop(t, .5), WHITE)
    txt(d, cx, cy + 70, "ABOUT 2/3", 30, pop(t, .9), SOFT)
    # crowd of 12 icons
    for i in range(12):
        gx, gy = 180 + (i % 6) * 144, 860 + (i // 6) * 150
        lit = i < 8
        a = pop(t, 1.3 + i * .09)
        person(d, gx, gy, .9, a * (.95 if lit else .35), WHITE if lit else DIM)
        if lit and t > 2.4:
            ch = clamp((t - 2.4 - i * .05) / .3)
            if ch > 0:
                line(d, [(gx - 14, gy - 118), (gx - 4, gy - 106), (gx + 16, gy - 132)], ch, RED, 5)
    txt(d, CX, 250, "KEPT FUNCTIONING", 36, pop(t, .3), RED)


def sc_spring(d, t, dur):
    """not because they felt nothing: pain stays high, yet the person on a trampoline bounces higher and higher"""
    gauge(d, 290, 470, 170, .15 + .8 * draw(t, .3, 1.0), pop(t, .2), WHITE, False)
    txt(d, 290, 640, "PAIN", 32, pop(t, .6), RED)
    txt(d, 290, 690, "they felt it", 26, pop(t, .8), SOFT, bold=False)
    cx, base = 730, 1000
    mat = base - 90
    # trampoline: legs, mat, springs
    a = draw(t, .9, .6)
    line(d, [(cx - 230, mat), (cx - 250, base), (cx - 270, base)], a, WHITE, 6)
    line(d, [(cx + 230, mat), (cx + 250, base), (cx + 270, base)], a, WHITE, 6)
    ph0 = 1.6
    ph = ((t - ph0) % 1.05) / 1.05 if t > ph0 else 0.0
    amp = (0.35 + 0.65 * clamp((t - ph0) / 2.2)) if t > ph0 else 0.0
    h = 420 * amp * 4 * ph * (1 - ph) if t > ph0 else 0.0
    contact = t > ph0 and (ph < .1 or ph > .9)
    sag = 0.0
    if t > ph0:
        sag = 46 * amp * (math.cos(ph / .1 * math.pi / 2) if ph < .1 else math.cos((1 - ph) / .1 * math.pi / 2) if ph > .9 else 0)
    pts = [(cx - 230 + 460 * i / 24, mat + sag * math.sin(math.pi * i / 24)) for i in range(25)]
    line(d, pts, a, WHITE, 7)
    for i in range(5):
        xx = cx - 200 + i * 100
        line(d, [(xx, mat + sag * math.sin(math.pi * (xx - (cx - 230)) / 460)), (xx + 8 * (i % 2 * 2 - 1), mat + 40), (xx - 8 * (i % 2 * 2 - 1), mat + 70)], a, SOFT, 3)
    # the person
    py = mat + sag * .9 - h
    sq = 1 - 0.18 * (sag / 46 if sag else 0)
    if t > .9:
        person(d, cx, py, 1.55 * pop(t, .9), 1.0, WHITE)
        if h > 40:
            d.ellipse([cx - 90, mat + 10 + 0, cx + 90, mat + 24], outline=col(WHITE, .25), width=3)
    if t > 1.8:
        txt(d, cx, 300, "MORE BOUNCE", 40, pop(t, 1.8), WHITE)
        txt(d, cx, 350, "than they believe", 28, pop(t, 2.0), SOFT, bold=False)
    # height marker climbing
    if t > ph0 + .5:
        hy = mat - 420 * amp
        d.line([(cx + 300, hy), (cx + 340, hy)], fill=col(RED, .9), width=4)
        d.polygon([(cx + 300, hy), (cx + 316, hy - 9), (cx + 316, hy + 9)], fill=col(RED, .9))


def sc_unknown(d, t, dur):
    """no one can perfectly predict: four gauges, each with a different guess and a red ?"""
    names = ["", "", "", ""]
    for i in range(4):
        cx = 150 + i * 260
        cy = 600
        a = pop(t, .2 + i * .18)
        sw = clamp((t - .6 - i * .18) / 1.0)
        wob = .5 + .45 * math.sin(t * (1.3 + i * .4) + i * 2)
        needle = lerp(.5, wob, sw)
        gauge(d, cx, cy, 105, needle, a, WHITE, True, 4)
    # silhouettes below
    for i in range(4):
        person(d, 150 + i * 260, 940, 1.0, pop(t, .5 + i * .2) * .9, WHITE if i != 2 else DIM)
        if t > 1.6 + i * .15:
            txt(d, 150 + i * 260, 740, "?", 60, pop(t, 1.6 + i * .15), RED)
    txt(d, CX, 270, "WHO BOUNCES BACK?", 36, pop(t, .15), WHITE)
    if t > 2.6:
        txt(d, CX, 1040, "still a mystery", 34, pop(t, 2.6), RED, bold=False)


def sc_trampoline(d, t, dur):
    """remember the trampoline: a ball drops and bounces higher than a calendar 'worst day' tile"""
    base = 900
    # trampoline
    line(d, [(250, base - 80), (250, base), (830, base), (830, base - 80)], draw(t, .1, .5), WHITE, 6)
    # membrane sag
    ball_y = 330
    # ball physics: drop, bounce, bounce, bounce ... with sag at impact
    g = 2200.0
    T0 = .5
    y = ball_y
    if t > T0:
        tt = t - T0
        h0 = base - 60 - ball_y
        tf = math.sqrt(2 * h0 / g)
        e = .86
        k = 0
        rem = tt
        v = 0
        if rem < tf:
            y = ball_y + .5 * g * rem * rem
        else:
            rem -= tf
            vimp = g * tf
            vv = vimp * e
            while True:
                ta = 2 * vv / g
                if rem < ta:
                    y = base - 60 - (vv * rem - .5 * g * rem * rem)
                    break
                rem -= ta
                vv *= e
    sag = 0
    if t > T0 and y > base - 70:
        sag = 40
    line(d, [(250, base - 80), (540, base - 80 + sag), (830, base - 80)], draw(t, .2, .5), WHITE, 6)
    # coils underneath
    for xx in (280, 540, 800):
        coil(d, xx, base - 80 + (sag if xx == 540 else 0) * .5, base + 160, 4, 16, SOFT, 3)
    d.ellipse([CX - 44, y - 44, CX + 44, y + 44], fill=col(RED, 1))
    # worst day tile floating down
    if t > 1.0:
        yy = fall(t, 1.0, -120, 420, .7)
        calendar(d, 860, yy, 1.0, ("WORST", "DAY"), pop(t, 1.0), True)
    txt(d, CX, 250, "REMEMBER THE TRAMPOLINE", 38, pop(t, .2), WHITE)
