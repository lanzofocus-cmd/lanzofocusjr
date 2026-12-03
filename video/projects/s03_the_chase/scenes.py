"""THE CHASE — bespoke, story-driven film (not the scene kit).

A figure chases a glowing object that always stays just out of reach. It becomes a stage (approval: the crowd
applauds, the object drifts away), an endless staircase (success: every platform reveals another), and finally a
transparent wheel he runs inside without moving. He stops; the wheel slows; the object floats away and he lets
it. Warm light, a turn, an open landscape. The song's drop lands on the final line.
"""
import math
from render import (W, H, CY, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, person, dashed_person,
                    dashed, pill, label, caption, font, s_follow)
from kit import make_caption, headline, ftext

TITLE = ("THE MORE YOU CHASE IT,", "THE FURTHER IT GETS")
OUTPUT = "333_The_Chase_16x9.mp4"
MUSIC = "twofaced"
DROP_LINE = 14
SILENCE = (10, 11)  # he stops running: sudden silence + heartbeat
PAUSES = {0: 0.9, 1: 0.6, 2: 0.8, 3: 1.0, 5: 0.7, 6: 0.6, 7: 0.9, 8: 0.9, 9: 1.4, 10: 1.0, 11: 1.4, 12: 0.8, 13: 1.0, 14: 0.4}
FOLLOW_SUB = ("FOR DAILY MOTIVATION,", "AND BECOME 1% BETTER EVERY DAY.")

WARM = (255, 204, 150, 255)
DIMW = (170, 170, 170, 255)
BASE = 860


# ------------------------------------------------------------------ pieces
def runner(d, x, base, s, a, t, speed=1.0, c=WHITE, costume=0):
    bob = 9 * s * abs(math.sin(t * 9 * speed)) if speed > 0 else 0
    person(d, x, base - bob, s, a, c)
    hy = base - bob - (64 + 26 + 10) * s  # head centre
    if costume == 1:  # cap
        d.chord([x - 30 * s, hy - 34 * s, x + 30 * s, hy + 6 * s], 180, 360, fill=col(WHITE, a))
        d.line([(x, hy - 10 * s), (x + 46 * s, hy - 10 * s)], fill=col(WHITE, a), width=max(2, int(6 * s)))
    elif costume == 2:  # tie
        d.polygon([(x - 9 * s, base - bob - 62 * s), (x + 9 * s, base - bob - 62 * s), (x + 6 * s, base - bob - 20 * s),
                   (x, base - bob - 10 * s), (x - 6 * s, base - bob - 20 * s)], fill=(0, 0, 0, int(255 * a)))
    elif costume == 3:  # hood
        d.ellipse([x - 40 * s, hy - 40 * s, x + 40 * s, hy + 40 * s], outline=col(WHITE, a), width=max(2, int(6 * s)))
    if speed > 0:  # motion lines
        for i in range(3):
            y = base - bob - (30 + i * 28) * s
            off = (t * 600 * speed + i * 70) % 180
            d.line([(x - 70 * s - off, y), (x - 70 * s - off - 50 * s, y)], fill=col(WHITE, a * 0.35), width=3)


def orb(d, x, y, r, a, t, c=WHITE):
    """The thing being chased: pure light; you never see what's inside."""
    for k, al in ((2.6, 0.05), (1.9, 0.09), (1.4, 0.16)):
        rr = r * k * (1 + 0.05 * math.sin(t * 3))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col(c, a * al))
    d.ellipse([x - r, y - r, x + r, y + r], fill=col(c, a))
    for i in range(10):
        ang = i * math.pi / 5 + t * 0.6
        d.line([(x + math.cos(ang) * r * 1.3, y + math.sin(ang) * r * 1.3),
                (x + math.cos(ang) * r * 1.8, y + math.sin(ang) * r * 1.8)], fill=col(c, a * 0.5), width=3)


def ground(d, a=1.0, c=WHITE, y=BASE):
    polyline(d, [(120, y), (W - 120, y)], a, col(c, 0.35), 2)


