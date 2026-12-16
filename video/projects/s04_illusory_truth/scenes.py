"""YOUR BRAIN DOESN'T ALWAYS KNOW WHAT'S TRUE — 9:16 Short, bespoke film.

Format 1080x1920, 30 fps. Captions sit at y~1160-1540 (above the bottom UI of Shorts/Reels), nothing important
within 130 px of the right edge below y=900, watermark top-left.
Science (verified before writing): the illusory truth effect (Hasher, Goldstein & Toppino, 1977; processing-fluency
account, Dechene et al. 2010 meta-analysis; holds even against prior knowledge, Fazio et al. 2015). The truth/evidence
bars in the experiment scene are an ILLUSTRATION and carry no numbers.
"""
import math, random
from render import (W, H, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, person, dashed_person, dashed,
                    pill, label, caption, font, s_follow)
import render as R
from kit import ftext

FORMAT = "9:16"
TITLE = ("YOUR BRAIN DOESN'T", "ALWAYS KNOW WHAT'S TRUE")
OUTPUT = "334_Your_Brain_Doesnt_Always_Know_Whats_True_9x16.mp4"
MUSIC = "twofaced"
INTRO = 2.6            # cold open: 2.6 s of pure mystery (the statue, the sky) BEFORE any narration
SILENT_SECONDS = 1.8   # the end card
DROP_LINE = 16         # "Ask what actually proves it."
SILENCE = (11, 11)     # the mirror cracks: sudden silence
FOLLOW_SUB = ("FOR DAILY MOTIVATION TO", "BECOME 1% BETTER.")
PAUSES = {i: 0.35 for i in range(17)}
PAUSES.update({11: 0.6, 14: 0.5, 16: 0.3})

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


def bar(d, x0, x1, y, h, v, a, fill=WHITE, outline=GREY):
    d.rounded_rectangle([x0, y - h / 2, x1, y + h / 2], int(h / 2), outline=col(outline, a), width=3)
    if v > 0.02:
        d.rounded_rectangle([x0 + 4, y - h / 2 + 4, x0 + 4 + (x1 - x0 - 8) * clamp(v), y + h / 2 - 4], max(2, int(h / 2) - 4), fill=col(fill, a))


def glow(d, x, y, r, c, a, layers=10):
    for i in range(layers):  # alpha grows toward the centre (pixels are overwritten, not blended)
        k = 1 - i / layers
        d.ellipse([x - r * k, y - r * k * 0.8, x + r * k, y + r * k * 0.8], fill=col(c, a * 0.2 * (i + 1) / layers))


# ------------------------------------------------------------------ the statue city (scene 0-2)
F = 900.0
STAT = [(X, Z) for Z in range(19, 84, 5) for X in range(-48, 49, 6)]
STAT.sort(key=lambda p: p[1] + abs(p[0]) * 0.6)
HS = 4.4  # statue height in world units


def proj(X, Z, h, hz):
    return CX + X * F / Z, hz + h * F / Z


def statue(d, x, gy, hpx, a, glow_a=0.0):
    s = hpx / 126.0
    if glow_a > 0:
        glow(d, x, gy - hpx * 0.5, hpx * 0.9, GOLD, a * glow_a, 6)
    person(d, x, gy, s, a, GOLD)


def cam(k):
    return lerp(1.7, 11.0, k), lerp(790, 430, k)


