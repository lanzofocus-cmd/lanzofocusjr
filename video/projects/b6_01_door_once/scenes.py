"""THE DOOR THAT OPENS ONLY ONCE — four mindsets, four doors, one chance each.

World: a tall dark stone hallway lit by wall torches. Behind the four characters the entrance gate slams shut; ahead
stand four doors: a GLOWING one with gold light leaking from its seams, a GIANT ornate one with a crown crest, a small
SCRATCHED one covered in marks, and a PLAIN one with a little lamp that flickers 3 times, pause, 3 times.
MOTIVATION (orange, flame) sprints for the light, which dies before he arrives. EGO (purple, crown) shoves open the
giant door onto a brick wall. OBSESSION (red, spikes) studies the scratches and rattles the handle. DISCIPLINE (blue,
headband) quietly tests each door and reads the lamp. The hall collapses; Discipline opens the plain door and holds it
while it shrinks until the other three are through, then slips in last. Outside: dawn, and the sign.
"""
import math
import random
from render import W, H, WHITE, GREY, font, clamp, ramp, lerp, col, polyline
from story import (Cam, cam_lerp, sstep, pulse, mix, dimc, glow, tpoly, overlay, draw_sky, fog, figure, particles,
                   top_caption, final_card, stage_end, shake, dust, flash, word_reveal)
from kit import s_follow
from story import _on_layer

TITLE = ("THE DOOR THAT", "OPENS ONLY ONCE")
OUTPUT = "151_The_Door_That_Opens_Only_Once_16x9.mp4"
LINES = [
    "They were given four chances… but each one could only be used once.",
    "Motivation rushed toward the brightest opportunity.",
    "Ego chose the biggest door… just to prove he could.",
    "Obsession refused to stop searching—even when nothing seemed to work.",
    "Discipline noticed something everyone else missed.",
    "",
    "",
    "The opportunity wasn't rare. The person you became while chasing it was.",
    "",
    "",
]
SILENT = {5: 5.0, 6: 5.4, 8: 3.6}
GAPS = {0: 1.0, 1: 2.0, 2: 2.0, 3: 1.8, 4: 2.8, 7: 2.6}

MOT = (255, 150, 50, 255)
EGO = (190, 110, 255, 255)
OBS = (255, 62, 72, 255)
DIS = (90, 165, 255, 255)
GOLD = (255, 205, 110)
STONE = (38, 36, 52, 255)
CH = 290
WHO = {"MOT": (MOT, ("flame",), "MOTIVATION"), "EGO": (EGO, ("crown",), "EGO"),
       "OBS": (OBS, ("spikes",), "OBSESSION"), "DIS": (DIS, ("headband",), "DISCIPLINE")}
# doors: x centre, width, height
DOORS = [(-900, 230, 450), (-300, 380, 720), (300, 220, 430), (900, 200, 410)]
LAMP = (900, -470)


def lamp_on(t):
    ph = t % 1.8
    return any(a <= ph < a + 0.13 for a in (0.0, 0.3, 0.6))


