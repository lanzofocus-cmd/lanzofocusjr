"""THE PERSON YOU ALMOST BECAME — bespoke, story-driven film (not the scene kit).

A museum of glass display cases, each holding a frozen version of the same figure: the one who learned the
instrument, started the business, entered the race. He tries something, slips on the uneven first steps of a
staircase and turns away while the stairs keep climbing into the dark. In an empty cinema his first attempt plays
and stops after five minutes. Back in the museum, one empty case opens: inside is a key. It opens the great door
at the end of the hall onto a landscape of paths. The song's drop lands on the final line.
"""
import math
from render import (W, H, CY, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, person, dashed_person,
                    dashed, pill, label, caption, font, s_follow)
from kit import make_caption, headline, ftext

TITLE = ("THE PERSON YOU", "ALMOST BECAME")
OUTPUT = "332_The_Person_You_Almost_Became_16x9.mp4"
MUSIC = "twofaced"
DROP_LINE = 15
SILENCE = (9, 9)  # the cinema: the film stops, and so does the music
PAUSES = {0: 1.0, 1: 0.7, 2: 0.7, 3: 0.9, 5: 1.0, 6: 0.8, 7: 0.9, 8: 0.7, 9: 1.3, 11: 0.8, 12: 1.0, 13: 0.8, 14: 1.3, 15: 0.4}
FOLLOW_SUB = ("FOR DAILY MOTIVATION,", "AND BECOME 1% BETTER EVERY DAY.")

WARM = (255, 204, 150, 255)
DIMW = (170, 170, 170, 255)
VPX, VPY = W / 2, 560


# ------------------------------------------------------------------ the museum
def floor_y(f):
    return VPY + 440 * f


def hall(d, a, s=1.0, n=7, oy=0.0):
    def P(x, y):
        return (W / 2 + (x - W / 2) * s, CY + (y + oy - CY) * s)
    f = 1.0
    for k in range(n):
        x0, x1, y0, y1 = VPX - 900 * f, VPX + 900 * f, VPY - 260 * f, floor_y(f)
        polyline(d, [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1), P(x0, y0)], a, col(WHITE, 0.06 + 0.18 * f), 3)
        f *= 0.68
    for cx, cy in ((VPX - 900, VPY - 260), (VPX + 900, VPY - 260), (VPX - 900, floor_y(1)), (VPX + 900, floor_y(1))):
        polyline(d, [P(cx, cy), P(VPX + (cx - VPX) * 0.05, VPY + (cy - VPY) * 0.05)], a, col(WHITE, 0.15), 2)
    return P


def case(d, P, f, side, a, lit=0.0, who=True, s=1.0, empty_glow=0.0):
    """A glass display case on the hallway floor at depth f, left (-1) or right (+1)."""
    x = VPX + side * 600 * f
    base = floor_y(f)
    w, h = 230 * f, 400 * f
    x0, y0 = P(x - w / 2, base - h)
    x1, y1 = P(x + w / 2, base)
    d.rectangle([x0, y1 - 18 * f * s, x1, y1], fill=col(WHITE, a * (0.25 + 0.5 * lit)))  # plinth
    d.rectangle([x0, y0, x1, y1], fill=col(WHITE, a * (0.03 + 0.12 * lit)), outline=col(WHITE, a * (0.35 + 0.65 * lit)), width=max(2, int(4 * f * s)))
    gx = x0 + (x1 - x0) * 0.2
    d.line([(gx, y0 + 10), (gx + (x1 - x0) * 0.15, y0 + (y1 - y0) * 0.35)], fill=col(WHITE, a * 0.25), width=2)  # glass glint
    if who:
        px, py = P(x, base - 18 * f)
        if lit > 0.5:
            person(d, px, py, 0.85 * f * s, a * lit, DIMW)
        else:
            dashed_person(d, px, py, 0.85 * f * s, a * 0.55, DIMW)
    if empty_glow > 0:
        kx, ky = P(x, base - h * 0.5)
        r = 26 * f * s
        d.ellipse([kx - r * 2.4, ky - r * 2.4, kx + r * 2.4, ky + r * 2.4], fill=col(WARM, empty_glow * 0.12))
        d.ellipse([kx - r, ky - r, kx + r, ky + r], fill=col(WARM, empty_glow * 0.9))


