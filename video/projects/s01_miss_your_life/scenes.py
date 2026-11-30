"""YOU CAN MISS YOUR OWN LIFE — a bespoke, story-driven film (not the scene kit).

A small faceless figure chases a glowing SOMEDAY door down an endless hallway. The door keeps
receding; the floor becomes a conveyor carrying glowing ordinary moments that crumble into dust
as he walks past them. He stops, the belt keeps moving, he turns and sees a hallway full of the
outlines of moments he missed. He steps off, the light turns warm, and he picks up one small
moment. The drop of the song lands on the final line.
"""
import math
from render import (W, H, CY, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, person, dashed_person,
                    dashed, pill, label, caption, font, s_follow)
from kit import make_caption, headline, ftext

TITLE = ("YOU CAN MISS", "YOUR OWN LIFE")
OUTPUT = "331_You_Can_Miss_Your_Own_Life_16x9.mp4"
MUSIC = "twofaced"
SILENCE = (9, 11)  # SPEC lines where the music cuts to silence + heartbeat (the realization)
# longer beats where the film needs room to breathe (seconds of pause after line i)
PAUSES = {0: 0.9, 3: 0.8, 4: 0.7, 5: 1.1, 6: 0.9, 7: 0.9, 8: 1.0, 9: 1.6, 10: 1.1, 11: 1.5, 12: 0.7, 13: 0.8, 14: 1.3, 15: 1.2}
FOLLOW_SUB = ("FOR DAILY MOTIVATION,", "AND BECOME 1% BETTER EVERY DAY.")

WARM = (255, 204, 150, 255)
DIMW = (190, 190, 190, 255)
VPX, VPY = W / 2, 560  # hallway vanishing point


# ------------------------------------------------------------------ world pieces
def floor_y(f):
    return VPY + 440 * f


def hallway(d, a, s=1.0, n=7):
    """Receding door frames + corner lines; s scales the whole hallway about the frame centre (pull-back)."""
    def P(x, y):
        return (W / 2 + (x - W / 2) * s, CY + (y - CY) * s)
    f = 1.0
    for k in range(n):
        x0, x1 = VPX - 900 * f, VPX + 900 * f
        y0, y1 = VPY - 260 * f, floor_y(f)
        polyline(d, [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1), P(x0, y0)], a, col(WHITE, 0.08 + 0.22 * f), 3)
        f *= 0.68
    for cx, cy in ((VPX - 900, VPY - 260), (VPX + 900, VPY - 260), (VPX - 900, floor_y(1)), (VPX + 900, floor_y(1))):
        polyline(d, [P(cx, cy), P(VPX + (cx - VPX) * 0.05, VPY + (cy - VPY) * 0.05)], a, col(WHITE, 0.18), 2)


def door(d, f, a, sign="SOMEDAY", warm=False):
    """Glowing door standing on the hallway floor at depth f (1 = near, 0 = vanishing point)."""
    w, h = 300 * f, 620 * f
    base = floor_y(f)
    c = WARM if warm else WHITE
    for grow, al in ((16 * f, 0.12), (8 * f, 0.25)):
        d.rectangle([VPX - w / 2 - grow, base - h - grow, VPX + w / 2 + grow, base], fill=col(c, a * al))
    d.rectangle([VPX - w / 2, base - h, VPX + w / 2, base], fill=col(c, a * 0.92))
    if sign:
        size = max(14, int(46 * f))
        pill(d, VPX, base - h - 34 * f - size, sign, a, size)


def walker(d, x, base, s, a, t, walking=True, c=WHITE):
    bob = 5 * s * abs(math.sin(t * 6.5)) if walking else 0
    person(d, x, base - bob, s, a, c)


def pages(d, t, a):
    """Calendar pages fluttering past."""
    for i in range(7):
        ph = (t * 0.35 + i / 7) % 1
        x = W / 2 - 700 + 1400 * ((i * 0.37 + ph) % 1)
        y = 360 + 260 * math.sin(i * 1.7 + t * 0.8) * 0.5 + 120 * ph
        sz = 26 + 10 * math.sin(i + t)
        aa = a * 0.6 * math.sin(math.pi * ph)
        d.rectangle([x - sz, y - sz * 1.2, x + sz, y + sz * 1.2], outline=col(WHITE, aa), width=3)
        d.line([(x - sz, y - sz * 0.6), (x + sz, y - sz * 0.6)], fill=col(WHITE, aa), width=3)
        d.text((x, y + 6), str(1 + (i * 5) % 28), font=font(int(sz * 0.8)), fill=col(WHITE, aa), anchor="mm")