def hall(d, cam, t, collapse=0.0, torch=1.0):
    d.rectangle([0, 0, W, H], fill=(14, 13, 22, 255))
    # back wall of big stone blocks
    for row in range(-12, 1):
        y0, y1 = row * 90, row * 90 + 88
        off = (row % 2) * 120
        for k in range(-14, 15):
            x0 = k * 240 + off
            r = random.Random(row * 99 + k)
            a, b = cam.p(x0 + 3, y0), cam.p(x0 + 237, y1)
            if b[0] < -10 or a[0] > W + 10:
                continue
            d.rectangle([a[0], a[1], b[0], b[1]], fill=dimc(STONE, r.uniform(0.75, 1.1)))
    # floor in perspective-ish bands
    gy = cam.p(0, 0)[1]
    if gy < H:
        d.rectangle([0, gy, W, H], fill=(28, 26, 38, 255))
        for k in range(1, 8):
            y = gy + (H - gy) * (k / 8) ** 1.6
            d.line([(0, y), (W, y)], fill=(36, 34, 48, 255), width=2)
        for k in range(-12, 13):
            x0, _ = cam.p(k * 240, 0)
            d.line([(x0, gy), (W / 2 + (x0 - W / 2) * 2.2, H)], fill=(36, 34, 48, 255), width=2)
    # ceiling beams
    cy = cam.p(0, -1000)[1]
    if cy > 0:
        d.rectangle([0, 0, W, cy], fill=(10, 9, 16, 255))
    # torches between doors
    for x in (-1250, -600, 0, 600, 1250):
        sx, sy = cam.p(x, -520)
        f = torch * (0.75 + 0.25 * math.sin(t * 9 + x) * math.sin(t * 5.3 + x * 0.3))
        glow(d, sx, sy, cam.s(420), (255, 150, 70), 0.35 * f)
        d.rectangle([sx - cam.s(10), sy, sx + cam.s(10), sy + cam.s(70)], fill=(70, 50, 40, 255))
        d.polygon([(sx - cam.s(18), sy), (sx, sy - cam.s(55) * f), (sx + cam.s(18), sy)], fill=(255, 170, 70, 255))
    # cracks while collapsing
    if collapse > 0:
        r = random.Random(4)
        for c in range(9):
            x, y = r.uniform(-1300, 1300), -1000
            pts = [cam.p(x, y)]
            n = int(1 + 10 * clamp(collapse * 1.4 - c * 0.05))
            for j in range(n):
                x += r.uniform(-90, 90)
                y += r.uniform(60, 120)
                pts.append(cam.p(x, y))
            if len(pts) > 1:
                polyline(d, pts, 1, (8, 6, 10, 255), max(2, int(cam.s(8))))


def falling_stones(d, cam, t, k, seed=1):
    if k <= 0:
        return
    r = random.Random(seed)
    for i in range(int(26 * k)):
        t0 = r.uniform(0, 4)
        tt = (t - t0) % 2.2
        x = r.uniform(-1400, 1400)
        y = -1050 + 0.5 * 2600 * tt * tt
        if y > 160:
            continue
        s = r.uniform(30, 90)
        a, b = cam.p(x - s, y - s * 0.7), cam.p(x + s, y + s * 0.7)
        d.rectangle([a[0], a[1], b[0], b[1]], fill=(70, 66, 84, 255))
    fog(d, W / 2, H * 0.75, W * 1.6, 0.25 * k, (120, 110, 130))


def door(d, cam, i, t, gone=0.0, **kw):
    if gone >= 1:
        return None
    if gone > 0:
        return _on_layer(_door, d, 1 - gone, cam, i, t, sink=gone, **kw)
    return _door(d, cam, i, t, **kw)


