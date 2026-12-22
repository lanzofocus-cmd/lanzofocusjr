"""Glowing stick figure on a trampoline, black background, big word-synced headlines (the user's TikTok reference style).
Each scene is f(d, t, dur); `scene(fn, line, chunks, times)` adds headlines that appear exactly when their words are spoken.
chunks = [(start word index, small lead-in, BIG TEXT, colour)]."""
import math
from render import W, H, WHITE, col, clamp, lerp, font
from infokit import CX, RED, DIM, SOFT, pop, dust

GOLD = (255, 214, 84, 255)


def _wrap(d, text, f, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=f) > width:
            out.append(cur); cur = w
        else:
            cur = t
    return out + [cur]


def headline(d, small, big, c, age):
    a = clamp(age / .12)
    if a <= 0:
        return
    y = 330
    if small:
        d.text((CX, y - 70), small, font=font(46, True), fill=col(WHITE, a), anchor="mm")
    if not big:
        return
    size = int(lerp(132, 108, clamp(age / .16)))
    f = font(size, True)
    lines = _wrap(d, big, f, 940)
    while len(lines) > 2 and size > 62:
        size -= 8; f = font(size, True); lines = _wrap(d, big, f, 940)
    for i, ln in enumerate(lines):
        d.text((CX, y + 40 + i * size * 1.08), ln, font=f, fill=col(c, a), anchor="mm")


def L(d, a, b, c=WHITE, w=20):
    d.line([a, b], fill=c, width=w)
    for p in (a, b):
        d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)


def fig(d, x, y, pose="stand", c=WHITE, s=1.0, k=0.0):
    """x,y = feet. pose: stand | cheer | shrug | slump | phone | sit | fly"""
    P = lambda dx, dy: (x + dx * s, y + dy * s)
    hip, neck, head = P(0, -130), P(0, -250), P(0, -310)
    if pose == "slump":
        hip, neck, head = P(-14, -125), P(10, -232), P(44, -268)
    if pose == "sit":
        hip, neck, head = P(0, -60), P(0, -180), P(0, -240)
    W_ = max(6, int(22 * s))
    L(d, hip, neck, c, W_)
    r = 44 * s
    d.ellipse([head[0] - r, head[1] - r, head[0] + r, head[1] + r], fill=c)
    sh = (neck[0], neck[1] + 18 * s)
    arms = {"stand": [(-50, -150), (50, -150)], "cheer": [(-105, -335), (105, -335)], "shrug": [(-120, -230), (120, -230)],
            "slump": [(-10, -105), (30, -108)], "phone": [(-45, -140), (90, -240)], "sit": [(-125, -250), (125, -250)], "fly": [(-60, -370), (60, -370)]}[pose]
    for hx, hy in arms:
        h = P(hx, hy)
        if pose == "sit":
            h = (h[0], h[1] + math.sin(k * 3 + hx) * 8)
        el = ((sh[0] + h[0]) / 2 + (18 if hx > 0 else -18) * s, (sh[1] + h[1]) / 2 + 18 * s)
        L(d, sh, el, c, W_); L(d, el, h, c, W_)
    legs = [(-48, 0), (48, 0)] if pose != "sit" else [(-85, -40), (85, -40)]
    for fx, fy in legs:
        f_ = P(fx, fy)
        if pose == "sit":
            kn = P(fx * .7, 25)
        else:
            kn = ((hip[0] + f_[0]) / 2, (hip[1] + f_[1]) / 2)
        L(d, hip, kn, c, W_); L(d, kn, f_, c, W_)
    return head


def net(d, cx, cy, depth, c=WHITE, rx=390, ry=66, a=1.0):
    """funnel trampoline: rim ellipse at cy, mat lines dipping to cy + depth."""
    for i in range(30):
        th = i / 30 * 2 * math.pi
        x0, y0 = cx + rx * math.cos(th), cy + ry * math.sin(th)
        pts = []
        for k in range(15):
            u = k / 14
            pts.append((lerp(x0, cx + 26 * math.cos(th), u), lerp(y0, cy + depth + 8 * math.sin(th), u ** .55)))
        d.line(pts, fill=col(c, .55 * a), width=3)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=col(c, a), width=9)


def bubble(d, cx, cy, text, c=WHITE, a=1.0):
    if a <= .01:
        return
    f = font(54, True)
    w = d.textlength(text, font=f) / 2 + 40
    d.rounded_rectangle([cx - w, cy - 56, cx + w, cy + 56], 44, outline=col(c, a), width=7)
    d.polygon([(cx - 30, cy + 54), (cx + 12, cy + 54), (cx - 38, cy + 104)], fill=col(c, a))
    d.text((cx, cy), text, font=f, fill=col(c, a), anchor="mm")


def card(d, cx, cy, text, c=WHITE, a=1.0, size=52, w=None):
    if a <= .01:
        return
    f = font(size, True)
    w = w or d.textlength(text, font=f) / 2 + 42
    d.rounded_rectangle([cx - w, cy - 58, cx + w, cy + 58], 22, fill=(8, 8, 10, int(255 * clamp(a))), outline=col(c, a), width=7)
    d.text((cx, cy), text, font=f, fill=col(c, a), anchor="mm")


def cross(d, cx, cy, r, p):
    if p > 0:
        L(d, (cx - r, cy - r), (lerp(cx - r, cx + r, p), lerp(cy - r, cy + r, p)), RED, 18)
        L(d, (cx + r, cy - r), (lerp(cx + r, cx - r, p), lerp(cy - r, cy + r, p)), RED, 18)


def ground(d, y=1150):
    d.line([(90, y), (990, y)], fill=col(WHITE, .7), width=5)