def museum(d, t, a=1.0, lit_one=0.0, all_lit=0.0, s=1.0, oy=0.0, empty=None, empty_glow=0.0):
    P = hall(d, a, s, oy=oy)
    f = 0.95
    k = 0
    for i in range(5):
        for side in (-1, 1):
            lit = all_lit
            if (i, side) == (1, 1):
                lit = max(lit, lit_one)
            is_empty = empty is not None and (i, side) == empty
            case(d, P, f, side, a, lit, who=not is_empty, s=s, empty_glow=empty_glow if is_empty else 0)
            k += 1
        f *= 0.74
    return P


def walker(d, x, base, s, a, t, walking=True, c=WHITE):
    bob = 5 * s * abs(math.sin(t * 6.5)) if walking else 0
    person(d, x, base - bob, s, a, c)


def warm_glow(d, x, y, r, a):
    for i in range(14):
        k = 1.0 - i * 0.065
        d.ellipse([x - r * k * 1.6, y - r * k, x + r * k * 1.6, y + r * k], fill=col(WARM, a * 0.016))


# ------------------------------------------------------------------ close-up display case (the alternate versions)
def big_case(d, t, dur, prop, tag):
    """A glass case filling the left of frame; the version inside moves, then freezes like a photograph."""
    base = 860
    cx, w, h = W / 2 - 230, 560, 520
    freeze = dur * 0.55
    frozen = t >= freeze
    flash = clamp(1 - (t - freeze) / 0.35) if frozen else 0
    d.rectangle([cx - w / 2, base - 24, cx + w / 2, base], fill=col(WHITE, 0.6))
    d.rectangle([cx - w / 2, base - h, cx + w / 2, base], fill=col(WHITE, 0.04 + 0.25 * flash), outline=col(WHITE, 0.9), width=5)
    d.line([(cx - w / 2 + 50, base - h + 20), (cx - w / 2 + 130, base - h + 200)], fill=col(WHITE, 0.25), width=3)
    tm = freeze if frozen else t  # motion stops at the freeze
    c = DIMW if frozen else WHITE
    prop(d, cx, base - 24, tm, c)
    if frozen:  # it becomes a photograph: a thin inner frame snaps in
        m = 22
        d.rectangle([cx - w / 2 + m, base - h + m, cx + w / 2 - m, base - 24 - m], outline=col(WHITE, 0.5 * ramp(t, freeze, 0.2)), width=2)
    pill(d, cx, base - h - 40, tag, ramp(t, 0.2, 0.3), 24)
    # the main figure outside the glass, watching silently
    person(d, W / 2 + 470, base, 1.15, ramp(t, 0.1, 0.3))
    polyline(d, [(W / 2 + 120, base), (W / 2 + 820, base)], 1, col(WHITE, 0.3), 2)


def p_piano(d, x, base, t, c):
    d.rectangle([x - 150, base - 150, x + 110, base - 100], outline=col(c, 1), width=5)
    for i in range(9):
        kx = x - 140 + i * 28
        d.line([(kx, base - 150), (kx, base - 120)], fill=col(c, 0.8), width=3)
    d.line([(x - 140, base - 100), (x - 140, base)], fill=col(c, 1), width=5)
    d.line([(x + 100, base - 100), (x + 100, base)], fill=col(c, 1), width=5)
    person(d, x + 170, base, 1.0, 1, c)
    for side in (0, 1):  # hands play
        hy = base - 160 - 12 * abs(math.sin(t * 9 + side * 1.7))
        polyline(d, [(x + 135, base - 95), (x + 40 - side * 70, hy)], 1, col(c, 1), 6)
    for i in range(3):  # notes floating up while it moves
        ph = (t * 0.8 + i / 3) % 1
        nx, ny = x - 40 + i * 60, base - 220 - 120 * ph
        d.ellipse([nx - 9, ny - 7, nx + 9, ny + 7], fill=col(c, 0.8 * (1 - ph)))
        d.line([(nx + 8, ny), (nx + 8, ny - 30)], fill=col(c, 0.8 * (1 - ph)), width=3)