def _door(d, cam, i, t, sink=0.0, open_=0.0, light=0.0, inside="dark", sealed=0.0, shake_=0.0, scale=1.0, glow_seams=0.0,
         scratch_glow=0.0):
    x, w, h = DOORS[i]
    gone = 0.0
    w, h = w * scale, h * scale
    dy = sink * 140
    jx = math.sin(t * 60) * 8 * shake_
    x0, x1, y0, y1 = x - w / 2 + jx, x + w / 2 + jx, -h + dy, dy
    a, b = cam.p(x0, y0), cam.p(x1, y1)
    al = 1 - gone
    fr = cam.s(26)
    # frame
    frame_c = (110, 90, 70, 255) if i != 1 else (160, 130, 70, 255)
    d.rectangle([a[0] - fr, a[1] - fr, b[0] + fr, b[1]], fill=col(frame_c, al))
    if i == 1:  # crown crest over the giant door
        cx, cy = (a[0] + b[0]) / 2, a[1] - fr * 2.2
        s = cam.s(60)
        d.polygon([(cx - s, cy + s * 0.5), (cx - s, cy - s * 0.3), (cx - s * 0.5, cy + s * 0.1), (cx, cy - s * 0.6),
                   (cx + s * 0.5, cy + s * 0.1), (cx + s, cy - s * 0.3), (cx + s, cy + s * 0.5)], fill=col((255, 205, 90, 255), al))
    # what is behind the opening
    if inside == "light":
        c = mix((20, 16, 20, 255), (255, 235, 180, 255), light)
    elif inside == "wall":
        c = (60, 45, 45, 255)
    elif inside == "dawn":
        c = mix((40, 30, 30, 255), (255, 240, 210, 255), light)
    else:
        c = (8, 7, 12, 255)
    d.rectangle([a[0], a[1], b[0], b[1]], fill=col(c, al))
    if inside == "wall" and open_ > 0.1:   # the dead end: bricks right behind the door
        bw = (b[0] - a[0]) / 4
        bh = (b[1] - a[1]) / 9
        for rr in range(9):
            for k in range(5):
                xx = a[0] + k * bw - (rr % 2) * bw / 2
                d.rectangle([max(a[0], xx + 2), a[1] + rr * bh + 2, min(b[0], xx + bw - 2), a[1] + (rr + 1) * bh - 2],
                            fill=(110, 60, 50, 255))
    if light > 0.05 and inside in ("light", "dawn"):
        glow(d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, cam.s(w * 2.2), GOLD, 0.6 * light * al)
        tpoly(d, [(a[0], b[1]), (b[0], b[1]), (b[0] + cam.s(400) * light, b[1] + cam.s(300)), (a[0] - cam.s(400) * light, b[1] + cam.s(300))],
              GOLD + (int(110 * light * al),))
    # the leaf, hinged on the left
    ang = open_ * 1.35
    lw = (b[0] - a[0]) * math.cos(ang)
    k = (b[0] - a[0]) * math.sin(ang) * 0.14
    leaf_c = {0: (120, 85, 60, 255), 1: (140, 100, 55, 255), 2: (100, 80, 70, 255), 3: (95, 90, 100, 255)}[i]
    pts = [(a[0], a[1]), (a[0] + lw, a[1] - k), (a[0] + lw, b[1] + k), (a[0], b[1])]
    d.polygon(pts, fill=col(dimc(leaf_c, 1 - 0.3 * open_), al), outline=col((30, 20, 20, 255), al))
    if open_ < 0.3:
        hx = a[0] + lw * 0.85
        hy = (a[1] + b[1]) / 2 + math.sin(t * 50) * cam.s(8) * shake_
        d.ellipse([hx - cam.s(14), hy - cam.s(14), hx + cam.s(14), hy + cam.s(14)], fill=col((210, 180, 90, 255), al))
        if i == 1:
            for j in range(3):   # gold trim panels
                yy = lerp(a[1], b[1], (j + 0.5) / 3)
                d.rectangle([a[0] + lw * 0.12, yy - (b[1] - a[1]) * 0.13, a[0] + lw * 0.88, yy + (b[1] - a[1]) * 0.13],
                            outline=col((220, 180, 80, 255), al), width=max(1, int(cam.s(6))))
        if i == 2:   # scratches: random marks plus chevrons that point right, toward the plain door
            r = random.Random(7)
            sc = mix((60, 45, 40, 255), (255, 210, 120, 255), scratch_glow)
            for j in range(18):
                sx, sy = lerp(a[0], a[0] + lw, r.uniform(0.1, 0.9)), lerp(a[1], b[1], r.uniform(0.1, 0.9))
                L = cam.s(r.uniform(14, 34))
                d.line([(sx, sy), (sx + L * 0.6, sy + L)], fill=col(sc, al), width=max(1, int(cam.s(3))))
            for j in range(4):
                cx_, cy_ = lerp(a[0], a[0] + lw, 0.3 + 0.12 * (j % 2)), lerp(a[1], b[1], 0.25 + j * 0.15)
                s = cam.s(30)
                d.line([(cx_, cy_ - s), (cx_ + s, cy_), (cx_, cy_ + s)], fill=col(sc, al), width=max(2, int(cam.s(6))))
                if scratch_glow > 0.1:
                    glow(d, cx_ + s / 2, cy_, s * 2.5, GOLD, 0.4 * scratch_glow)
    if glow_seams > 0 and open_ < 0.2:   # gold light leaking from the glowing door's edges
        gl = glow_seams * (0.8 + 0.2 * math.sin(t * 4))
        glow(d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, cam.s(w * 1.8), GOLD, 0.5 * gl * al)
        for e in ((a[0], a[1], a[0] + cam.s(6), b[1]), (b[0] - cam.s(6), a[1], b[0], b[1]), (a[0], b[1] - cam.s(6), b[0], b[1])):
            d.rectangle(e, fill=col(GOLD + (255,), gl * al))
    if sealed > 0:   # a used door: slammed, with a glowing red X burned across it
        s = sealed * al
        polyline(d, [(a[0] + cam.s(20), a[1] + cam.s(30)), (b[0] - cam.s(20), b[1] - cam.s(30))], 1, col((255, 60, 60, 255), s), max(3, int(cam.s(14))))
        polyline(d, [(b[0] - cam.s(20), a[1] + cam.s(30)), (a[0] + cam.s(20), b[1] - cam.s(30))], 1, col((255, 60, 60, 255), s), max(3, int(cam.s(14))))
        glow(d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, cam.s(w), (255, 60, 60), 0.3 * s)
    if i == 3:   # the little lamp over the plain door
        lx, ly = cam.p(LAMP[0] + jx, LAMP[1] * scale + dy)
        on = lamp_on(t)
        r = cam.s(20) * scale
        d.ellipse([lx - r, ly - r, lx + r, ly + r], fill=col((255, 240, 190, 255) if on else (90, 80, 70, 255), al))
        if on:
            glow(d, lx, ly, r * 9, (255, 230, 160), 0.7 * al)
    return a, b