# side view of the conveyor
BELT_Y = 830
BX0, BX1 = 160, W - 160
CHAR_X = W / 2 - 260
MOMENTS = [("A CALL", "call"), ("A SUNSET", "sun"), ("A LAUGH", "laugh"), ("A GAME", "ball"), ("DINNER", "meal"),
           ("A FRIEND", "laugh"), ("A WALK", "sun")]


def belt(d, t, a, speed=260.0, running=True, x1=BX1):
    polyline(d, [(BX0, BELT_Y), (x1, BELT_Y)], a, WHITE, 5)
    polyline(d, [(BX0, BELT_Y + 46), (x1, BELT_Y + 46)], a, col(WHITE, 0.5), 3)
    for x in (BX0, x1):
        d.ellipse([x - 23, BELT_Y, x + 23, BELT_Y + 46], outline=col(WHITE, a), width=4)
    off = (t * speed) % 60 if running else 0
    x = BX0 + 30 - off + 60
    while x < x1 - 20:
        d.line([(x, BELT_Y + 10), (x - 14, BELT_Y + 36)], fill=col(WHITE, a * 0.45), width=3)
        x += 60


def icon(d, kind, x, y, r, a, c=WHITE):
    cc = col(c, a)
    if kind == "call":
        d.rounded_rectangle([x - r * 0.35, y - r * 0.6, x + r * 0.35, y + r * 0.6], 6, outline=cc, width=3)
    elif kind == "sun":
        d.pieslice([x - r * 0.55, y - r * 0.45, x + r * 0.55, y + r * 0.65], 180, 360, fill=cc)
        d.line([(x - r * 0.8, y + r * 0.12), (x + r * 0.8, y + r * 0.12)], fill=cc, width=3)
    elif kind == "laugh":
        d.arc([x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5], 20, 160, fill=cc, width=4)
        d.ellipse([x - r * 0.3 - 4, y - r * 0.3 - 4, x - r * 0.3 + 4, y - r * 0.3 + 4], fill=cc)
        d.ellipse([x + r * 0.3 - 4, y - r * 0.3 - 4, x + r * 0.3 + 4, y - r * 0.3 + 4], fill=cc)
    elif kind == "ball":
        d.ellipse([x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55], outline=cc, width=3)
        d.line([(x, y - r * 0.55), (x, y + r * 0.55)], fill=cc, width=2)
        d.arc([x - r * 0.9, y - r * 0.55, x + r * 0.2, y + r * 0.55], 300, 60, fill=cc, width=2)
    elif kind == "meal":
        d.ellipse([x - r * 0.6, y - r * 0.25, x + r * 0.6, y + r * 0.35], outline=cc, width=3)
        d.ellipse([x - r * 0.3, y - r * 0.12, x + r * 0.3, y + r * 0.2], outline=cc, width=2)


def moment_orb(d, x, y, kind, lbl, a, dust=0.0, c=WHITE):
    """A glowing ordinary moment; dust>0 crumbles it into rising particles."""
    r = 44
    if dust < 1:
        aa = a * (1 - dust)
        d.ellipse([x - r - 10, y - r - 10, x + r + 10, y + r + 10], fill=col(c, aa * 0.12))
        d.ellipse([x - r, y - r, x + r, y + r], outline=col(c, aa), width=4)
        icon(d, kind, x, y, r, aa, c)
        label(d, x, y + r + 28, lbl, aa, 20, GREY if c == WHITE else c)
    if dust > 0:
        for j in range(18):
            ang = j * 2.4
            dist = 20 + 140 * dust * (0.5 + (j % 5) / 6)
            px = x + math.cos(ang) * dist * 0.6 - 40 * dust
            py = y + math.sin(ang) * dist * 0.4 - 120 * dust * (0.4 + (j % 3) / 3)
            pa = a * (1 - dust) * 0.9
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=col(c, pa))