def city(d, t, dur, k, n_vis, a=1.0, speaking=True, char=True, shake=0.0, t_char=0.0, low=None):
    h, hz = cam(k)
    if low is not None:  # low, heroic camera for the cold open
        h = low
    # sky: clearly blue
    for i in range(30):
        y = i * (hz / 30)
        d.rectangle([0, y, W, y + hz / 30 + 1], fill=col(BLUE, a * 0.5 * (i / 30) ** 0.9))
    rnd = random.Random(7)
    for i in range(36):
        x, y = rnd.uniform(0, W), rnd.uniform(200, max(260, hz - 40))
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col(WHITE, a * (0.35 + 0.25 * math.sin(t * 2 + i))))
    # skyline along the horizon
    rb = random.Random(21)
    bx = -10
    while bx < W + 10:
        bw, bh_ = rb.randint(40, 90), rb.randint(70, 250) * (1.0 - 0.3 * k)
        d.rectangle([bx, hz - bh_, bx + bw, hz], fill=col(WHITE, a * 0.05), outline=col(WHITE, a * 0.3), width=2)
        for wy in range(int(hz - bh_ + 14), int(hz - 10), 26):
            for wx in range(int(bx + 10), int(bx + bw - 10), 18):
                if rb.random() < 0.35:
                    d.rectangle([wx, wy, wx + 6, wy + 9], fill=col(GOLD, a * 0.6))
        bx += bw + rb.randint(0, 8)
    # ground grid
    polyline(d, [(0, hz), (W, hz)], a, col(WHITE, 0.3), 2)
    for Z in (10, 14, 19, 26, 36, 50, 70):
        y = hz + h * F / Z
        if 0 < y < H:
            d.line([(0, y), (W, y)], fill=col(WHITE, a * 0.07), width=2)
    for X in range(-60, 61, 12):
        d.line([(CX + X * F / 7, hz + h * F / 7), (CX + X * F / 90, hz + h * F / 90)], fill=col(WHITE, a * 0.07), width=2)
    # statues far -> near
    vis = STAT[:n_vis]
    for X, Z in sorted(vis, key=lambda p: -p[1]):
        x, gy = proj(X, Z, h, hz)
        hpx = HS * F / Z
        if -60 < x < W + 60 and -50 < gy - hpx and gy - hpx < H:
            statue(d, x + shake * math.sin(X * 3 + t * 40), gy, hpx, a)
    # the big central statue
    x, gy = proj(0, 9.5, h, hz)
    hpx = HS * 1.15 * F / 9.5
    if gy < 1250:
        statue(d, x, gy, hpx, a, glow_a=1.0)
    d.rectangle([x - 70 * hpx / 500, gy - 2, x + 70 * hpx / 500, gy + 14 * hpx / 500], fill=col(GOLD, a * 0.7))
    # the small character walking in
    if char:
        wz = lerp(7.4, 8.7, clamp(t_char / 2.4))
        cx_, cy_ = proj(1.9, wz, h, hz)
        ch = 1.7 * F / wz
        walk = t_char < 2.4
        person(d, cx_, cy_ - (7 * abs(math.sin(t_char * 8)) if walk else 0), ch / 126.0, a, WHITE)
        if not walk:  # looks up at the sky, arm raised
            polyline(d, [(cx_ + 10, cy_ - ch * 0.5), (cx_ + 60 * ch / 255, cy_ - ch * 1.0)], a, WHITE, 7)
    d.rectangle([0, 1112, W, H], fill=(0, 0, 0, 0))  # nothing below the stage (captions live there)
    return x, gy, hpx


def bubble_gold(d, x, y, text, a):
    f = font(44)
    w = f.getlength(text) / 2 + 40
    d.rounded_rectangle([x - w, y - 46, x + w, y + 46], 26, fill=(0, 0, 0, int(230 * a)), outline=col(GOLD, a), width=5)
    d.polygon([(x - 16, y + 44), (x + 16, y + 44), (x, y + 72)], fill=col(GOLD, a))
    d.text((x, y), text, font=f, fill=col(GOLD, a), anchor="mm")


def city_scene(d, T, total, hook=False):
    """One continuous shot: T runs from 0 (cold open) through scene 0; `total` is the length of the whole shot."""
    k = 0.0 if hook else ease((T - 3.2) / max(0.5, total - 3.2 - 0.4)) ** 1.3
    frac = clamp((T - 1.6) / max(0.5, total - 1.6 - 0.3))
    n = int(len(STAT) * frac ** 1.8)
    low = lerp(0.8, 1.7, ease(T / 2.6)) if hook else None
    x, gy, hpx = city(d, T, total, k, n, t_char=T, low=low)
    if 0.9 < T < total - 1.7:  # the statue speaks (and repeats)
        ay = ramp(T, 0.9, 0.2) * (1 - ramp(T, total - 2.2, 0.4))
        rep_ = 1.0 + 0.04 * math.sin(T * 14) if T > 1.7 else 1.0
        bubble_gold(d, x, gy - hpx - 80, "THE SKY IS GREEN.", ay * min(1, rep_))
        if T > 1.7:
            for i in range(3):
                q = ((T - 1.7) * 0.9 + i / 3) % 1
                r = 80 + 300 * q
                d.ellipse([x - r, gy - hpx * 0.5 - r * 0.6, x + r, gy - hpx * 0.5 + r * 0.6], outline=col(GOLD, 0.35 * (1 - q)), width=3)
    if not hook:
        q = ramp(T, total - 1.7, 0.3)
        if q > 0:
            w = 430
            d.rounded_rectangle([CX - w, 262, CX + w, 372], 30, fill=(0, 0, 0, int(220 * q)), outline=col(WHITE, q), width=4)
            tx(d, CX, 317, "WOULD YOU BELIEVE IT?", 56, q)
    return x, gy, hpx