def speed_floor(d, t, speed, y=BASE):
    ground(d, 1, WHITE, y)
    off = (t * 520 * speed) % 160
    x = W - 120 - off
    while x > 140:
        d.line([(x, y + 14), (x - 60, y + 14)], fill=col(WHITE, 0.25), width=3)
        x -= 160


def warm_glow(d, x, y, r, a):
    for i in range(14):
        k = 1.0 - i * 0.065
        d.ellipse([x - r * k * 1.6, y - r * k, x + r * k * 1.6, y + r * k], fill=col(WARM, a * 0.016))


def crowd_dark(d, t, a, applause=0.0, n_rows=3):
    """Hundreds of faceless silhouettes in the dark below the stage."""
    for r in range(n_rows):
        cnt = 13 + r * 2
        for i in range(cnt):
            x = W / 2 - 860 + (i + 0.5 * (r % 2)) * (1720 / cnt)
            y = BASE + 40 + r * 55
            s = 0.45 + r * 0.08
            person(d, x, y, s, a * (0.35 - r * 0.06), GREY)
            if applause > 0 and (i + r) % 2 == 0:
                hy = y - (64 + 52 + 20) * s - 8 * abs(math.sin(t * 14 + i))
                d.line([(x - 10 * s, hy), (x + 10 * s, hy - 6)], fill=col(WHITE, a * applause * 0.5), width=3)


def stage(d, a):
    d.rectangle([W / 2 - 420, BASE - 10, W / 2 + 420, BASE + 20], outline=col(WHITE, a), width=4)
    for i in range(3):  # spotlights from above
        x = W / 2 - 300 + i * 300
        d.polygon([(x - 18, 260), (x + 18, 260), (W / 2 + (x - W / 2) * 0.3 + 90, BASE - 10), (W / 2 + (x - W / 2) * 0.3 - 90, BASE - 10)],
                  fill=col(WHITE, a * 0.04))


def stair_climb(d, t, x0, y0, steps, a, step_w=120, step_h=70, platforms=(), scroll=0.0, fade_top=True):
    pts = [(x0, y0 + scroll)]
    x, y = x0, y0 + scroll
    for i in range(steps):
        y -= step_h
        pts.append((x, y))
        x += step_w
        pts.append((x, y))
    for i in range(len(pts) - 1):
        yy = pts[i][1]
        al = a * (clamp((yy - 240) / 260) if fade_top else 1)
        d.line([pts[i], pts[i + 1]], fill=col(WHITE, al), width=6)
    for k, lbl in platforms:  # labelled platforms at step k
        px, py = x0 + k * step_w, y0 + scroll - (k + 1) * step_h
        al = a * clamp((py - 240) / 260)
        d.rectangle([px - 10, py - 8, px + step_w + 40, py], fill=col(WHITE, al))
        pill(d, px + step_w / 2 + 15, py - 40, lbl, al, 20)
    return pts


def wheel(d, cx, cy, r, ang, a):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col(WHITE, a * 0.04), outline=col(WHITE, a * 0.9), width=6)
    d.ellipse([cx - r + 26, cy - r + 26, cx + r - 26, cy + r - 26], outline=col(WHITE, a * 0.35), width=3)
    for i in range(12):
        q = ang + i * math.pi / 6
        d.line([(cx + math.cos(q) * (r - 26), cy + math.sin(q) * (r - 26)), (cx + math.cos(q) * r, cy + math.sin(q) * r)],
               fill=col(WHITE, a * 0.6), width=4)
    for i in range(4):
        q = ang + i * math.pi / 2
        d.line([(cx, cy), (cx + math.cos(q) * (r - 26), cy + math.sin(q) * (r - 26))], fill=col(WHITE, a * 0.3), width=3)
    d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=col(WHITE, a))
    d.polygon([(cx - 60, cy + r + 40), (cx + 60, cy + r + 40), (cx, cy)], outline=col(WHITE, a * 0.6))  # stand


# ------------------------------------------------------------------ scenes
def s_hook(d, t, dur):
    speed_floor(d, t, 1.4)
    gap = 360 + 200 * ease((t - dur * 0.55) / (dur * 0.45))
    runner(d, W / 2 - 300, BASE, 1.1, 1, t, 1.4)
    orb(d, W / 2 - 300 + gap, BASE - 210, 40, 1, t)
    polyline(d, [(W / 2 - 260, BASE - 95), (W / 2 - 180, BASE - 150)], 1, WHITE, 7)  # reaching arm
    headline(d, TITLE, t)