def char(d, cam, who, x, y, t, mode="stand", name=True, **kw):
    c, acc, nm = WHO[who]
    fx, fy = cam.p(x, y)
    figure(d, fx, fy, cam.s(CH), c, mode=mode, phase=kw.pop("phase", t * 6), face=kw.pop("face", 1), acc=acc,
           name=nm if name else "", **kw)


def lineup(d, cam, t, skip=(), **modes):
    pos = {"MOT": -450, "EGO": -150, "OBS": 150, "DIS": 450}
    for w, x in pos.items():
        if w in skip:
            continue
        m = modes.get(w, {})
        char(d, cam, w, x, 160, t, **({"mode": "stand"} | m))


# ---------------------------------------------------------------- scenes
def s0_hook(d, t, dur):
    p = t / dur
    # the entrance gate behind them crashes down: BOOM; dust; then the camera rushes toward the four doors
    slam = sstep(ramp(t, 0.15, 0.35))
    cam = cam_lerp((-1500, -420, 0.62), (0, -380, 0.66), sstep(ramp(p, 0.3, 0.45)))
    if p > 0.75:
        cam = cam_lerp((0, -380, 0.66), (0, -330, 0.8), sstep(ramp(p, 0.75, 0.25)))
    shake(cam, t, 18 * (1 - ramp(t, 0.5, 0.8)) * (t > 0.48))
    hall(d, cam, t)
    for i in range(4):
        door(d, cam, i, t, glow_seams=1.0 if i == 0 else 0.0)
    # the portcullis gate on the far left
    gx = -1750
    gy = lerp(-900, 0, slam)
    for k in range(7):
        x = gx - 240 + k * 80
        d.line([cam.p(x, -1000), cam.p(x, gy)], fill=(90, 85, 100, 255), width=max(2, int(cam.s(18))))
    for k in range(int((gy + 1000) / 140)):
        y = -1000 + k * 140 + 70
        d.line([cam.p(gx - 260, y), cam.p(gx + 260, y)], fill=(90, 85, 100, 255), width=max(2, int(cam.s(14))))
    if 0.48 < t < 1.3:
        particles(d, *cam.p(gx, 0), cam.s(500), ramp(t, 0.48, 0.8), (140, 130, 150), n=24, seed=3, rise=0.4, size=10)
    look = -1 if t < 1.6 else 1
    lineup(d, cam, t, MOT={"mode": "stand", "face": look}, EGO={"face": look}, OBS={"face": look, "mode": "crouch"},
           DIS={"face": look})
    top_caption(d, ["THEY WERE GIVEN FOUR CHANCES…", "BUT EACH ONE COULD ONLY BE USED ONCE."], t, dur, accent={"FOUR", "ONCE."})