def conveyor_scene(d, t, dur, a, speed=260.0, running=True, walking=True, spawn_from=0, fading_ghosts=False):
    belt(d, t, a, speed, running)
    # SOMEDAY door, tiny, at the far end of the belt
    dx, dbase = BX1 - 60, BELT_Y - 4
    d.rectangle([dx - 26, dbase - 70, dx + 26, dbase], fill=col(WHITE, a * 0.9))
    pill(d, dx, dbase - 100, "SOMEDAY", a * 0.8, 18)
    walker(d, CHAR_X, BELT_Y - 4, 1.05, a, t, walking)
    if not running and not walking:
        return
    for i, (lbl, kind) in enumerate(MOMENTS):
        st = (i - spawn_from) * 1.25 - 0.6
        if t < st:
            continue
        x = BX1 - 120 - speed * 1.15 * (t - st)
        if x < BX0 + 60:
            continue
        passed = clamp((CHAR_X + 40 - x) / 160)
        moment_orb(d, x, BELT_Y - 150 - 30 * (i % 2), kind, lbl, a * ramp(t, st, 0.3), dust=passed)


def ground(d, a, y=BELT_Y, x0=140, x1=W - 140, c=WHITE):
    polyline(d, [(x0, y), (x1, y)], a, col(c, 0.5), 3)


def clock(d, x, y, r, a, t):
    d.ellipse([x - r, y - r, x + r, y + r], outline=col(WHITE, a), width=4)
    for ang, ln in ((t * 2.0, 0.75), (t * 0.25, 0.5)):
        d.line([(x, y), (x + math.sin(ang) * r * ln, y - math.cos(ang) * r * ln)], fill=col(WHITE, a), width=4)


def ghost_outline(d, x, y, a, kind="orb"):
    if kind == "orb":
        pts = [(x + 40 * math.cos(q / 20 * 2 * math.pi), y + 40 * math.sin(q / 20 * 2 * math.pi)) for q in range(21)]
        dashed(d, pts, col(WHITE, a), 3, 10, 8)
    else:
        dashed_person(d, x, y, 0.9, a, DIMW)


# ------------------------------------------------------------------ scenes (one per spoken line)
def s_hook(d, t, dur):
    a = 1.0
    hallway(d, a)
    f = lerp(0.42, 0.42, 0) - 0.2 * ease((t - dur * 0.7) / (dur * 0.3))  # the door slips away at the end
    door(d, f, a)
    walker(d, VPX, floor_y(0.78), 0.9, a, t)
    headline(d, TITLE, t)


def l_preparing(d, t, dur):  # hook line: walking toward SOMEDAY, it recedes
    hallway(d, 1)
    f = 0.42 - 0.18 * ease((t - dur * 0.75) / (dur * 0.25))
    door(d, f, 1)
    walker(d, VPX, floor_y(0.78), 0.9 + 0.05 * clamp(t / dur), 1, t)


def make_sign_scene(sign):
    def sc(d, t, dur):
        hallway(d, 1)
        pages(d, t, ramp(t, 0.1, 0.4))
        reach = ease(t / (dur * 0.6))
        f = 0.36 - 0.16 * ease((t - dur * 0.6) / (dur * 0.4))  # he gets close, then it slides away again
        door(d, f, 1, sign)
        walker(d, VPX, floor_y(0.78), 0.92 + 0.06 * reach, 1, t)
        # outstretched arm toward the door
        hx = VPX + 40
        polyline(d, [(hx, floor_y(0.78) - 80), (hx + 50 * reach, floor_y(0.78) - 120 * reach - 70)], ramp(t, 0.2, 0.3), WHITE, 7)
    return sc


def l_moving_future(d, t, dur):  # switch to the side view: the floor is a conveyor
    conveyor_scene(d, t, dur, ramp(t, 0, 0.4), spawn_from=99)
    for i, s in enumerate(("AFTER SCHOOL", "WHEN I HAVE MONEY", "WHEN LIFE GETS EASIER")):
        x = BX1 - 200 - 260 * ((t * 0.35 + i * 0.33) % 1) * 3
        if BX0 < x < BX1 - 80:
            pill(d, x, BELT_Y - 260 - 40 * i, s, 0.75, 20, inverted=False)