def s_cold_open(d, T, dur):
    city_scene(d, T, 5.0, hook=True)
    f = clamp(1 - T / 0.18)  # the first frame hits like a door slamming
    if f > 0:
        d.rectangle([0, 0, W, H], fill=col(WHITE, 0.7 * f))


def sc_city(d, t, dur):
    city_scene(d, t + INTRO, dur + INTRO)


def sc_freeze(d, t, dur):  # "And the strange part?" — everything freezes
    city(d, 9, dur, 1.0, len(STAT), char=False)
    f = clamp(1 - t / 0.35)
    if f > 0:
        d.rectangle([0, 0, W, H], fill=col(WHITE, 0.55 * f))
    for i in range(10):  # hairline cracks start to run through the statues
        rnd = random.Random(i)
        x0, y0 = rnd.uniform(100, 980), rnd.uniform(420, 900)
        pts = [(x0, y0)]
        for j in range(4):
            pts.append((pts[-1][0] + rnd.uniform(-40, 40), pts[-1][1] + rnd.uniform(10, 50)))
        polyline(d, pts, ramp(t, 0.2 + i * 0.05, 0.4), WHITE, 3)


# ------------------------------------------------------------------ letters -> brain
BRAIN_C = (CX, 700)
BRAIN_S = 2.2
_circles = [(-60, -30, 70), (10, -60, 75), (80, -20, 65), (-40, 40, 60), (50, 45, 60)]


def brain_points(n=300):
    cx, cy = BRAIN_C
    pts = []
    for (dx, dy, r) in _circles:
        for q in range(70):
            ang = q / 70 * 2 * math.pi
            x, y = dx + r * math.cos(ang), dy + r * math.sin(ang)
            if any(math.hypot(x - ox, y - oy) < orr * 0.97 for (ox, oy, orr) in _circles if (ox, oy, orr) != (dx, dy, r)):
                continue
            pts.append((cx + x * BRAIN_S, cy + y * BRAIN_S))
    for q in range(26):  # the fissure down the middle
        pts.append((cx + 10 * BRAIN_S, cy + (-115 + q * 8) * BRAIN_S))
    for xb in (-62, -22, 42, 92):  # wavy folds
        for q in range(15):
            pts.append((cx + (xb + 11 * math.sin(q * 0.95 + xb)) * BRAIN_S, cy + (-70 + q * 11 + (xb % 7)) * BRAIN_S))
    rnd = random.Random(3)
    rnd.shuffle(pts)
    return pts[:n]


BRAIN_PTS = brain_points()
LETTERS = "THESKYISGREEN"


def letters(d, t, dur, p_fn, a=1.0):
    rnd = random.Random(11)
    h, hz = cam(1.0)
    starts = []
    for X, Z in STAT:
        x, gy = proj(X, Z, h, hz)
        starts.append((x, gy - HS * F / Z * 0.5))
    f = font(28)
    for i, (tx_, ty_) in enumerate(BRAIN_PTS):
        sx, sy = starts[i % len(starts)]
        sx += rnd.uniform(-20, 20)
        sy += rnd.uniform(-20, 20)
        delay = rnd.uniform(0, 0.9)
        p = p_fn(t, delay)
        e = ease(p)
        swirl = 70 * math.sin(math.pi * p) * (1 if i % 2 else -1)
        x = lerp(sx, tx_, e) + swirl * 0.6
        y = lerp(sy, ty_, e) + swirl
        c = tuple(int(lerp(GOLD[j], 255, e)) for j in range(3)) + (255,)
        d.text((x, y), LETTERS[i % len(LETTERS)], font=f, fill=col(c, a * (0.55 + 0.45 * e)), anchor="mm")


def sc_letters(d, t, dur):  # "Your brain can do this without you even noticing."
    st = ease(t / 0.7)
    city(d, 9, dur, 1.0, len(STAT), a=1 - st, char=False)
    glow(d, BRAIN_C[0], BRAIN_C[1], 420, GOLD, ease((t - 1.0) / 1.5) * 0.7, 10)
    letters(d, t, dur, lambda tt, dl: clamp((tt - 0.3 - dl) / (dur * 0.55)))