def l_chase(d, t, dur):  # he reaches; it moves away; he runs faster; it accelerates
    sp = 1.0 + 0.8 * ease(t / dur)
    speed_floor(d, t, sp)
    gap = 300 + 260 * ease(t / dur) + 30 * math.sin(t * 2)
    x = W / 2 - 360
    runner(d, x, BASE, 1.1, 1, t, sp)
    polyline(d, [(x + 40, BASE - 95), (x + 120, BASE - 150)], ramp(t, 0.2, 0.3), WHITE, 7)
    orb(d, x + gap, BASE - 210, 40, 1, t)


def l_approval(d, t, dur):  # a giant stage, the crowd in the dark
    stage(d, ramp(t, 0.1, 0.5))
    crowd_dark(d, t, ramp(t, 0.2, 0.6))
    person(d, W / 2, BASE - 10, 1.1, 1)
    orb(d, W / 2 + 520, 380, 30, 0.9, t)


def l_change(d, t, dur):  # he changes how he speaks, what he wears, what he believes
    stage(d, 1)
    k = min(3, int(t / (dur / 3.2)) + 1)
    crowd_dark(d, t, 1, applause=1.0 if (t % (dur / 3.2)) < 0.6 else 0.2)
    person_c = WHITE
    runner(d, W / 2, BASE - 10, 1.1, 1, t, 0, person_c, costume=k)
    tags = ["HOW HE SPEAKS", "WHAT HE WEARS", "WHAT HE BELIEVES"]
    for i in range(k):
        pill(d, W / 2 + (-380 if i % 2 == 0 else 380), 520 + i * 60, tags[i], 0.9, 22, inverted=True)
        dashed(d, [(W / 2 + (-260 if i % 2 == 0 else 260), 520 + i * 60), (W / 2 + (-40 if i % 2 == 0 else 40), BASE - 90)], col(GREY, 0.8), 3, 10, 8)
    ox = W / 2 + 520 + 120 * ease(t / dur)
    orb(d, ox, 380 - 40 * ease(t / dur), 30 * (1 - 0.35 * ease(t / dur)), 0.9, t)


def panel(d, top, rows, a):
    w = 560
    h = 34 + 62 * len(rows)
    d.rounded_rectangle([W / 2 - w / 2, top, W / 2 + w / 2, top + h], 14, outline=col(WHITE, a), width=3, fill=(0, 0, 0, int(220 * a)))
    for i, (lb, v) in enumerate(rows):
        y = top + 34 + i * 62
        ftext(d, W / 2 - w / 2 + 28, y, lb, 24, a * 0.8, (200, 200, 200, 255), anchor="lm")
        ftext(d, W / 2 + w / 2 - 28, y, f"{int(round(v))}%", 40, a, anchor="rm")
        bx0, bx1, by = W / 2 - w / 2 + 28, W / 2 + w / 2 - 28, y + 30
        d.rounded_rectangle([bx0, by - 4, bx1, by + 4], 4, outline=col(GREY, a), width=2)
        if v > 0.5:
            d.rounded_rectangle([bx0, by - 4, bx0 + (bx1 - bx0) * v / 100, by + 4], 4, fill=col(WHITE, a))


def l_less_comfortable(d, t, dur):  # applause up, comfort with himself down, the object further away
    stage(d, 1)
    crowd_dark(d, t, 1, applause=0.9)
    p = ease(t / (dur * 0.8))
    panel(d, 300, [("APPROVAL", lerp(40, 96, p)), ("COMFORTABLE BEING HIMSELF", lerp(70, 6, p))], ramp(t, 0.1, 0.3))
    runner(d, W / 2, BASE - 10, 1.1, 1, t, 0, costume=3)
    orb(d, W / 2 + 760, 330, 16, 0.8, t)