def p_business(d, x, base, t, c):
    d.rectangle([x - 200, base - 300, x + 40, base], outline=col(c, 1), width=5)
    pts = []
    for i in range(7):
        pts += [(x - 200 + i * 40, base - 300), (x - 180 + i * 40, base - 270)]
    polyline(d, pts, 1, col(c, 1), 4)
    d.rectangle([x - 150, base - 220, x - 10, base - 150], outline=col(c, 1), width=4)
    ftext(d, x - 80, base - 185, "OPEN", 30, 1, c)
    bow = 8 * math.sin(t * 4)
    person(d, x + 140, base, 1.0, 1, c)
    polyline(d, [(x + 110, base - 95), (x + 60, base - 170 + bow)], 1, col(c, 1), 6)  # waving people in


def p_race(d, x, base, t, c):
    polyline(d, [(x - 250, base - 4), (x + 250, base - 4)], 1, col(c, 1), 6)
    for i, dx in enumerate((-170, -50, 70, 190)):
        lean = 10 * math.sin(t * 7 + i)
        if i == 1:
            person(d, x + dx + lean, base - 8, 0.95, 1, c)
            pill(d, x + dx, base - 230, "YOU", 1, 20)
        else:
            person(d, x + dx + lean, base - 8, 0.8, 0.7, GREY)
    ftext(d, x, base + 40, "START", 22, 0.7, c)


def p_present(d, x, base, t, c):
    d.rectangle([x - 230, base - 330, x + 10, base - 170], outline=col(c, 1), width=4)
    pts = [(x - 210, base - 190), (x - 160, base - 230), (x - 110, base - 210), (x - 60, base - 280), (x - 10, base - 310)]
    polyline(d, pts, ramp(t * 0.8, 0, 1), col(c, 1), 5)
    person(d, x + 100, base, 1.0, 1, c)
    polyline(d, [(x + 70, base - 95), (x - 20, base - 200 + 10 * math.sin(t * 5))], 1, col(c, 1), 6)


def s_version(prop, tag):
    def sc(d, t, dur):
        big_case(d, t, dur, prop, tag)
    sc.__name__ = "s_version"
    return sc


# ------------------------------------------------------------------ stairs, cinema, doors
def stairs(d, x0, base, n_vis, a, uneven=3, step_w=110, step_h=62, fade_after=4):
    """Stairs climbing to the upper right; the first `uneven` steps are crooked, the rest disappear into the dark."""
    pts = [(x0, base)]
    x, y = x0, base
    for i in range(int(n_vis) + 1):
        jitter = (((i * 37) % 7) - 3) * 9 if i < uneven else 0
        y -= step_h + jitter
        pts.append((x, y))
        x += step_w
        pts.append((x, y))
    for i in range(len(pts) - 1):
        k = i // 2
        al = a * (1 if k < fade_after else max(0.0, 1 - (k - fade_after) / 8))
        if i < 2 * n_vis:
            d.line([pts[i], pts[i + 1]], fill=col(WHITE, al), width=6)


def s_stopped(d, t, dur):  # he slips on the uneven first steps and turns away; the stairs keep extending
    base = 880
    polyline(d, [(140, base), (W - 140, base)], 1, col(WHITE, 0.35), 2)
    grow = 3 + 9 * ease((t - dur * 0.45) / (dur * 0.55))
    stairs(d, W / 2 - 300, base, grow, 1, step_h=46, fade_after=4)
    away = ease((t - dur * 0.35) / (dur * 0.5))
    x = lerp(W / 2 - 330, W / 2 - 720, away)
    wobble = 6 * math.sin(t * 20) * clamp(1 - abs(t - dur * 0.25) / 0.4)  # the slip
    walker(d, x + wobble, base, 1.1, 1, t, walking=0 < away < 1)
    if t < dur * 0.4:
        pill(d, W / 2 - 60, base - 330, "NOT GOOD AT IT YET", ramp(t, 0.3, 0.3), 22, inverted=False)


def s_think(d, t, dur):
    museum(d, t)
    person(d, VPX, floor_y(0.9), 1.0, 1)