def sc_effect(d, t, dur):  # "Psychologists call it the illusory truth effect."
    br = 1 + 0.015 * math.sin(t * 3)
    glow(d, BRAIN_C[0], BRAIN_C[1], 420, GOLD, 0.7, 10)
    letters(d, t, dur, lambda tt, dl: 1.0)
    for i in range(6):  # the phrase repeating around it
        ang = t * 0.5 + i * math.pi / 3
        x = CX + 370 * math.cos(ang)
        y = BRAIN_C[1] + 335 * math.sin(ang)
        a = 0.5 + 0.4 * math.sin(t * 2 + i)
        tx(d, x, y, "SKY IS GREEN", 26, a * ramp(t, 0.2, 0.4), GOLD)
    q = ramp(t, 0.3, 0.5)
    tx(d, CX, 262, "THE ILLUSORY", 76, q)
    tx(d, CX, 346, "TRUTH EFFECT", 76, ramp(t, 0.6, 0.5), GOLD)
    polyline(d, [(CX - 330, 392), (CX + 330, 392)], ramp(t, 0.9, 1.0), col(GOLD, 0.8), 4)


# ------------------------------------------------------------------ the experiment
def screen(d, y0, tag, a, repeated=False, t=0.0):
    x0, x1 = 90, 990
    d.rounded_rectangle([x0, y0, x1, y0 + 110], 18, fill=col(WHITE, a * 0.05), outline=col(WHITE, a), width=5)
    pill(d, x0 + 130, y0 + 55, tag, a, 30)
    for i, wd in enumerate((420, 330, 380)):
        yy = y0 + 28 + i * 27
        d.rounded_rectangle([x0 + 290, yy, x0 + 290 + wd, yy + 12], 6, fill=col(WHITE, a * 0.35))
    if repeated:  # a counter blinking: it keeps being shown
        for i in range(3):
            on = 0.35 + 0.65 * (math.sin(t * 6 - i * 1.2) > 0)
            d.ellipse([x1 - 40 - i * 0, y0 + 24 + i * 28 - 8, x1 - 24, y0 + 24 + i * 28 + 8], fill=col(GOLD, a * on))


def sc_experiment(d, t, dur):
    d.rounded_rectangle([50, 235, 1030, 1100], 30, outline=col(WHITE, 0.12), width=2)
    pill(d, CX, 285, "EXPERIMENT (ILLUSTRATION)", ramp(t, 0.1, 0.3), 28, inverted=False)
    a1, a2 = ramp(t, 0.3, 0.4), ramp(t, 0.5, 0.4)
    yA, yB = 330, 735
    screen(d, yA, "NEW", a1)
    screen(d, yB, "REPEATED", a2, True, t)
    for y0, a, vt, tt in ((yA, a1, 0.38, 1.3), (yB, a2, 0.76, 3.4)):
        tx(d, 90, y0 + 140, "TRUTH RATING", 32, a * 0.9, SOFT, "lm")
        bar(d, 90, 930, y0 + 178, 30, vt * ease((t - tt) / 1.2), a, GOLD)
        tx(d, 90, y0 + 220, "EVIDENCE", 32, a * 0.9, SOFT, "lm")
        bar(d, 90, 930, y0 + 258, 30, 0.22, a, SOFT)
        if t > 5.5:
            tx(d, 930, y0 + 220, "UNCHANGED", 28, ramp(t, 5.5, 0.4), WHITE, "rm")
    look = 0 if t < 3.0 else 1
    person(d, CX, 715, 0.95, 1)
    tx(d, CX + 110, 650, "?", 56, 0.7)
    tgt = yA + 280 if look == 0 else yB - 14
    dashed(d, [(CX - 30, 590), (CX - 150, tgt - (30 if look == 0 else 0))], col(WHITE, 0.7), 3, 12, 9)
    q = ramp(t, dur - 2.2, 0.4)
    if q > 0:
        d.rounded_rectangle([CX - 420, 1018, CX + 420, 1092], 26, fill=(0, 0, 0, int(230 * q)), outline=col(GOLD, q), width=4)
        tx(d, CX, 1055, "REPEATED ≠ VERIFIED", 50, q, GOLD)