def scene(fn, line, chunks, times=None, shake=()):
    n = len(line.split())

    def s(d, t, dur):
        T = [times[i][1] if times and len(times) == n else dur * .8 * i / n for i in range(n)]
        dust(d, t)
        fn(d, t, dur, T)
        cur = None
        for wi, small, big, c in chunks:
            if t >= T[wi] - .05:
                cur = (small, big, c, t - T[wi] + .05)
        if cur:
            headline(d, *cur)
    s.__name__ = getattr(fn, "__name__", "s")
    return s


# ---------------------------------------------------------------- the story, one function per spoken line
def sc_you(d, t, dur, T):
    a = clamp((t - T[-2]) / .2)          # "Don't scroll": a thumb-scroll indicator
    if a > 0:
        y = 820 + (t * 260 % 260)
        d.rounded_rectangle([CX - 70, 780, CX + 70, 1100], 70, outline=col(WHITE, a), width=8)
        d.ellipse([CX - 26, y - 26, CX + 26, y + 26], fill=col(WHITE, a))
        cross(d, CX, 940, 150, clamp((t - T[-1] - .1) / .25))
    else:
        fig(d, CX, 1150, "stand", s=1.2)
        ground(d)


def sc_plans(d, t, dur, T):
    ground(d)
    now = t >= T[8] - .05
    fig(d, 380, 1150, "slump" if now else "cheer", DIM if now else WHITE, 1.25)
    card(d, 730, 800 + (30 if now else 0), "SURVIVE" if now else "BIG PLANS", RED if now else WHITE, pop(t, T[8] if now else .2), 60)


def sc_read(d, t, dur, T):
    ground(d)
    now = t >= T[5] - .05
    fig(d, 330, 1150, "slump" if now else "phone", DIM if now else WHITE, 1.25)
    if not now:
        bubble(d, 690, 780, "hey!! u free?", WHITE, pop(t, T[3]))
    else:
        bubble(d, 690, 780, "you good?", DIM, pop(t, T[5]))
        card(d, 690, 990, "Read 9:41", RED, pop(t, T[10]), 48)


def sc_say(d, t, dur, T):
    ground(d)
    now = t >= T[6] - .05
    fig(d, CX - 120, 1150, "shrug" if now else "cheer", DIM if now else WHITE, 1.3)
    bubble(d, 720, 720, "maybe later..." if now else "WATCH ME.", DIM if now else GOLD, pop(t, T[9] if now else T[4]))


def sc_sink(d, t, dur, T):
    w, m, me = T[1], T[6], T[12]
    depth = 60 + 130 * pop(t, w, .5) + 130 * pop(t, m, .5) + 150 * pop(t, me, .5)
    cy = 780
    net(d, CX, cy, depth)
    fig(d, CX, cy + depth + 20, "sit", WHITE, .85, t)
    lab = "WHO I AM NOW" if t >= me else ("1 BAD MONTH" if t >= m else "1 BAD WEEK")
    card(d, CX, cy + depth - 270, lab, RED, pop(t, me if t >= me else (m if t >= m else w)), 50)


def sc_not(d, t, dur, T):
    net(d, CX, 780, 470, GOLD)
    k = pop(t, T[1], .4)
    fig(d, CX, 1270, "sit", WHITE, .85, t)
    card(d, CX, 980, "WHO I AM NOW", DIM, 1 - k * .7, 50)
    cross(d, CX, 980, 120, clamp((t - T[1]) / .22))


def sc_tramp(d, t, dur, T):
    deep, hard = T[8], T[13]
    cy = 800
    if t < hard:
        depth = 90 + 110 * clamp((t - T[2]) / .5) + 290 * clamp((t - deep) / max(.4, hard - deep)) ** 1.3
        c = GOLD if t >= deep else WHITE
        net(d, CX, cy, depth, c)
        fig(d, CX, cy + depth + 20, "sit", c, .85, t)
    else:
        e = t - hard
        net(d, CX, cy, -80 * math.sin(e * 16) * math.exp(-e * 4) + 40, GOLD)
        y = cy + 480 - 1600 * min(e, .45) ** 1 + 0 * e
        y = max(y, 1080 - 60 * clamp((e - .1) / .5))
        for i in range(10):
            d.line([(CX - 60 + i * 13, y + 20), (CX - 60 + i * 13, y + 150 + (i * 73 % 190))], fill=col(GOLD, .7 * max(0, 1 - e * .5)), width=7)
        fig(d, CX, y, "fly", GOLD, .9)


def sc_monday(d, t, dur, T):
    if t < T[5] - .05:
        card(d, CX, 800, "MONDAY", WHITE, pop(t, T[4]), 96, 260)
        cross(d, CX, 800, 130, clamp((t - T[4] - .35) / .25))
        ground(d)
        fig(d, CX, 1150, "stand", s=.9)
        return
    for i, (lab, wi) in enumerate((("GET UP", 5), ("REPLY TO THEM", 7), ("OPEN THAT BOOK", 11))):
        a = pop(t, T[wi])
        card(d, CX, 650 + i * 170, lab, GOLD if a > .9 else WHITE, a, 58, 340)
    ground(d, 1230)
    fig(d, 150, 1230, "cheer" if t > T[11] + .3 else "stand", s=.7)


def sc_bounce(d, t, dur, T):
    cy = 1010
    ph = abs(math.sin(t * 3.4))
    depth = 40 + 190 * max(0, 1 - ph * 3)
    net(d, CX, cy, depth, GOLD)
    y = cy + depth + 10 - ph * 200
    fig(d, CX, y, "cheer" if ph > .5 else "sit", GOLD, .85, t)