def s_abandon(d, t, dur):  # attempt after attempt dropped early; each staircase keeps going without him
    base = 880
    polyline(d, [(140, base), (W - 140, base)], 1, col(WHITE, 0.35), 2)
    for i, (x0, lbl) in enumerate(((300, "THE INSTRUMENT"), (820, "THE BUSINESS"), (1340, "THE RACE"))):
        st = 0.3 + i * dur * 0.22
        grow = 3 * ramp(t, st, 0.4) + 8 * ease((t - st - 1.0) / 2.0)
        stairs(d, x0, base, grow, ramp(t, st, 0.3), step_w=60, step_h=40, fade_after=3)
        label(d, x0 + 90, base + 36, lbl, ramp(t, st, 0.3), 20, GREY)
    walker(d, lerp(260, 1500, ease(t / dur)), base, 0.9, 1, t)


def s_judge(d, t, dur):  # early results vs the unknown rest of the curve
    x0, y0, x1, y1 = W / 2 - 600, 880, W / 2 + 600, 340
    polyline(d, [(x0, y1), (x0, y0), (x1, y0)], 1, WHITE, 4)
    label(d, x0 + 40, y0 + 40, "FIRST ATTEMPTS", 1, 20, GREY)
    label(d, x1 - 60, y0 + 40, "LATER", 1, 20, GREY)
    early = [(x0 + 40, y0 - 40), (x0 + 90, y0 - 25), (x0 + 140, y0 - 60), (x0 + 190, y0 - 45)]
    for i, (x, y) in enumerate(early):
        a = ramp(t, 0.2 + i * 0.2, 0.2)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=col(WHITE, a))
    pts = [(x0 + 190, y0 - 45)] + [(x0 + 190 + i * 50, y0 - 45 - (i / 20) ** 2 * 470) for i in range(1, 21)]
    dashed(d, pts[:max(2, int(len(pts) * ease((t - 1.0) / max(1, dur - 1.2))))], col(WHITE, 0.55), 4, 16, 12)
    pill(d, x0 + 230, y0 - 140, "YOU STOPPED HERE", ramp(t, 0.9, 0.3), 22)
    label(d, x1 - 120, y1 + 60, "?", ramp(t, dur * 0.7, 0.4), 60)


def s_cinema(d, t, dur):  # the first attempt plays... and stops after five minutes
    stop = dur * 0.5
    sx0, sy0, sx1, sy1 = W / 2 - 520, 290, W / 2 + 520, 700
    zoom = 1 + 1.3 * ease((t - dur * 0.62) / (dur * 0.38))
    def Z(x, y):
        return (W / 2 + (x - W / 2) * zoom, 500 + (y - 500) * zoom)
    playing = t < stop
    (ax, ay), (bx, by) = Z(sx0, sy0), Z(sx1, sy1)
    sa = 1 - ramp(zoom, 1.05, 0.15)  # once we push through the screen its frame dissolves
    d.rectangle([ax, ay, bx, by], fill=col(WHITE, (0.07 if playing else 0.025) * sa), outline=col(WHITE, 0.85 * sa), width=5)
    if playing:  # footage: a small figure tries the first steps
        gx, gy = Z(W / 2 - 200, 640)
        fx = gx + 60 * (t / stop)
        person(d, fx, gy, 0.7 * zoom, 0.8 + 0.2 * math.sin(t * 30))
        for i in range(4):
            p0 = Z(W / 2 - 120 + i * 80, 640 - i * 50)
            p1 = Z(W / 2 - 40 + i * 80, 640 - i * 50)
            d.line([p0, p1], fill=col(WHITE, 0.7), width=4)
    else:  # stopped: pause bars, then the camera pushes in and glimpses the unfinished story
        if zoom < 1.05:
            for dx in (-30, 30):
                d.rectangle([W / 2 + dx - 14, 450, W / 2 + dx + 14, 540], fill=col(WHITE, 0.8))
        glimpse = ramp(t, dur * 0.7, 0.4) * (1 - ramp(t, dur * 0.9, 0.3))
        if glimpse > 0:
            pts = [(W / 2 - 300 + i * 70, 820 - i * 36) for i in range(12)]
            dashed(d, pts, col(WARM, glimpse), 5, 18, 10)
            dashed_person(d, W / 2 + 470, 820 - 11 * 36 + 30, 0.9, glimpse, WARM)
    # progress bar
    bx0, bx1, byy = sx0 + 40, sx1 - 40, sy1 + 40
    if zoom < 1.2:
        d.line([(bx0, byy), (bx1, byy)], fill=col(WHITE, 0.3), width=4)
        prog = 0.04 * min(t, stop) / stop
        d.line([(bx0, byy), (bx0 + (bx1 - bx0) * prog, byy)], fill=col(WHITE, 0.9), width=6)
        label(d, bx1 - 60, byy + 30, "0:05 / 2:14:00", 1, 20, GREY)
    # seats, one figure in them
    for r in range(2):
        for i in range(9):
            x = W / 2 - 560 + i * 140 + r * 70
            y = 860 + r * 70
            d.arc([x - 50, y - 30, x + 50, y + 30], 180, 360, fill=col(WHITE, 0.35), width=4)
    person(d, W / 2 + 70, 850, 0.8, 1)