def s1_motivation(d, t, dur):
    p = t / dur
    # Motivation sprints at the glowing door; it swings open in a blaze; the light dies before he gets there
    run = sstep(ramp(p, 0.05, 0.4))
    x = lerp(-450, -900, run)
    y = lerp(160, 30, run)
    op = sstep(ramp(p, 0.15, 0.15))
    light = sstep(ramp(p, 0.15, 0.1)) * (1 - sstep(ramp(p, 0.36, 0.16)))
    sealed = sstep(ramp(p, 0.62, 0.1))
    if sealed > 0:
        op = 1 - sstep(ramp(p, 0.55, 0.07))
    cam = cam_lerp((-200, -380, 0.7), (-750, -360, 0.95), sstep(ramp(p, 0.0, 0.45)))
    hall(d, cam, t)
    door(d, cam, 0, t, open_=op, light=light, inside="light", sealed=sealed, glow_seams=1 - op)
    for i in (1, 2, 3):
        door(d, cam, i, t)
    lineup(d, cam, t, skip=("MOT",), EGO={"face": -1}, OBS={"face": -1}, DIS={"face": -1})
    if run < 0.98:
        char(d, cam, "MOT", x, y, t, mode="run", face=-1, phase=t * 14, streak=1.0, lean=0.25, mouth=0.6)
    else:
        char(d, cam, "MOT", x, y, t, mode="slump" if p > 0.5 else "stand", face=-1, tired=1.0 if p > 0.5 else 0, head_down=p > 0.6)
    top_caption(d, ["MOTIVATION RUSHED TOWARD", "THE BRIGHTEST OPPORTUNITY."], t, dur, accent={"MOTIVATION", "BRIGHTEST"})


def s2_ego(d, t, dur):
    p = t / dur
    # Ego glances at the others, struts to the giant door and shoves it open with both hands: a brick wall. Silence.
    walk = sstep(ramp(p, 0.05, 0.3))
    x = lerp(-150, -300, walk)
    y = lerp(160, 20, walk)
    op = sstep(ramp(p, 0.38, 0.25))
    sealed = sstep(ramp(p, 0.82, 0.08))
    if sealed > 0:
        op = 1 - sstep(ramp(p, 0.76, 0.06))
    cam = cam_lerp((-400, -420, 0.72), (-300, -450, 0.82), sstep(p))
    hall(d, cam, t)
    door(d, cam, 0, t, sealed=1.0)
    door(d, cam, 1, t, open_=op, inside="wall", sealed=sealed)
    for i in (2, 3):
        door(d, cam, i, t)
    char(d, cam, "MOT", -900, 40, t, mode="slump", face=1, tired=1.0, name=False)
    lineup(d, cam, t, skip=("MOT", "EGO"), OBS={"face": -1}, DIS={"face": -1})
    mode = "walk" if walk < 0.98 else ("pull" if p < 0.62 else "stand")
    char(d, cam, "EGO", x - (60 if mode == "pull" else 0), y, t, mode=mode, face=-1 if walk < 0.98 else 1, phase=t * 5,
         look=0.6 if p < 0.15 else 0.0, mouth=0.6 if p < 0.4 else 0.0, eyes=None if p < 0.65 else "wide")
    top_caption(d, ["EGO CHOSE THE BIGGEST DOOR…", "JUST TO PROVE HE COULD."], t, dur, accent={"BIGGEST", "PROVE"})