def l_success(d, t, dur):  # the stage becomes a staircase; a platform marked SUCCESS
    y0, sh = BASE + 100, 58
    n = int(3 + 5 * ease(t / dur))
    stair_climb(d, t, W / 2 - 600, y0, n, ramp(t, 0, 0.4), step_h=sh, platforms=[(5, "SUCCESS")], fade_top=False)
    k = ease(t / dur) * 4.5
    runner(d, W / 2 - 600 + 60 + k * 120, y0 - k * sh, 1.0, 1, t, 0.8)


def l_another(d, t, dur):  # he reaches SUCCESS: a flash of satisfaction, then another platform above
    y0, sh = BASE + 100, 58
    stair_climb(d, t, W / 2 - 600, y0, 9, 1, step_h=sh, platforms=[(5, "SUCCESS"), (8, "MORE SUCCESS")], fade_top=False)
    x0 = W / 2 - 600
    if t < dur * 0.4:
        px, py = x0 + 5 * 120 + 60, y0 - 6 * sh
        runner(d, px, py, 1.0, 1, t, 0)
        sat = ramp(t, 0.2, 0.2) * (1 - ramp(t, dur * 0.3, 0.3))
        d.ellipse([px - 120, py - 260, px + 120, py - 20], outline=col(WARM, sat), width=4)
    else:
        k = ease((t - dur * 0.4) / (dur * 0.6))
        runner(d, x0 + (5 + 3 * k) * 120 + 60, y0 - (6 + 3 * k) * sh, 1.0, 1, t, 0.8)


def l_not_enough(d, t, dur):  # every achievement builds another staircase
    scroll = 280 * ease(t / dur)
    stair_climb(d, t, W / 2 - 700, BASE + 160, 14, 1, platforms=[(3, "SUCCESS"), (7, "MORE"), (11, "STILL MORE")], scroll=scroll)
    k = 7 + 2 * ease(t / dur)
    runner(d, W / 2 - 700 + k * 120 + 60, BASE + 160 + scroll - (k + 1) * 70, 1.0, 1, t, 0.8)


def l_more_than(d, t, dur):  # fast upward camera: others on other stairs; no visible end
    scroll = 560 * ease(t / dur)
    for j, (x0, a) in enumerate(((W / 2 - 860, 0.35), (W / 2 + 120, 0.35))):
        stair_climb(d, t, x0, BASE + 400 + j * 120, 22, a, step_w=70, step_h=60, scroll=scroll * 0.9)
        for q in range(3):
            k = 4 + q * 5 + j * 2
            person(d, x0 + k * 70 + 35, BASE + 400 + j * 120 + scroll * 0.9 - (k + 1) * 60, 0.6, a * 1.5, GREY)
    stair_climb(d, t, W / 2 - 450, BASE + 300, 24, 1, step_w=80, step_h=70, scroll=scroll)
    k = 12 + 4 * ease(t / dur)
    runner(d, W / 2 - 450 + k * 80 + 40, BASE + 300 + scroll - (k + 1) * 70, 0.9, 1, t, 1.0)
    pill(d, W / 2 + 560, 330, "MORE THAN EVERYONE", ramp(t, 0.5, 0.3), 22, inverted=False)


WC = (W / 2, 560, 300)  # wheel centre/radius


def l_trap(d, t, dur):  # the staircase becomes a transparent wheel
    cx, cy, r = WC
    ang = t * 2.4
    wheel(d, cx, cy, r, ang, ramp(t, 0.0, 0.5))
    runner(d, cx, cy + r - 30, 1.0, 1, t, 1.4)
    orb(d, cx + r + 170, cy + r - 150, 34, 1, t)


def l_forget(d, t, dur):  # camera pulls back to reveal the whole structure; music cuts as he notices
    z = lerp(1.0, 0.62, ease(t / (dur * 0.85)))
    cx, cy, r0 = WC
    r = r0 * z
    cy2 = 600 + (cy - 600) * z
    ang = t * 2.4 + 2.4 * 4
    wheel(d, cx, cy2, r, ang, 1)
    runner(d, cx, cy2 + r - 30 * z, 1.0 * z, 1, t, 1.4)
    orb(d, cx + r + 170 * z, cy2 + r - 150 * z, 34 * z, 1, t)
    for i in range(5):  # footprints of everything he ran past: nothing, he never moved
        label(d, cx - 520 + i * 260, cy2 + r + 120 * z, "0 M", ramp(t, 0.6 + i * 0.2, 0.3) * 0.6, 20, GREY)