def s_doors(d, t, dur):  # you don't have to pursue every opportunity
    base = 880
    polyline(d, [(140, base), (W - 140, base)], 1, col(WHITE, 0.35), 2)
    for i in range(7):
        x = W / 2 - 660 + i * 220
        on = i in (2, 5)
        a = ramp(t, 0.1 + i * 0.08, 0.3)
        d.rectangle([x - 60, base - 250, x + 60, base], outline=col(WHITE, a * (0.9 if on else 0.3)), width=4,
                    fill=col(WHITE, a * (0.75 if on else 0.02)))
    person(d, W / 2 - 110, base, 1.0, 1)


def s_not_for_you(d, t, dur):  # one case dims: some things genuinely aren't meant for you
    base = 860
    cx, w, h = W / 2, 460, 460
    dim = ease((t - 0.3) / 1.2)
    d.rectangle([cx - w / 2, base - 24, cx + w / 2, base], fill=col(WHITE, 0.5 - 0.3 * dim))
    d.rectangle([cx - w / 2, base - h, cx + w / 2, base], fill=col(WHITE, 0.03), outline=col(WHITE, 0.9 - 0.6 * dim), width=5)
    person(d, cx, base - 24, 1.0, 1 - 0.75 * dim, DIMW)
    pill(d, cx, base - h - 40, "NOT MEANT FOR ME", 0.3 + 0.6 * dim, 22, inverted=False)
    person(d, W / 2 + 480, base, 1.1, 1)


def s_difficult(d, t, dur):  # difficult is not impossible
    base = 880
    polyline(d, [(140, base), (W - 140, base)], 1, col(WHITE, 0.35), 2)
    # IMPOSSIBLE: a solid wall, no way up
    wx = W / 2 - 480
    for r in range(6):
        for c in range(3):
            off = 40 if r % 2 else 0
            d.rectangle([wx - 140 + c * 90 + off - 40, base - (r + 1) * 70, wx - 140 + c * 90 + off + 40, base - r * 70 - 6],
                        outline=col(WHITE, ramp(t, 0.1 + r * 0.05, 0.3) * 0.7), width=4)
    pill(d, wx, base - 470, "IMPOSSIBLE", ramp(t, 0.4, 0.3), 24, inverted=False)
    # DIFFICULT: steep stairs, but stairs
    sx = W / 2 + 200
    stairs(d, sx, base, 7 * ramp(t, 0.3, 1.0), 1, uneven=0, step_w=60, step_h=60, fade_after=99)
    pill(d, sx + 230, base - 520, "DIFFICULT", ramp(t, 0.6, 0.3), 24)
    k = ease((t - 0.8) / max(1, dur - 1))
    walker(d, sx + 30 + 60 * 4 * k, base - 60 * 4 * k, 0.9, 1, t)