def l_disappearing(d, t, dur):  # glowing moments pass him and crumble
    conveyor_scene(d, t, dur, 1)


def l_conversations(d, t, dur):
    ground(d, 1)
    person(d, W / 2 - 330, BELT_Y, 1.15, ramp(t, 0.1), GREY)
    from kit import bubble
    bubble(d, W / 2 - 150, BELT_Y - 270, "AND THEN I REALIZED...", ramp(t, 0.3, 0.3) * (1 - 0.7 * ramp(t, dur * 0.6, 0.8)), 26)
    person(d, W / 2 + 260, BELT_Y, 1.15, 1)
    clock(d, W / 2 + 400, BELT_Y - 300, 52, ramp(t, 0.4, 0.3), t)
    if t > dur * 0.6:
        ghost_outline(d, W / 2 - 330, BELT_Y, ramp(t, dur * 0.6, 0.5) * 0.5, kind="person")


def l_afternoons(d, t, dur):
    ground(d, 1)
    sink = ease(t / dur)
    r = 130 * (1 - 0.85 * sink)  # the sun sinks into the horizon and fades
    sy = BELT_Y
    d.pieslice([W / 2 - r, sy - r, W / 2 + r, sy + r], 180, 360, fill=col(WARM, 0.85 * (1 - 0.8 * sink)))
    for i in range(7):
        ang = math.radians(200 + i * 23)
        d.line([(W / 2 + math.cos(ang) * (r + 20), sy + math.sin(ang) * (r + 20)),
                (W / 2 + math.cos(ang) * (r + 50), sy + math.sin(ang) * (r + 50))], fill=col(WARM, 0.7 * (1 - sink)), width=4)
    ground(d, 1)
    person(d, W / 2 + 420, BELT_Y, 1.0, 1)
    clock(d, W / 2 + 540, BELT_Y - 260, 44, 0.8, t * 3)
    pts = [(W / 2 + 130 * math.cos(math.radians(q)), BELT_Y + 130 * math.sin(math.radians(q))) for q in range(180, 361, 10)]
    dashed(d, pts, col(WHITE, 0.35 * sink), 3, 12, 8)


def l_postpone(d, t, dur):
    ground(d, 1)
    person(d, W / 2 - 360, BELT_Y, 1.05, 1)
    pill(d, W / 2 - 360, BELT_Y - 230, "LATER", ramp(t, 0.4, 0.3), 22)
    appear, vanish = ramp(t, 0.2, 0.4), ramp(t, dur * 0.55, 0.6)
    w, h = 150, 300
    x0 = W / 2 + 240
    if vanish < 1:
        d.rectangle([x0 - w / 2, BELT_Y - h, x0 + w / 2, BELT_Y], fill=col(WHITE, appear * (1 - vanish) * 0.9))
        pill(d, x0, BELT_Y - h - 40, "AN EXPERIENCE", appear * (1 - vanish), 20)
    dashed(d, [(x0 - w / 2, BELT_Y), (x0 - w / 2, BELT_Y - h), (x0 + w / 2, BELT_Y - h), (x0 + w / 2, BELT_Y)],
           col(WHITE, 0.4 * vanish), 3, 14, 10)


def l_stops(d, t, dur):  # he stops; the belt keeps moving without him
    belt(d, t, 1, running=True)
    walker(d, CHAR_X, BELT_Y - 4, 1.05, 1, t, walking=False)
    # a couple of last orbs ride away and crumble
    for i, (lbl, kind) in enumerate(MOMENTS[:2]):
        x = CHAR_X + 260 + 420 * i - 260 * t
        if BX0 + 60 < x < BX1:
            moment_orb(d, x, BELT_Y - 150, kind, lbl, 0.8, dust=clamp((CHAR_X + 40 - x) / 160))
    # footprints of the belt's motion behind him
    dx, dbase = BX1 - 60, BELT_Y - 4
    d.rectangle([dx - 26, dbase - 70, dx + 26, dbase], fill=col(WHITE, 0.5))