# ------------------------------------------------------------------ why: easy vs hard to process
def sc_pathways(d, t, dur):
    pill(d, CX, 330, "UNFAMILIAR", 1, 30, inverted=False)
    ys = (410, 520, 630)
    xl, xr = 190, 890
    pts = [(xl, ys[0]), (xr, ys[0]), (xr, ys[1]), (xl, ys[1]), (xl, ys[2]), (xr, ys[2])]
    d.line([(300, 465), (1010, 465)], fill=col(WHITE, 0.7), width=6)   # maze walls, gaps alternate
    d.line([(70, 575), (780, 575)], fill=col(WHITE, 0.7), width=6)
    d.rectangle([60, 350, 1020, 690], outline=col(WHITE, 0.25), width=3)
    polyline(d, pts, 1, col(WHITE, 0.3), 4)
    pill(d, CX, 790, "FAMILIAR", 1, 30)
    for i, al in enumerate((0.05, 0.1, 0.2)):
        d.rounded_rectangle([60, 850 + i * 8, 1020, 910 - i * 8], 30, fill=col(GOLD, al))
    polyline(d, [(xl, 880), (xr, 880)], 1, GOLD, 6)
    sp = 700.0
    L = 700 * 3 + 220
    d1 = clamp((t - 0.3) * sp / L)
    pos = d1 * L
    seg = [700, 110, 700, 110, 700]
    x, y = pts[-1]
    for i, sl in enumerate(seg):
        if pos <= sl:
            x = lerp(pts[i][0], pts[i + 1][0], pos / sl)
            y = lerp(pts[i][1], pts[i + 1][1], pos / sl)
            break
        pos -= sl
    pill(d, x, y, "THE SKY IS GREEN", 1, 22)
    d2 = clamp((t - 0.3) * sp / 700)
    pill(d, lerp(xl, xr, ease(d2)), 880, "THE SKY IS GREEN", 1, 22)
    if d2 >= 1:
        tx(d, CX, 975, "EASY TO PROCESS", 42, ramp(t, 1.4, 0.3), GOLD)
    if d1 >= 1:
        tx(d, CX, 735, "HARD TO PROCESS", 42, ramp(t, 3.4, 0.3), SOFT)


def sc_meters(d, t, dur):
    p = ease((t - 0.3) / (dur * 0.65))
    tx(d, 90, 400, "FAMILIARITY", 50, 1, GOLD, "lm")
    bar(d, 90, 930, 480, 54, lerp(0.12, 0.94, p), 1, GOLD)
    tx(d, 90, 640, "EVIDENCE", 50, 1, SOFT, "lm")
    bar(d, 90, 930, 720, 54, 0.2, 1, SOFT)
    tx(d, 930, 640, "NO CHANGE", 36, ramp(t, 1.2, 0.4), WHITE, "rm")
    # the mistake: familiarity treated as proof
    person(d, CX - 250, 1060, 1.0, 1)
    k = ramp(t, dur * 0.55, 0.5)
    dashed(d, [(CX - 210, 975), (400, 800), (420, 530)], col(GOLD, 0.8 * k), 4, 12, 9)
    if k > 0:
        d.rounded_rectangle([CX - 40, 930, CX + 330, 1040], 28, fill=(0, 0, 0, int(230 * k)), outline=col(GOLD, k), width=5)
        tx(d, CX + 145, 985, "✓ TRUE?", 56, k, GOLD)


# ------------------------------------------------------------------ the mirror room
PANELS = [(c, r) for r in range(3) for c in range(2)]
PHRASES = [["I'M NOT GOOD", "ENOUGH."], ["I ALWAYS", "FAIL."], ["I CAN'T", "DO THIS."]]


def panel_rect(i):
    c, r = PANELS[i]
    cx = 290 if c == 0 else 790
    cy = 390 + r * 260
    return cx, cy, 400, 220


def mirror_wall(d, t, stage, a=1.0, text_a=1.0, crack=0.0, crack_i=2, arm=0.0, bright=1.0):
    for i in range(6):
        cx, cy, w, h = panel_rect(i)
        d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 14, fill=col(WHITE, a * 0.04), outline=col(WHITE, a * 0.85), width=5)
        d.line([(cx - w / 2 + 40, cy - h / 2 + 12), (cx - w / 2 + 110, cy + h / 2 - 12)], fill=col(WHITE, a * 0.12), width=3)
        person(d, cx, cy + h / 2 - 10, 0.55, a * 0.6, DIMW)
        k = i % 3  # phrase index
        if k < stage:
            ta, big = 1.0, stage - k
        elif k == stage:
            first = i < 3
            tt = t - (0.3 if first else 0.9)
            ta, big = ramp(tt, 0, 0.25), 0
        else:
            continue
        ta *= text_a
        if ta <= 0.01:
            continue
        size = int(34 + 7 * big + 3 * math.sin(t * 5 + i))
        for j, ln in enumerate(PHRASES[k]):
            yy = cy - 44 + j * (size + 6)
            d.text((cx, yy), ln, font=font(size), fill=col(RED, a * ta * bright), anchor="mm")
    # crack
    if crack > 0:
        cx, cy, w, h = panel_rect(crack_i)
        rnd = random.Random(5)
        for b in range(7):
            ang = b * 0.9 + 0.3
            pts = [(cx + 6 * b - 18, cy - 6)]
            for j in range(5):
                pts.append((pts[-1][0] + math.cos(ang + rnd.uniform(-0.5, 0.5)) * 55, pts[-1][1] + math.sin(ang + rnd.uniform(-0.5, 0.5)) * 38))
            polyline(d, pts, clamp(crack * 1.4 - b * 0.08), WHITE, 4)
    # the character stands between the two columns, seen from behind
    ch_y = 1090
    person(d, CX, ch_y, 0.85, 1)
    if arm > 0:
        sx, sy = CX - 24, ch_y - 78
        polyline(d, [(sx, sy), (sx - 34 * arm, sy - 4 * arm), (sx - 58 * arm, sy - 18 * arm)], 1, WHITE, 6)