def s_empty_case(d, t, dur):  # back in the museum: one case stands empty, its glass doors open
    museum(d, t, a=0.6, empty=None)
    base = 880
    cx, w, h = W / 2, 520, 540
    open_ = ease((t - 0.6) / 1.4)
    d.rectangle([cx - w / 2, base - 24, cx + w / 2, base], fill=col(WHITE, 0.7))
    for side in (-1, 1):  # two glass panels sliding apart
        x0 = cx + side * open_ * w * 0.45
        d.rectangle([x0 - w / 4 if side < 0 else x0, base - h, x0 if side < 0 else x0 + w / 4, base - 24],
                    fill=col(WHITE, 0.05), outline=col(WHITE, 0.8), width=4)
    d.rectangle([cx - w / 2, base - h, cx + w / 2, base], outline=col(WHITE, 0.9), width=5)
    pill(d, cx, base - h - 40, "EMPTY", ramp(t, 0.3, 0.3), 22, inverted=False)
    r = 24 * ramp(t, 1.2, 0.8)
    if r > 0:
        d.ellipse([cx - r, base - 260 - r, cx + r, base - 260 + r], fill=col(WARM, 0.9))
    person(d, W / 2 + 480, base, 1.1, 1)


def key_icon(d, x, y, s, a, c=WARM):
    r = 30 * s
    d.ellipse([x - r, y - r, x + r, y + r], outline=col(c, a), width=max(3, int(8 * s)))
    d.line([(x + r, y), (x + r + 120 * s, y)], fill=col(c, a), width=max(3, int(10 * s)))
    for dx in (70, 100):
        d.line([(x + r + dx * s, y), (x + r + dx * s, y + 28 * s)], fill=col(c, a), width=max(3, int(9 * s)))


def s_key(d, t, dur):  # the key; every display lights up, none of them move
    museum(d, t, a=0.8, all_lit=ramp(t, dur * 0.4, 0.8))
    warm_glow(d, W / 2, 620, 300, ramp(t, 0.1, 0.6))
    lift = ease((t - 0.8) / 1.2)
    kx, ky = W / 2 - 60, lerp(640, 560, lift)
    key_icon(d, kx, ky, 1.1, ramp(t, 0.1, 0.4))
    person(d, W / 2 + 160, 880, 1.15, 1)
    polyline(d, [(W / 2 + 130, 785), (W / 2 + 60 - 30 * lift, 700 - 80 * lift)], ramp(t, 0.5, 0.3), WHITE, 7)


def s_payoff(d, t, dur):  # the great door opens onto a landscape of paths; camera rises behind him
    s = lerp(1.0, 0.55, ease((t - dur * 0.35) / (dur * 0.65)))
    def P(x, y):
        return (W / 2 + (x - W / 2) * s, 520 + (y - 520) * s)
    open_ = ease((t - 0.2) / 1.4)
    museum_a = 1 - ramp(t, dur * 0.4, 1.5)
    if museum_a > 0:
        hall(d, museum_a * 0.8, s, oy=0)
    dw, dh = 520, 640
    x0, y0 = P(W / 2 - dw / 2, 880 - dh)
    x1, y1 = P(W / 2 + dw / 2, 880)
    # the landscape behind the door: warm horizon and diverging paths
    land = open_
    warm_glow(d, *P(W / 2, 560), 650 * s, land)
    hy = P(0, 560)[1]
    d.line([P(-600, 560), P(W + 600, 560)], fill=col(WARM, 0.5 * land), width=3)
    for i in range(7):
        ang = -0.9 + i * 0.3
        ex, ey = P(W / 2 + math.sin(ang) * 1400, 560)
        bx, by = P(W / 2, 880)
        d.line([(bx, by), (ex, ey)], fill=col(WARM, (0.75 if i == 3 else 0.35) * land), width=4 if i == 3 else 2)
    for i in range(18):  # stars over the new landscape
        sx, sy = P(W / 2 - 900 + (i * 113) % 1800, 300 + (i * 47) % 220)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=col(WHITE, land * (0.4 + 0.3 * math.sin(t * 3 + i))))
    # door leaves swinging open
    mid = (x0 + x1) / 2
    for side in (-1, 1):
        leaf = (mid - x0) * (1 - 0.85 * open_)
        lx0 = x0 if side < 0 else x1 - leaf
        d.rectangle([lx0, y0, lx0 + leaf, y1], fill=col(WHITE, 0.08 * museum_a + 0.02), outline=col(WHITE, 0.8 * max(museum_a, 0.3)), width=4)
    d.rectangle([x0, y0, x1, y1], outline=col(WHITE, 0.9 * max(museum_a, 0.25)), width=6)
    # he takes one step forward
    step = ease((t - dur * 0.45) / 1.2)
    px, py = P(W / 2, lerp(900, 860, step))
    walker(d, px, py, 1.15 * s, 1, t, walking=0 < step < 1)