def s3_obsession(d, t, dur):
    p = t / dur
    # Obsession kneels at the scratched door, studies the marks, then rattles the handle again and again
    cam = cam_lerp((200, -380, 0.8), (300, -300, 1.25), sstep(ramp(p, 0.0, 0.5)))
    rattle = 1.0 if 0.45 < p < 0.95 else 0.0
    shake(cam, t, 3 * rattle)
    hall(d, cam, t)
    door(d, cam, 0, t, sealed=1.0)
    door(d, cam, 1, t, sealed=1.0)
    door(d, cam, 2, t, shake_=rattle)
    door(d, cam, 3, t)
    mode = "kneel" if p < 0.45 else "pull"
    char(d, cam, "OBS", 220, 20, t, mode=mode, face=1, look=-0.4 if p < 0.45 else 0.0, streak=rattle, mouth=0.3 + 0.4 * rattle)
    char(d, cam, "DIS", 600, 160, t, mode="stand", face=-1)
    top_caption(d, ["OBSESSION REFUSED TO STOP SEARCHING—", "EVEN WHEN NOTHING SEEMED TO WORK."], t, dur, accent={"REFUSED", "NOTHING"})


def s4_discipline(d, t, dur):
    p = t / dur
    # Discipline walks the wall calmly, a palm on each door; at the plain door he looks up: the lamp blinks 3, pause, 3
    walk = sstep(ramp(p, 0.0, 0.4))
    x = lerp(450, 780, walk)
    zoom = sstep(ramp(p, 0.45, 0.4))
    cam = cam_lerp((500, -380, 0.8), (880, -420, 1.5), zoom)
    hall(d, cam, t)
    door(d, cam, 0, t, sealed=1.0)
    door(d, cam, 1, t, sealed=1.0)
    door(d, cam, 2, t, shake_=0.4 * (p < 0.3))
    door(d, cam, 3, t)
    char(d, cam, "OBS", 220, 20, t, mode="pull", face=1, name=False)
    char(d, cam, "DIS", x, lerp(160, 30, walk), t, mode="walk" if walk < 0.98 else "reach", face=1, phase=x / 30,
         look=-0.8 if walk >= 0.98 else 0.0, name=zoom < 0.5)
    if zoom > 0.3:   # flash counter under the lamp
        lx, ly = cam.p(LAMP[0], LAMP[1] + 60)
        ph = t % 1.8
        n = sum(1 for a in (0.0, 0.3, 0.6) if ph >= a)
        for k in range(3):
            on = k < n
            d.ellipse([lx - 50 + k * 50 - 9, ly - 9, lx - 50 + k * 50 + 9, ly + 9], fill=col((255, 230, 160, 255), (1 if on else 0.25) * zoom))
    top_caption(d, ["DISCIPLINE NOTICED SOMETHING", "EVERYONE ELSE MISSED."], t, dur, accent={"NOTICED", "MISSED."})