def sc_room(d, t, dur):  # "Now think about the things you tell yourself."
    mirror_wall(d, t, 0, a=ramp(t, 0.1, 0.8))


def make_phrase_scene(stage):
    def sc(d, t, dur):
        mirror_wall(d, t, stage, arm=0.0 if stage < 2 else ease((t - dur * 0.35) / (dur * 0.4)))
    sc.__name__ = f"sc_phrase{stage}"
    return sc


def sc_thought(d, t, dur):  # "Those thoughts aren't automatically true..." — silence, the mirror cracks
    c = ease((t - 0.5) / 1.4)
    fade = 1 - ease((t - 2.6) / 1.6)
    mirror_wall(d, t, 3, text_a=fade, crack=c, crack_i=2, arm=0.0, bright=1.0)
    if t > 2.6:  # shards of the cracked mirror drop away, the rest of the room settles
        cx, cy, w, h = panel_rect(2)
        q = clamp((t - 2.6) / 1.4)
        rnd = random.Random(9)
        for i in range(9):
            sx, sy = cx + rnd.uniform(-170, 170), cy + rnd.uniform(-80, 80)
            s_ = rnd.uniform(18, 40)
            yy = sy + 260 * q * q * rnd.uniform(0.6, 1.2)
            d.polygon([(sx, yy), (sx + s_, yy + s_ * 0.4), (sx + s_ * 0.3, yy + s_)], outline=col(WHITE, 0.8 * (1 - q)))


# ------------------------------------------------------------------ blocks: a mistake is information
GROUND = 1010
BW, BH = 190, 100
TX = 690


def block(d, x, y, ang, a=1.0, c=WHITE, fill=0.07, width=5):
    cs, sn = math.cos(ang), math.sin(ang)
    pts = []
    for dx, dy in ((-BW / 2, -BH / 2), (BW / 2, -BH / 2), (BW / 2, BH / 2), (-BW / 2, BH / 2)):
        pts.append((x + dx * cs - dy * sn, y + dx * sn + dy * cs))
    d.polygon(pts, fill=col(c, a * fill), outline=col(c, a), width=width)


TOWER = [(-18, 0), (6, 1), (-4, 2)]  # x-offsets of the three base blocks: uneven
PILE = [(-150, 0.12), (-30, -0.2), (90, 0.1), (200, -0.08)]  # where the fallen blocks end up (x offset, angle)


def tower_pos(i):
    if i < 3:
        return TX + TOWER[i][0], GROUND - BH / 2 - i * BH
    return TX + 4, GROUND - BH / 2 - 3 * BH


def pile_pos(i):
    return TX + PILE[i][0], GROUND - BH / 2 - 6 * (i % 2), PILE[i][1]


def sc_mistake(d, t, dur):  # "A mistake is evidence that something went wrong."
    polyline(d, [(80, GROUND), (1000, GROUND)], 1, col(WHITE, 0.4), 3)
    topple = clamp((t - 2.0) / 1.0)
    wob = 0.03 * math.sin(t * 18) * clamp((t - 1.4) / 0.6) * (1 - topple)
    for i in range(3):  # the standing blocks
        x, y = tower_pos(i)
        if topple <= 0:
            block(d, x + 40 * wob * (i + 1), y, wob * 0.5)
        else:
            px, py, pa = pile_pos(i)
            e = ease(topple)
            block(d, lerp(x, px, e), lerp(y, py, e) - 90 * math.sin(math.pi * e) * (1 + i * 0.3), pa * e + 0.5 * e * (i + 1) * (1 - e))
    # the fourth block, carried in by the character
    walk = clamp(t / 1.0)
    place = clamp((t - 1.0) / 0.7)
    cxp = lerp(120, 330, ease(walk))
    person(d, cxp, GROUND, 1.3, 1)
    fx, fy = tower_pos(3)
    if topple <= 0:
        bx = lerp(cxp + 30, fx + 40 * wob * 4, ease(place))
        by = lerp(GROUND - 250, fy, ease(place))
        block(d, bx, by, wob * 0.8)
        polyline(d, [(cxp + 44, GROUND - 130), (bx - 60, by + 30)], 1, WHITE, 7)
    else:
        px, py, pa = pile_pos(3)
        e = ease(topple)
        block(d, lerp(fx, px, e), lerp(fy, py, e) - 130 * math.sin(math.pi * e), pa * e + 0.7 * e * (1 - e))
    q = ramp(t, 2.9, 0.3)
    if q > 0:
        pill(d, TX, 480, "SOMETHING WENT WRONG", q, 32, inverted=False)