def s_endcard(d, t, dur):  # clean typography, then fade
    a = ramp(t, 0.15, 0.6) * (1 - ramp(t, dur - 0.6, 0.6))
    d.text((W / 2, 470), "GIVE THE ONES THAT MATTER", font=font(84), fill=col(WHITE, a), anchor="mm")
    d.text((W / 2, 580), "A REAL CHANCE.", font=font(84), fill=col(WARM, a), anchor="mm")


def s_hook(d, t, dur):
    museum(d, t, lit_one=ramp(t, dur * 0.6, 0.3))
    walker(d, VPX, floor_y(0.9), 1.0, 1, t)
    headline(d, TITLE, t)


def s_open(d, t, dur):  # hook line: walking down the museum, one case lights up
    museum(d, t, lit_one=ramp(t, dur * 0.65, 0.4))
    walker(d, VPX, floor_y(0.9), 1.0 + 0.04 * clamp(t / dur), 1, t, walking=t < dur * 0.65)


# ------------------------------------------------------------------ script
SPEC = [
    ("Somewhere in your life, there's a version of you that never got the chance to exist.", s_open, "VERSION NEVER EXIST"),
    ("The version that learned the instrument.", s_version(p_piano, "LEARNED THE INSTRUMENT"), "INSTRUMENT"),
    ("The version that started the business.", s_version(p_business, "STARTED THE BUSINESS"), "BUSINESS"),
    ("The version that finally entered the competition instead of watching from the sidelines.", s_version(p_race, "ENTERED THE COMPETITION"), "COMPETITION SIDELINES"),
    ("Not because you weren't capable.", s_version(p_present, "PRESENTED THE IDEA"), "CAPABLE"),
    ("But because you stopped before you discovered what you were capable of.", s_stopped, "STOPPED DISCOVERED CAPABLE"),
    ("Think about it.", s_think, "THINK"),
    ("Every time you abandon something because you're not immediately good at it, you're making a decision without knowing how the story could have ended.", s_abandon, "ABANDON IMMEDIATELY STORY ENDED"),
    ("You judge your potential using the results of your earliest attempts.", s_judge, "JUDGE POTENTIAL EARLIEST"),
    ("And that's like walking out of a movie because you didn't understand the first five minutes.", s_cinema, "MOVIE FIRST FIVE MINUTES"),
    ("You don't have to pursue every opportunity.", s_doors, "EVERY OPPORTUNITY"),
    ("Some things genuinely aren't meant for you.", s_not_for_you, "GENUINELY MEANT"),
    ("But don't confuse something being difficult with something being impossible.", s_difficult, "DIFFICULT IMPOSSIBLE"),
    ("Because one of the biggest regrets isn't always failing at something.", s_empty_case, "REGRETS FAILING"),
    ("Sometimes it's never giving yourself enough time to find out.", s_key, "NEVER TIME FIND OUT"),
    ("You don't need to become every version of yourself. But give the ones that matter a real chance.", s_payoff, "EVERY VERSION MATTER REAL CHANCE"),
    ("", s_endcard, None),
    ("Follow for daily motivation and become 1% better every day.", None, None),
]


def with_caption(fn, text, acc):
    if not text:
        return fn
    cap_lines, accent, one = make_caption(text, acc)

    def scene(d, t, dur):
        fn(d, t, dur)
        if one:
            caption(d, cap_lines, t, dur, y=190, size=76, accent=accent)
        else:
            caption(d, cap_lines, t, dur, y=170 if len(cap_lines) == 2 else 150,
                    size=64 if len(cap_lines) == 2 else 54, accent=accent)
    scene.__name__ = fn.__name__
    return scene


LINES = [s[0] for s in SPEC]
SCENES = [with_caption(fn, text, acc) if fn else s_follow for text, fn, acc in SPEC]
HOOK = s_hook