def s5_collapse(d, t, dur):
    p = t / dur
    # the hall starts collapsing: cracks race down, stones fall, the used doors sink away one by one;
    # Motivation runs back to his door (gone), Ego flails, the scratches flare into arrows toward the plain door;
    # Discipline opens it, warm light pours out, but he doesn't go in
    col_k = sstep(ramp(p, 0.0, 0.5))
    cam = Cam(0, -380, 0.66)
    shake(cam, t, 8 * col_k)
    hall(d, cam, t, collapse=col_k, torch=1 - 0.4 * col_k)
    falling_stones(d, cam, t, col_k)
    gone = [sstep(ramp(p, 0.25, 0.2)), sstep(ramp(p, 0.4, 0.2)), sstep(ramp(p, 0.62, 0.2))]
    door(d, cam, 0, t, sealed=1.0, gone=gone[0])
    door(d, cam, 1, t, sealed=1.0, gone=gone[1])
    door(d, cam, 2, t, scratch_glow=sstep(ramp(p, 0.3, 0.15)), gone=gone[2])
    op = sstep(ramp(p, 0.55, 0.25))
    door(d, cam, 3, t, open_=op, light=op, inside="dawn")
    mx = lerp(-900, -700, sstep(ramp(p, 0.0, 0.3)))
    char(d, cam, "MOT", mx, 60, t, mode="run" if p < 0.3 else "stand", face=-1 if p < 0.3 else 1, phase=t * 12, look=0.5 if p > 0.3 else 0,
         name=False)
    char(d, cam, "EGO", -300, 120, t, mode="flail", face=1, phase=t * 9, mouth=0.8, name=False)
    char(d, cam, "OBS", 220, 40, t, mode="point" if p > 0.4 else "kneel", face=1, mouth=0.6, name=False)
    char(d, cam, "DIS", 760, 40, t, mode="pull" if op > 0.3 else "reach", face=1, name=False)


def s6_twist(d, t, dur):
    p = t / dur
    # Discipline holds the door; the doorway shrinks; Motivation, Ego, Obsession dash through one by one;
    # Discipline ducks in last as it closes. Deep rumble, then sudden black silence.
    sc = lerp(1.0, 0.5, sstep(ramp(p, 0.05, 0.8)))
    cam = cam_lerp((300, -380, 0.8), (800, -300, 1.0), sstep(ramp(p, 0.0, 0.5)))
    shake(cam, t, 7 * (1 - ramp(p, 0.85, 0.1)))
    hall(d, cam, t, collapse=1.0, torch=0.6)
    falling_stones(d, cam, t, 1.0, seed=2)
    close = sstep(ramp(p, 0.84, 0.06))
    door(d, cam, 3, t, open_=1 - close, light=1 - close, inside="dawn", scale=sc)
    hold_x = 900 - DOORS[3][1] * sc / 2 - 70
    for k, w in enumerate(("MOT", "EGO", "OBS")):
        t0 = 0.12 + k * 0.18
        u = sstep(ramp(p, t0, 0.2))
        if u >= 1:
            continue
        x0 = (-700, -300, 220)[k]
        x = lerp(x0, 900, u)
        y = lerp(80, 0, u)
        a = 1 - ramp(u, 0.85, 0.15)
        char(d, cam, w, x, y, t, mode="run", face=1, phase=t * 13, a=a, name=False, lean=0.2, mouth=0.6)
    if p < 0.8:
        char(d, cam, "DIS", hold_x, 20, t, mode="pull", face=1, name=False, mouth=0.3)
    elif p < 0.88:
        u = ramp(p, 0.8, 0.08)
        char(d, cam, "DIS", lerp(hold_x, 900, u), 0, t, mode="crouch", face=1, a=1 - u, name=False)
    if p > 0.92:
        overlay(d, (0, 0, 0), 1.0)