def l_stops(d, t, dur):  # he stops running; the wheel slows and stops
    cx, cy, r0 = WC
    z = 0.62
    r = r0 * z
    cy2 = 600 + (cy - 600) * z
    slow = ease(t / (dur * 0.9))
    ang = 2.4 * 4 + 2.4 * 4.5 + (t - slow * t * 0.5) * 2.4 * (1 - slow)
    wheel(d, cx, cy2, r, ang, 1)
    runner(d, cx, cy2 + r - 30 * z, 1.0 * z, 1, t, 0)
    orb(d, cx + r + 170 * z, cy2 + r - 150 * z, 34 * z, 1, t)


def l_worth(d, t, dur):  # the object drifts away; he doesn't follow; still camera; one warm beam
    cx, cy, r0 = WC
    z = 0.62
    r = r0 * z
    cy2 = 600 + (cy - 600) * z
    beam = ramp(t, dur * 0.35, 0.8)
    d.polygon([(cx - 40, 120), (cx + 40, 120), (cx + 170, cy2 + r), (cx - 170, cy2 + r)], fill=col(WARM, 0.12 * beam))
    warm_glow(d, cx, cy2 + r - 60, 180, beam)
    wheel(d, cx, cy2, r, 2.4 * 8.5, 1 - 0.5 * beam)
    person(d, cx, cy2 + r - 30 * z, 1.0 * z, 1, WHITE if beam < 0.5 else WARM)
    drift = ease(t / dur)
    orb(d, cx + r + 170 * z + 520 * drift, cy2 + r - 150 * z - 260 * drift, 34 * z * (1 - 0.6 * drift), 1 - 0.7 * drift, t)


def l_build(d, t, dur):  # he turns away and steps out; warm, meaningful work
    warm_glow(d, W / 2, BASE - 120, 520, 1)
    polyline(d, [(120, BASE), (W - 120, BASE)], 1, col(WARM, 0.5), 3)
    step = ease(t / dur)
    x = lerp(W / 2 + 160, W / 2 - 120, step)
    runner(d, x, BASE, 1.1, 1, t, 0)
    for i, (lbl, kind) in enumerate((("GOALS", "stairs"), ("GROWTH", "plant"), ("SOMETHING REAL", "bricks"))):
        a = ramp(t, 0.3 + i * dur * 0.25, 0.4)
        ix = W / 2 - 560 + i * 560
        iy = BASE - 260
        if kind == "stairs":
            pts = [(ix - 70, iy + 60)]
            for k in range(4):
                pts += [(ix - 70 + k * 35, iy + 60 - (k + 1) * 30), (ix - 35 + k * 35, iy + 60 - (k + 1) * 30)]
            polyline(d, pts, a, WARM, 5)
        elif kind == "plant":
            polyline(d, [(ix, iy + 60), (ix, iy - 50)], a, WARM, 5)
            d.ellipse([ix, iy - 40, ix + 50, iy - 10], outline=col(WARM, a), width=4)
            d.ellipse([ix - 50, iy - 10, ix, iy + 20], outline=col(WARM, a), width=4)
        else:
            for rr in range(3):
                for cc in range(3 - rr % 2):
                    bx = ix - 75 + cc * 50 + (25 if rr % 2 else 0)
                    d.rectangle([bx, iy + 60 - (rr + 1) * 32, bx + 46, iy + 60 - rr * 32 - 4], outline=col(WARM, a), width=3)
        label(d, ix, iy + 100, lbl, a, 22, WARM)
    # the wheel and the object, small and behind him
    d.ellipse([W - 330, BASE - 220, W - 150, BASE - 40], outline=col(WHITE, 0.25), width=3)