def sc_learn(d, t, dur):  # "It's not evidence that you'll always get it wrong."
    polyline(d, [(80, GROUND), (1000, GROUND)], 1, col(WHITE, 0.4), 3)
    study = 1 - ramp(t, 1.3, 0.4)
    for i in range(4):  # the toppled pile (leaves as they get rebuilt)
        px, py, pa = pile_pos(i)
        order = (1.4, 1.8, 2.2, 2.6)[i]
        e = ease((t - order) / 0.6)
        # rebuilt: a wider, even base and one block fewer to balance
        targets = [(TX - 100, GROUND - BH / 2), (TX + 100, GROUND - BH / 2), (TX, GROUND - BH * 1.5), (TX, GROUND - BH * 2.5)]
        tx_, ty_ = targets[i]
        x = lerp(px, tx_, e)
        y = lerp(py, ty_, e) - 120 * math.sin(math.pi * clamp(e))
        block(d, x, y, lerp(pa, 0.0, e), 1)
    # the character studies what went wrong
    cxp = 330
    person(d, cxp, GROUND, 1.3, 1)
    if study > 0:
        base_x, base_y, _ = pile_pos(0)
        dashed(d, [(base_x + 120 * math.cos(q / 12 * 2 * math.pi), base_y + 80 * math.sin(q / 12 * 2 * math.pi)) for q in range(13)],
               col(RED, ramp(t, 0.2, 0.3) * study), 4, 12, 8)
        pill(d, base_x, base_y - 130, "UNEVEN BASE", ramp(t, 0.4, 0.3) * study, 30, inverted=False)
        polyline(d, [(cxp + 44, GROUND - 130), (base_x - 110, base_y - 50)], ramp(t, 0.3, 0.3) * study, WHITE, 7)
    q = ramp(t, dur - 1.6, 0.4)
    if q > 0:
        tx(d, CX, 300, "A MISTAKE IS NOT", 64, q, WHITE)
        tx(d, CX, 380, "YOUR IDENTITY.", 64, q, GOLD)


# ------------------------------------------------------------------ the way out
VPY = 770