def ghosts_hall(d, t, a, s=1.0):
    """He has turned around: behind him, a corridor of faint outlines of everything he walked past."""
    def P(x, y):
        return (W / 2 + (x - W / 2) * s, CY + (y - CY) * s)
    hallway(d, a * 0.8, s)
    base = floor_y(0.95)
    f = 0.85
    for k in range(9):
        y = floor_y(f)
        for side in (-1, 1):
            x = VPX + side * 520 * f
            px, py = P(x, y - 120 * f)
            pts = [(px + 40 * f * s * math.cos(q / 16 * 2 * math.pi), py + 40 * f * s * math.sin(q / 16 * 2 * math.pi)) for q in range(17)]
            dashed(d, pts, col(WHITE, a * 0.45 * f * ramp(t, 0.2 + k * 0.12, 0.4)), 2, 8, 6)
            if k % 2 == 0:
                gx, gy = P(VPX + side * 300 * f, y)
                dashed_person(d, gx, gy, 0.8 * f * s, a * 0.35 * f * ramp(t, 0.3 + k * 0.12, 0.4), DIMW)
        f *= 0.8
    cx, cy = P(VPX, base)
    person(d, cx, cy, 1.0 * s, a)


def l_turns(d, t, dur):
    ghosts_hall(d, t, 1)


def l_pullback(d, t, dur):  # camera pulls back: the hallway of missed moments is enormous
    s = lerp(1.0, 0.42, ease(t / (dur * 0.9)))
    ghosts_hall(d, t + 3, 1, s)


def warm_glow(d, x, y, r, a):
    for i in range(14):  # many faint layers so the light has no visible rings
        k = 1.0 - i * 0.065
        d.ellipse([x - r * k * 1.6, y - r * k, x + r * k * 1.6, y + r * k], fill=col(WARM, a * 0.016))


def l_steps_off(d, t, dur):
    a = 1
    belt(d, t, a * (1 - 0.6 * ramp(t, dur * 0.5, 0.8)), running=True, x1=W / 2 - 40)
    step = ease((t - 0.3) / 1.2)
    x = lerp(CHAR_X, W / 2 + 140, step)
    y = lerp(BELT_Y - 4, BELT_Y + 60, ease((t - 0.6) / 0.6))
    warm_glow(d, W / 2 + 300, BELT_Y - 80, 380, ramp(t, 0.8, 1.2))
    ground(d, ramp(t, 0.5, 0.6), BELT_Y + 60, W / 2 - 80, W - 140, WARM)
    walker(d, x, y, 1.05, a, t, walking=step < 1)
    if t > 1.0:
        orb_x, orb_y = W / 2 + 330, BELT_Y - 70
        moment_orb(d, orb_x, orb_y, "sun", "THIS MOMENT", ramp(t, 1.0, 0.6), c=WARM)


def l_holds(d, t, dur):
    warm_glow(d, W / 2 + 40, BELT_Y - 60, 460, 1)
    ground(d, 1, BELT_Y + 60, 140, W - 140, WARM)
    person(d, W / 2, BELT_Y + 60, 1.1, 1)
    oy = BELT_Y - 130 + 8 * math.sin(t * 2.2)
    d.ellipse([W / 2 + 70 - 26, oy - 26, W / 2 + 70 + 26, oy + 26], fill=col(WARM, 0.95))
    d.ellipse([W / 2 + 70 - 50, oy - 50, W / 2 + 70 + 50, oy + 50], fill=col(WARM, 0.15))
    # the SOMEDAY door, still there, small and far away
    d.rectangle([W - 330, BELT_Y - 30, W - 300, BELT_Y + 30], fill=col(WHITE, 0.5))
    label(d, W - 315, BELT_Y - 60, "SOMEDAY", 0.5, 18, GREY)


def l_still(d, t, dur):  # the world becomes still for the first time
    warm_glow(d, W / 2, BELT_Y - 60, 520, 1)
    ground(d, 1, BELT_Y + 60, 140, W - 140, WARM)
    person(d, W / 2, BELT_Y + 60, 1.1, 1)
    pulse = 1 + 0.12 * math.sin(t * 3)
    oy = BELT_Y - 130
    d.ellipse([W / 2 + 70 - 26 * pulse, oy - 26 * pulse, W / 2 + 70 + 26 * pulse, oy + 26 * pulse], fill=col(WARM, 0.95))
    for i in range(14):  # motes hanging motionless in the air
        x = W / 2 - 600 + (i * 97) % 1200
        y = 360 + (i * 53) % 300
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col(WARM, 0.5))