def s7_payoff(d, t, dur):
    p = t / dur
    # dawn on a high plateau above the clouds; the door closes behind them and dissolves into light; the sign rises
    cam = cam_lerp((0, -420, 0.8), (0, -460, 0.7), sstep(p))
    draw_sky(d, (255, 170, 120, 255), (255, 230, 190, 255))
    sx, sy = W * 0.5, cam.p(0, -60)[1]
    glow(d, sx, sy, 900, (255, 230, 170), 0.6)
    gy = cam.p(0, 0)[1]
    d.rectangle([0, gy, W, H], fill=(190, 140, 120, 255))
    for k in range(5):
        fog(d, W * (0.1 + k * 0.2), gy + 40, 900, 0.5, (255, 240, 225))
    gone = sstep(ramp(p, 0.1, 0.35))
    dx, dyy = cam.p(-650, 0)
    if gone < 1:
        a, b = cam.p(-650 - 100, -410), cam.p(-650 + 100, 0)

        def frame(dd):
            dd.rectangle([a[0] - 18, a[1] - 18, b[0] + 18, b[1]], fill=(110, 90, 70, 255))
            dd.rectangle([a[0], a[1], b[0], b[1]], fill=(95, 90, 100, 255))
        _on_layer(frame, d, 1 - gone)
        if gone > 0:
            particles(d, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, cam.s(400), gone, GOLD, n=30, seed=5, rise=1.0, size=7)
    for k, w in enumerate(("MOT", "EGO", "OBS", "DIS")):
        char(d, cam, w, -390 + k * 260, 40, t, mode="stand", face=1, look=-0.5 if p < 0.3 else 0.2, mouth=0.4 * p, name=p > 0.15)
    # the giant sign, carved in light across the sky
    k = sstep(ramp(p, 0.08, 0.2))
    if k > 0:
        glow(d, W / 2, H * 0.34, 800, (255, 240, 200), 0.4 * k)
        word_reveal(d, W / 2, H * 0.34, "THE DOOR WAS NEVER THE TEST.", t - dur * 0.08, 1.0, 92, (90, 50, 30, 255), anchor="mm", step=0.12)
    top_caption(d, ["THE OPPORTUNITY WASN'T RARE.", "THE PERSON YOU BECAME WHILE CHASING IT WAS."], t, dur,
                accent={"RARE.", "BECAME"})


def s8_prompt(d, t, dur):
    p = t / dur
    # they turn to the horizon: far off, a storm-ringed mountain with a new door on its peak. The question.
    cam = cam_lerp((0, -460, 0.7), (500, -500, 0.62), sstep(p))
    draw_sky(d, (240, 150, 120, 255), (255, 220, 180, 255))
    mx, my = cam.p(1500, 0)
    S = 0.55
    d.polygon([(mx - cam.s(1300) * S, my), (mx, my - cam.s(1300) * S), (mx + cam.s(1300) * S, my)], fill=(90, 70, 100, 255))
    d.rectangle([mx - cam.s(40) * S, my - cam.s(1300) * S - cam.s(140) * S, mx + cam.s(40) * S, my - cam.s(1300) * S], fill=(40, 30, 40, 255))
    glow(d, mx, my - cam.s(1360) * S, cam.s(200) * S, (255, 230, 160), 0.6 + 0.3 * math.sin(t * 4))
    for k in range(4):
        fog(d, mx + cam.s(-900 + k * 600) * S, my - cam.s(900) * S, cam.s(1300) * S, 0.35, (110, 90, 120))
    gy = cam.p(0, 0)[1]
    d.rectangle([0, gy, W, H], fill=(190, 140, 120, 255))
    for k, w in enumerate(("MOT", "EGO", "OBS", "DIS")):
        char(d, cam, w, -390 + k * 260, 40, t, mode="stand", face=1, look=0.3, name=True)
    overlay(d, (0, 0, 0), 0.35 * sstep(ramp(p, 0.05, 0.2)))
    # comment bubble + question
    a = sstep(ramp(p, 0.08, 0.15))
    bx, by = W / 2, H * 0.16
    d.rounded_rectangle([bx - 46, by - 34, bx + 46, by + 30], 18, fill=(255, 255, 255, int(255 * a)))
    d.polygon([(bx - 18, by + 28), (bx - 34, by + 52), (bx + 4, by + 28)], fill=(255, 255, 255, int(255 * a)))
    for k in range(3):
        d.ellipse([bx - 26 + k * 22, by - 6, bx - 14 + k * 22, by + 6], fill=(30, 30, 40, int(255 * a)))
    final_card(d, t - dur * 0.1, dur, ["WHICH MINDSET WOULD SURVIVE", "THE NEXT CHALLENGE?"], [WHITE, (255, 210, 130, 255)], size=78,
               y=H * 0.3)


SCENES = [s0_hook, s1_motivation, s2_ego, s3_obsession, s4_discipline, s5_collapse, s6_twist, s7_payoff, s8_prompt, s_follow]