def corridor(d, t, scroll, door, a=1.0, wall_a=1.0, ghost=1.0):
    ZH = 300.0
    for s in (-1, 1):  # wall panels sliding toward the camera
        for k in range(8):
            z = 1.0 + ((k * 0.62 - scroll * 0.9) % 4.96)
            z2 = z + 0.42
            if z < 1.0 or z2 > 6.0:
                continue
            x0, x1 = CX + s * 440 / z, CX + s * 440 / z2
            quad = [(x0, VPY - ZH / z), (x1, VPY - ZH / z2), (x1, VPY + ZH / z2), (x0, VPY + ZH / z)]
            al = a * wall_a * clamp((6 - z) / 3) * clamp((z - 1.0) / 0.4)
            d.polygon(quad, fill=col(WHITE, al * 0.04), outline=col(WHITE, al * 0.8))
            if ghost > 0 and k % 3 == 0:
                ph = PHRASES[(k // 3) % 3]
                tx(d, (x0 + x1) / 2, VPY, ph[0], max(14, int(34 / z)), al * ghost * 0.7, RED)
    for m in range(10):  # floor stripes
        z = 1.0 + ((m * 0.5 - scroll * 0.9) % 5.0)
        y = VPY + ZH / z
        al = a * wall_a * clamp((6 - z) / 3) * 0.35
        d.line([(CX - 440 / z, y), (CX + 440 / z, y)], fill=col(WHITE, al), width=3)
    for s in (-1, 1):
        d.line([(CX + s * 440, VPY + ZH), (CX + s * 440 / 6, VPY + ZH / 6)], fill=col(WHITE, a * wall_a * 0.35), width=3)
        d.line([(CX + s * 440, VPY - ZH), (CX + s * 440 / 6, VPY - ZH / 6)], fill=col(WHITE, a * wall_a * 0.35), width=3)
    # the exit door
    zd = 5.2
    dw, dh = 78 * door, 250 * door
    by = VPY + ZH / zd + 14
    glow(d, CX, by - dh / 2, 340 * door, WARM, 0.9, 12)
    d.rectangle([CX - dw, by - dh, CX + dw, by], fill=col(WARM, 0.9))


def sc_out1(d, t, dur):  # "So the next time your mind tells you who you are..."
    corridor(d, t, t * 0.7, 1.0 + 0.1 * t / dur)
    person(d, CX, 1100 - 7 * abs(math.sin(t * 7.5)), 1.3, 1)


def sc_out2(d, t, dur):  # "Don't automatically believe it."
    corridor(d, t + 3.5, (t + 3.5) * 0.7, 1.2 + 0.15 * t / dur, ghost=1 - 0.7 * t / dur)
    person(d, CX, 1100 - 7 * abs(math.sin(t * 7.5)), 1.3, 1)


def sc_out3(d, t, dur):  # "Ask what actually proves it." — the doors close behind him
    k = ease(t / (dur * 0.9))
    fade = 1 - ease((t - 0.4) / 1.6)
    corridor(d, t + 6, (t + 6) * 0.7 * (1 - k), 1.4 + 0.6 * k, wall_a=fade, ghost=0)
    sy = lerp(1100, 880, k)
    person(d, CX, sy - (7 * abs(math.sin(t * 7.5)) if k < 0.95 else 0), lerp(1.3, 0.8, k), 1, WHITE if k < 0.7 else WARM)


def sc_endcard(d, t, dur):
    a = ramp(t, 0.15, 0.5) * (1 - ramp(t, dur - 0.4, 0.4))
    glow(d, CX, 900, 560, WARM, a * 0.5, 12)
    tx(d, CX, 840, "FAMILIAR DOESN'T", 88, a, WHITE)
    tx(d, CX, 950, "MEAN TRUE.", 110, ramp(t, 0.5, 0.5) * (1 - ramp(t, dur - 0.4, 0.4)), WARM)


def sc_follow(d, t, dur):
    a = ramp(t, 0.1, 0.5)
    pts = [(CX - 38, 440), (CX + 38, 440), (CX + 38, 540), (CX, 515), (CX - 38, 540), (CX - 38, 440)]
    d.polygon(pts, fill=col(WHITE, a * 0.9 * ramp(t, 0.6, 0.4)))
    polyline(d, pts, a, WHITE, 5)
    pill(d, CX, 610, "SAVE IT FOR WHEN YOU DOUBT YOURSELF", a, 30, inverted=False)
    s_follow(d, t, dur)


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
    if not text:
        return fn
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
    ("If I repeat the same lie to you every day, eventually, it might start sounding true.", sc_city, "SAME LIE EVERY DAY TRUE"),
    ("And the strange part?", sc_freeze, "STRANGE"),
    ("Your brain can do this without you even noticing.", sc_letters, "BRAIN NOTICING"),
    ("Psychologists call it the illusory truth effect.", sc_effect, "ILLUSORY TRUTH EFFECT"),
    ("In experiments, people were more likely to rate statements they'd seen before as true—even when those statements had no new evidence supporting them.", sc_experiment, "SEEN BEFORE TRUE NO NEW EVIDENCE"),
    ("Because familiar information is easier for your brain to process.", sc_pathways, "FAMILIAR EASIER PROCESS"),
    ("And sometimes, that feeling of familiarity gets mistaken for truth.", sc_meters, "FAMILIARITY MISTAKEN TRUTH"),
    ("Now think about the things you tell yourself.", sc_room, "YOURSELF"),
    ("\"I'm not good enough.\"", make_phrase_scene(0), "ENOUGH"),
    ("\"I always fail.\"", make_phrase_scene(1), "FAIL"),
    ("\"I can't do this.\"", make_phrase_scene(2), "CAN'T"),
    ("Those thoughts aren't automatically true just because you've heard them a thousand times.", sc_thought, "AUTOMATICALLY TRUE THOUSAND TIMES"),
    ("A mistake is evidence that something went wrong.", sc_mistake, "MISTAKE EVIDENCE WENT WRONG"),
    ("It's not evidence that you'll always get it wrong.", sc_learn, "NOT EVIDENCE ALWAYS"),
    ("So the next time your mind tells you who you are...", sc_out1, "WHO YOU ARE"),
    ("Don't automatically believe it.", sc_out2, "AUTOMATICALLY BELIEVE"),
    ("Ask what actually proves it.", sc_out3, "ACTUALLY PROVES"),
    ("", sc_endcard, None),
    ("Save this for the next time you doubt yourself, and follow LanzoFocus for daily motivation to become 1% better.", sc_follow, None),
]

LINES = [s[0] for s in SPEC]
SCENES = [fn if fn is sc_follow else with_caption(fn, text, acc) for text, fn, acc in SPEC]

HOOK = s_cold_open