def l_lose_yourself(d, t, dur):  # walking toward an open landscape; the camera follows from behind
    warm_glow(d, W / 2, 560, 640, 1)
    hy = 560
    d.line([(120, hy), (W - 120, hy)], fill=col(WARM, 0.45), width=3)
    for i in range(7):
        ang = -0.9 + i * 0.3
        d.line([(W / 2, BASE + 120), (W / 2 + math.sin(ang) * 1300, hy)], fill=col(WARM, 0.35 if i != 3 else 0.7), width=2 if i != 3 else 4)
    k = ease(t / dur)
    s = lerp(1.25, 0.8, k)
    y = lerp(BASE + 100, BASE - 20, k)
    runner(d, W / 2, y, s, 1, t, 0.5)
    orb(d, 260, 360, 10, 0.35 * (1 - k), t)  # the old object, tiny, off to the side, fading


def l_payoff(d, t, dur):  # the drop: camera rises into a wide shot; then cut to black
    k = ease(t / (dur * 0.85))
    s = lerp(1.0, 0.5, k)
    def P(x, y):
        return (W / 2 + (x - W / 2) * s, 520 + (y - 520) * s)
    black = ramp(t, dur - 0.35, 0.2)
    if black >= 1:
        return
    a = 1 - black
    warm_glow(d, *P(W / 2, 560), 700 * s, a)
    d.line([P(-600, 560), P(W + 600, 560)], fill=col(WARM, 0.5 * a), width=3)
    for i in range(9):
        ang = -1.1 + i * 0.275
        d.line([P(W / 2, 900), P(W / 2 + math.sin(ang) * 1600, 560)], fill=col(WARM, (0.7 if i == 4 else 0.3) * a), width=4 if i == 4 else 2)
    for i in range(22):
        sx, sy = P(W / 2 - 1000 + (i * 97) % 2000, 260 + (i * 53) % 260)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=col(WHITE, a * (0.4 + 0.3 * math.sin(t * 3 + i))))
    px, py = P(W / 2, lerp(840, 760, k))
    runner(d, px, py, 0.9 * s, a, t, 0.5)


def s_endcard(d, t, dur):
    a = ramp(t, 0.2, 0.6) * (1 - ramp(t, dur - 0.6, 0.6))
    d.text((W / 2, 470), "MAYBE THE PROBLEM WAS NEVER", font=font(80), fill=col(WHITE, a), anchor="mm")
    d.text((W / 2, 580), "WHAT YOU WERE CHASING.", font=font(80), fill=col(WARM, a), anchor="mm")


# ------------------------------------------------------------------ script
SPEC = [
    ("The more desperately you chase certain things, the more control you give them over you.", l_chase, "DESPERATELY CHASE CONTROL"),
    ("Think about the person who needs everyone to like them.", l_approval, "EVERYONE LIKE"),
    ("They change how they speak. What they wear. What they believe.", l_change, "SPEAK WEAR BELIEVE"),
    ("And somehow, the more they try to be accepted, the less comfortable they become with themselves.", l_less_comfortable, "ACCEPTED LESS COMFORTABLE THEMSELVES"),
    ("Or the person who makes success their entire identity.", l_success, "SUCCESS IDENTITY"),
    ("They achieve one goal, feel satisfied for a moment, then immediately need another.", l_another, "SATISFIED MOMENT ANOTHER"),
    ("Because now, being successful isn't enough.", l_not_enough, "SUCCESSFUL ENOUGH"),
    ("They need to feel more successful than everyone else.", l_more_than, "MORE EVERYONE"),
    ("And that's the trap.", l_trap, "TRAP"),
    ("You can spend so much time chasing something that you eventually forget why you wanted it in the first place.", l_forget, "CHASING FORGET WHY"),
    ("Wanting something isn't the problem.", l_stops, "WANTING PROBLEM"),
    ("Needing it to prove your worth is.", l_worth, "NEEDING PROVE WORTH"),
    ("Work toward your goals. Improve yourself. Build something meaningful.", l_build, "GOALS IMPROVE MEANINGFUL"),
    ("But don't become so obsessed with reaching a destination that you lose yourself along the way.", l_lose_yourself, "OBSESSED DESTINATION LOSE YOURSELF"),
    ("Because if achieving everything still leaves you feeling like you're not enough, maybe the problem was never what you were chasing.", l_payoff, "EVERYTHING ENOUGH NEVER CHASING"),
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