def l_payoff(d, t, dur):  # the drop: walking again, beside the camera, world alive; wide shot
    s = lerp(1.0, 0.62, ease(t / dur))
    def P(x, y):
        return (W / 2 + (x - W / 2) * s, CY + 120 + (y - CY - 120) * s)
    warm_glow(d, *P(W / 2, BELT_Y - 40), 700 * s, 1)
    gy = BELT_Y + 60
    polyline(d, [P(-400, gy), P(W + 400, gy)], 1, col(WARM, 0.6), 3)
    for i in range(26):  # small living details: grass ticks, warm lights, stars
        x = -300 + i * 105
        bx, by = P(x, gy)
        d.line([(bx, by), (bx - 6 * s, by - 18 * s)], fill=col(WARM, 0.5), width=2)
        if i % 3 == 0:
            ox, oy = P(x + 30, gy - 180 - (i * 37) % 160)
            r = 9 * s * (1 + 0.2 * math.sin(t * 2 + i))
            d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=col(WARM, 0.75))
        sx, sy = P(x * 1.1, 300 + (i * 71) % 180)
        d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=col(WHITE, 0.4 + 0.3 * math.sin(t * 3 + i)))
    px, py = P(W / 2 - 60 + 40 * t, gy)
    walker(d, px, py, 1.1 * s, 1, t)
    ox, oy = P(W / 2 + 10 + 40 * t, gy - 190 + 6 * math.sin(t * 2))
    d.ellipse([ox - 22 * s, oy - 22 * s, ox + 22 * s, oy + 22 * s], fill=col(WARM, 0.95))
    dx, dy = P(W - 200, gy)
    d.rectangle([dx - 12 * s, dy - 50 * s, dx + 12 * s, dy], fill=col(WHITE, 0.45))


# ------------------------------------------------------------------ script
SPEC = [
    ("You can spend your entire life preparing to live… and never notice that you're already living it.", l_preparing, "PREPARING ALREADY LIVING"),
    ("You tell yourself you'll enjoy life when you finish school.", make_sign_scene("AFTER SCHOOL"), "ENJOY SCHOOL"),
    ("When you have more money.", make_sign_scene("WHEN I HAVE MONEY"), "MONEY"),
    ("When things finally become easier.", make_sign_scene("WHEN LIFE GETS EASIER"), "EASIER"),
    ("So you keep moving everything you want into the future.", l_moving_future, "EVERYTHING FUTURE"),
    ("But while you're waiting for the perfect moment, ordinary moments are disappearing.", l_disappearing, "WAITING ORDINARY DISAPPEARING"),
    ("The conversations you barely listen to.", l_conversations, "CONVERSATIONS BARELY"),
    ("The afternoons you spend waiting for tomorrow.", l_afternoons, "AFTERNOONS TOMORROW"),
    ("The experiences you postpone because you think you'll have more time later.", l_postpone, "EXPERIENCES POSTPONE LATER"),
    ("And one day, you might look back and realize something uncomfortable…", l_stops, "LOOK BACK UNCOMFORTABLE"),
    ("You were so focused on building the life you wanted…", l_turns, "FOCUSED BUILDING WANTED"),
    ("that you forgot to experience the life you already had.", l_pullback, "FORGOT EXPERIENCE ALREADY"),
    ("You don't have to stop improving.", l_steps_off, "STOP IMPROVING"),
    ("You don't have to abandon your goals.", l_holds, "ABANDON GOALS"),
    ("Just remember…", l_still, "REMEMBER"),
    ("The future is something you're building. But the present is the only part you actually get to live.", l_payoff, "FUTURE BUILDING PRESENT ONLY LIVE"),
    ("Follow for daily motivation, and become 1% better every day.", None, None),
]
DROP_LINE = 15


def with_caption(fn, text, acc):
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
