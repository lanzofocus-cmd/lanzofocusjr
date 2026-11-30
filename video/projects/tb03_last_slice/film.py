"""TaleBros #3 - "The Last Slice" (9:16, ~20 s).

python3 projects/tb03_last_slice/voices.py   # once: record the voice lines (free Kokoro)
python3 projects/tb03_last_slice/film.py      # render + mix -> output/TaleBros_03_The_Last_Slice_9x16.mp4
python3 projects/tb03_last_slice/film.py --sheet 1.0,5.0 /tmp/sheet.jpg
"""
import math, os, sys

import cairo
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import talebros as tb  # noqa: E402
import tbfilm as F  # noqa: E402
from talebros import rgb, fs, rrect, ellipse, poly, ease, back_out, INK  # noqa: E402
from tbfilm import W, H, SR, seg, tt  # noqa: E402

END = 20.4
OUT = os.path.join(ROOT, "output", "TaleBros_03_The_Last_Slice_9x16.mp4")

# ------------------------------------------------------------------ timeline
V = F.Voices(HERE, {"n1": 0.15, "rex1": 4.2, "theo1": 7.4, "n2": 16.95},
             {"rex1": "rex", "theo1": "theo"})
TEXT = {"n1": "Three bros found a pizza... but there was only one slice left.",
        "rex1": "I found it. It's mine.", "theo1": "We should split it equally.",
        "n2": "And that's when they realized... it wasn't free."}
T_REACH = 5.65          # Rex goes for it
T_DASH = 8.0            # Theo draws the split lines
T_GRAB = 11.0           # Jax lunges
T_TAKE = 11.12          # slice in Jax's hand
T_BITE = 11.4           # one bite
T_GULP = 13.55
T_STARE = 12.6
T_SLAM = 15.0           # lid slams shut by itself
T_NOTE = 15.45          # lid springs open: the note (music drop)
T_BILL = 16.5           # the bill falls...
T_LAND = 16.75          # ...and lands
T_LOGO = 19.65

FEET, S = 1600, 1.05
POS = {"theo": 300, "rex": 540, "jax": 780}
TABLE_Y = 1400          # back edge of the table top
EDGE_Y = 1560           # front edge of the table top
HL, HR, HY = 360, 720, 1440   # lid hinge (back edge of the box)
SLICE = (540, 1497)

KEYS = [
    (0.0, 540, 1480, 2.5), (2.6, 540, 1190, 1.1), (3.9, 540, 1185, 1.12),
    (3.9, 560, 1230, 1.5), (5.6, 560, 1240, 1.55), (7.0, 560, 1390, 1.85),
    (7.0, 400, 1240, 1.5), (9.0, 420, 1270, 1.6), (11.0, 480, 1400, 1.8),
    (11.0, 650, 1230, 1.35), (12.6, 690, 1220, 1.5),
    (12.6, 540, 1200, 1.25), (15.0, 540, 1195, 1.32),
    (15.0, 540, 1230, 1.1), (15.45, 540, 1230, 1.1), (16.45, 540, 1290, 1.75),
    (16.45, 540, 1260, 1.05), (T_LOGO, 540, 1250, 1.12), (END, 540, 1248, 1.14),
]
SHAKES = [(T_SLAM + 0.2, 0.35, 22), (T_NOTE, 0.3, 12), (T_LAND, 0.45, 34), (T_BITE, 0.2, 8)]


def camera(t):
    return F.keyed_camera(KEYS, t, SHAKES)


# ------------------------------------------------------------------ kitchen (prerendered)
BX0, BY0, BW, BH, BS = -200, 200, 1480, 2300, 1.3
_bg = None


def background():
    global _bg
    if _bg is not None:
        return _bg
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, int(BW * BS), int(BH * BS))
    c = cairo.Context(s)
    c.scale(BS, BS)
    c.translate(-BX0, -BY0)
    c.rectangle(BX0, BY0, BW, BH)
    c.set_source_rgb(*rgb("#2f3a4c"))
    c.fill()
    for x in range(BX0, BX0 + BW, 90):  # wallpaper stripes
        c.rectangle(x, BY0, 45, BH)
        c.set_source_rgba(1, 1, 1, 0.03)
        c.fill()
    # window with the night city
    wx, wy, ww, wh = 40, 520, 300, 420
    rrect(c, wx, wy, ww, wh, 10)
    fs(c, rgb("#141c33"), 8)
    c.save()
    rrect(c, wx, wy, ww, wh, 10)
    c.clip()
    c.arc(wx + 220, wy + 90, 34, 0, 2 * math.pi)
    c.set_source_rgb(*rgb("#f6e7b0"))
    c.fill()
    rng = np.random.default_rng(9)
    x = wx
    while x < wx + ww:
        bw_, bh_ = rng.uniform(40, 80), rng.uniform(120, 300)
        c.rectangle(x, wy + wh - bh_, bw_ - 6, bh_)
        c.set_source_rgb(*rgb("#232a45"))
        c.fill()
        for yy in np.arange(wy + wh - bh_ + 14, wy + wh, 26):
            for xx in np.arange(x + 8, x + bw_ - 14, 16):
                if rng.random() < 0.45:
                    c.rectangle(xx, yy, 7, 11)
                    c.set_source_rgb(*rgb("#ffd36a"))
                    c.fill()
        x += bw_
    c.restore()
    c.move_to(wx + ww / 2, wy)
    c.line_to(wx + ww / 2, wy + wh)
    c.move_to(wx, wy + wh / 2)
    c.line_to(wx + ww, wy + wh / 2)
    c.set_source_rgb(*INK)
    c.set_line_width(8)
    c.stroke()
    # fridge
    fx, fy = 820, 470
    rrect(c, fx, fy, 330, 900, 26)
    fs(c, rgb("#c9d3d6"), 8)
    c.move_to(fx, fy + 330)
    c.line_to(fx + 330, fy + 330)
    c.set_line_width(6)
    c.stroke()
    for (hx, hy, hh) in ((fx + 30, fy + 120, 140), (fx + 30, fy + 400, 220)):
        rrect(c, hx, hy, 16, hh, 8)
        fs(c, rgb("#8d989c"), 4)
    for (mx, my, col) in ((fx + 140, fy + 90, "#e8403a"), (fx + 220, fy + 170, "#3aa0e8"), (fx + 180, fy + 460, "#f6bb22")):
        c.arc(mx, my, 18, 0, 2 * math.pi)
        fs(c, rgb(col), 4)
    rrect(c, fx + 120, fy + 520, 130, 160, 4)  # a drawing stuck on the fridge
    fs(c, rgb("#f3efe6"), 4)
    for k, col in enumerate(("#d8322a", "#d9b98c", "#f6bb22")):
        c.arc(fx + 150 + k * 36, fy + 580, 13, 0, 2 * math.pi)
        fs(c, rgb(col), 3)
    # shelf with mugs
    rrect(c, 330, 600, 300, 18, 4)
    fs(c, rgb("#6b4a32"), 5)
    for k in range(3):
        rrect(c, 360 + k * 90, 540, 54, 60, 8)
        fs(c, rgb(("#e8403a", "#f3efe6", "#5fcf5a")[k]), 5)
    _bg = s
    return s


def draw_lamp(c, t):
    sw = 0.0
    if t > T_SLAM + 0.2:
        sw = 0.22 * math.sin((t - T_SLAM - 0.2) * 3.2) * math.exp(-(t - T_SLAM - 0.2) * 0.25)
    if t > T_LAND:
        sw += 0.3 * math.sin((t - T_LAND) * 4) * math.exp(-(t - T_LAND) * 0.5)
    L = 560
    lx, ly = 540 + L * math.sin(sw), 200 + L * math.cos(sw)
    # light cone
    c.save()
    c.move_to(lx - 40, ly + 20)
    c.line_to(lx + 40, ly + 20)
    c.line_to(lx + 520 + 300 * sw, 1700)
    c.line_to(lx - 520 + 300 * sw, 1700)
    c.close_path()
    g = cairo.LinearGradient(0, ly, 0, 1700)
    g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.35)
    g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0.0)
    c.set_source(g)
    c.fill()
    c.restore()
    c.move_to(540, 0)
    c.line_to(lx, ly - 60)
    c.set_source_rgb(*INK)
    c.set_line_width(5)
    c.stroke()
    c.move_to(lx - 90, ly + 20)
    c.curve_to(lx - 70, ly - 70, lx + 70, ly - 70, lx + 90, ly + 20)
    c.close_path()
    fs(c, rgb("#d8322a"), 6)
    ellipse(c, lx, ly + 22, 30, 12)
    fs(c, rgb("#fff1b8"), 4)


def draw_table(c):
    poly(c, [(-300, TABLE_Y), (1380, TABLE_Y), (1500, EDGE_Y), (-420, EDGE_Y)])
    fs(c, rgb("#a8693e"), 7)
    for k in range(1, 4):
        y = TABLE_Y + (EDGE_Y - TABLE_Y) * k / 4
        c.move_to(-400, y)
        c.line_to(1480, y)
        c.set_source_rgba(0, 0, 0, 0.12)
        c.set_line_width(3)
        c.stroke()
    c.rectangle(-420, EDGE_Y, 1920, 1200)
    fs(c, rgb("#7a4a2a"), 7)
    c.rectangle(-420, EDGE_Y + 8, 1920, 40)
    c.set_source_rgba(0, 0, 0, 0.25)
    c.fill()


# ------------------------------------------------------------------ the pizza box
def lid_angle(t):
    if t < T_SLAM:
        return 180.0
    if t < T_SLAM + 0.2:
        return 180 - 180 * seg(t, T_SLAM, T_SLAM + 0.2) ** 2
    if t < T_NOTE:
        return 0.0
    if t < T_LAND:
        return 90 * back_out(seg(t, T_NOTE, T_NOTE + 0.22), 2.5) + 3 * math.sin((t - T_NOTE) * 12) * math.exp(-(t - T_NOTE) * 3)
    return 90 + 90 * ease(seg(t, T_LAND, T_LAND + 0.25))


def lid_quad(th):
    r = math.radians(th)
    fy = HY + 125 * math.cos(r) - 300 * math.sin(r)
    dx = 30 * math.cos(r)
    return (HL, HY), (HR, HY), (HR + dx, fy), (HL - dx, fy)


def draw_box_base(c, t):
    # base tray in perspective
    poly(c, [(HL, HY), (HR, HY), (HR + 30, HY + 125), (HL - 30, HY + 125)])
    fs(c, rgb("#d9a86a"), 6)
    poly(c, [(HL + 18, HY + 10), (HR - 18, HY + 10), (HR + 8, HY + 112), (HL - 8, HY + 112)])
    c.set_source_rgb(*rgb("#c99558"))
    c.fill()
    for (gx, gy, r) in ((470, 1470, 26), (630, 1500, 34), (585, 1462, 16)):  # grease spots + crumbs
        ellipse(c, gx, gy, r, r * 0.45)
        c.set_source_rgba(0.55, 0.32, 0.1, 0.35)
        c.fill()
    rng = np.random.default_rng(3)
    for _ in range(14):
        ellipse(c, rng.uniform(420, 680), rng.uniform(1460, 1550), 4, 2.5)
        c.set_source_rgb(*rgb("#c98a3a"))
        c.fill()
    poly(c, [(HL - 30, HY + 125), (HR + 30, HY + 125), (HR + 30, HY + 150), (HL - 30, HY + 150)])
    fs(c, rgb("#b98548"), 5)
    if t < T_TAKE:
        c.save()
        c.translate(*SLICE)
        c.scale(1, 0.55)
        tb.draw_slice(c, 0, 0, 0.95, 0.35)
        if T_DASH <= t:  # Theo's equal-split lines
            k = seg(t, T_DASH, T_DASH + 1.2)
            c.rotate(0.35)
            c.set_dash([16, 12])
            c.set_line_width(6)
            c.set_source_rgb(*rgb("#1d6fd1"))
            for xa in (-22, 22):
                c.move_to(xa, -80)
                c.line_to(xa + (0 - xa) * k, -80 + 170 * k)
                c.stroke()
            c.set_dash([])
        c.restore()


def draw_lid(c, t):
    th = lid_angle(t)
    hl, hr, fr, fl = lid_quad(th)
    inside = fl[1] < HY - 2
    poly(c, [hl, hr, fr, fl])
    fs(c, rgb("#e6b67a") if inside else rgb("#d9a86a"), 6)
    if abs(fl[1] - HY) < 6:
        return
    # map lid-space (X 0..360 left->right, Y 0..300 free edge -> hinge) onto the lid
    ex = ((hr[0] - hl[0]) / 360, (hr[1] - hl[1]) / 360)
    ey = ((hl[0] - fl[0]) / 300, (hl[1] - fl[1]) / 300)
    c.save()
    c.transform(cairo.Matrix(ex[0], ex[1], ey[0], ey[1], fl[0], fl[1]))
    c.select_font_face(tb.FONT)
    if inside:
        if t >= T_SLAM + 0.1:  # the note, scrawled inside the lid
            rrect(c, 22, 24, 316, 250, 10)
            fs(c, rgb("#fffbea"), 5)
            for i, (txt, size, col) in enumerate((("CONGRATULATIONS.", 34, "#d8322a"), ("YOU JUST ATE", 44, "#1a1a1e"),
                                                  ("THE BAIT.", 58, "#d8322a"))):
                c.set_font_size(size)
                w = c.text_extents(txt).x_advance
                c.move_to(180 - w / 2, 80 + i * 66 + (size - 34) * 0.4)
                c.set_source_rgb(*rgb(col))
                c.show_text(txt)
            c.arc(300, 250, 16, 0, 2 * math.pi)  # little evil smiley
            fs(c, rgb("#f6c42a"), 3)
            c.arc(300, 252, 9, 0.2, math.pi - 0.2)
            c.set_source_rgb(*INK)
            c.set_line_width(2.5)
            c.stroke()
        else:
            for (gx, gy, r) in ((90, 200, 40), (260, 120, 28)):
                ellipse(c, gx, gy, r, r * 0.7)
                c.set_source_rgba(0.55, 0.32, 0.1, 0.25)
                c.fill()
    else:  # outside of the lid: a suspicious logo
        c.set_font_size(-58)
    c.restore()
    if not inside:
        cx = (hl[0] + hr[0] + fr[0] + fl[0]) / 4
        cy = (hl[1] + hr[1] + fr[1] + fl[1]) / 4
        ellipse(c, cx, cy, 90, 32)
        fs(c, rgb("#d8322a"), 5)
        c.select_font_face(tb.FONT)
        c.set_font_size(34)
        w = c.text_extents("FREE?").x_advance
        c.move_to(cx - w / 2, cy + 12)
        c.set_source_rgb(1, 1, 1)
        c.show_text("FREE?")


# ------------------------------------------------------------------ the bill
def draw_bill_paper(c, t):
    if t < T_BILL:
        return
    k = seg(t, T_BILL, T_LAND) ** 2
    top = -900 + (1385 + 900) * k
    sq = 1.0
    if t >= T_LAND:
        top = 1385
        sq = 1 - 0.08 * math.sin(seg(t, T_LAND, T_LAND + 0.3) * math.pi)
    c.save()
    c.translate(540, top)
    c.rotate(-0.05 + (0.15 * (1 - k) if t < T_LAND else 0))
    c.scale(1 / sq ** 0.3, sq)
    w, h = 470, 820
    poly(c, [(-w / 2, 0), (w / 2, 0)] + [(w / 2 - (i % 2) * 18, h - 10 + (i % 2) * 18) for i in range(0)] +
         [(w / 2, h)] + [(w / 2 - j * 47 + (23 if j % 2 else 0), h + (14 if j % 2 else 0)) for j in range(1, 11)] +
         [(-w / 2, h)])
    fs(c, rgb("#fbf8ef"), 7)
    c.select_font_face(tb.FONT)
    rows = [("PIZZA BILL", 64, "#d8322a", "c"), ("", 18, "", ""),
            ("1 LAST SLICE", 36, "#1a1a1e", "$999"), ("BAIT FEE", 36, "#1a1a1e", "$8,000"),
            ("BOX RENTAL", 36, "#1a1a1e", "$1,000"), ("", 18, "", ""),
            ("TOTAL", 56, "#1a1a1e", "$9,999"), ("", 20, "", ""), ("PAY UP :)", 44, "#d8322a", "c")]
    y = 90
    for txt, size, col, right in rows:
        if txt:
            c.set_font_size(size)
            c.set_source_rgb(*rgb(col))
            if right == "c":
                tw = c.text_extents(txt).x_advance
                c.move_to(-tw / 2, y)
                c.show_text(txt)
            else:
                c.move_to(-w / 2 + 34, y)
                c.show_text(txt)
                tw = c.text_extents(right).x_advance
                c.move_to(w / 2 - 34 - tw, y)
                c.show_text(right)
        else:
            c.move_to(-w / 2 + 30, y - 6)
            c.line_to(w / 2 - 30, y - 6)
            c.set_dash([10, 8])
            c.set_source_rgb(*INK)
            c.set_line_width(3)
            c.stroke()
            c.set_dash([])
        y += size * 1.45
    c.restore()


# ------------------------------------------------------------------ characters
def poses(t):
    blink = lambda off: (t + off) % 2.7 < 0.12  # noqa: E731
    P = {w: dict(x=POS[w], y=FEET, s=S) for w in POS}
    over = []  # (who, side) arms redrawn above the table
    if t < 3.9:  # staring at the last slice
        P["theo"].update(expr="neutral", looky=6, look=8, la=20, ra=20, blink=blink(0.3))
        P["rex"].update(expr="smirk", looky=6, la=20, ra=20)
        P["jax"].update(expr="grin", looky=8, look=-8, la=20, ra=20, blink=blink(1.2))
        if t > 2.4:  # eyes flick to each other
            P["theo"].update(look=14, looky=0)
            P["jax"].update(look=-14, looky=0)
    elif t < 7.0:  # Rex: "I found it. It's mine."
        reach = ease(seg(t, T_REACH, T_REACH + 0.5))
        P["rex"].update(expr="smirk", talk=V.talk("rex", t), la=30, le=110 * (1 - reach), ra=40 + (-14 - 40) * reach,
                        re=110 * (1 - reach), bob=-60 * reach, looky=6 * reach, tilt=-5)
        if t < T_REACH:  # thumb at his own chest
            P["rex"].update(ra=150, re=-200)
        over.append(("rex", 1))
        P["theo"].update(expr="skeptical", arms="cross", look=12)
        P["jax"].update(expr="grin", look=-14, looky=6, la=20, ra=20)
    elif t < T_GRAB:  # Theo: "We should split it equally."
        k = ease(seg(t, 7.6, 8.0))
        P["theo"].update(expr="smile" if t < 9.2 else "skeptical", talk=V.talk("theo", t), la=20, ra=30 + 25 * k, re=-10 * k,
                         hold_r="pencil", bob=-30 * k, looky=6, look=10, tilt=4)
        over.append(("theo", 1))
        P["rex"].update(expr="angry", arms="cross", look=-14)
        P["jax"].update(expr="grin", look=-14, looky=8, la=20, ra=20, blink=blink(0.5))
    elif t < T_STARE:  # Jax grabs it and eats it in one bite
        lunge = ease(seg(t, T_GRAB, T_TAKE)) * (1 - ease(seg(t, T_TAKE + 0.05, T_BITE - 0.05)))
        to_mouth = ease(seg(t, T_TAKE + 0.05, T_BITE - 0.05))
        size = 1.0 if t < T_BITE else max(0.0, 1 - (t - T_BITE) / 0.08)
        hold = ("slice", size) if t >= T_TAKE else None
        a = 40 + (-30 - 40) * lunge
        a = a + (150 - a) * to_mouth
        e = -240 * to_mouth
        P["jax"].update(x=POS["jax"] - 115 * lunge, bob=-70 * lunge, la=a, le=e, hold_l=hold, ra=20,
                        expr="grin" if t < T_BITE else "happy", looky=8 * lunge,
                        puff=back_out(seg(t, T_BITE + 0.05, T_BITE + 0.2), 2) if t > T_BITE else 0)
        over.append(("jax", -1))
        P["rex"].update(expr="angry", arms="cross", look=-14)
        P["theo"].update(expr="skeptical", la=20, ra=20, look=10, looky=6)
        if t > T_GRAB + 0.15:
            P["rex"].update(expr="shock", look=14)
            P["theo"].update(expr="shock", look=14, looky=0)
    elif t < T_SLAM:  # disbelief
        chew = 0.85 + 0.15 * math.sin(t * 18) if t < T_GULP else max(0, 1 - (t - T_GULP) / 0.12)
        P["jax"].update(expr="happy", puff=chew, la=20, ra=20, bob=-8 if T_GULP < t < T_GULP + 0.1 else 0,
                        blink=blink(0.1))
        P["rex"].update(expr="shock", look=14, la=20, ra=20, tilt=5)
        P["theo"].update(expr="shock", look=14, la=20, ra=20, tilt=6, blink=13.9 < t < 14.0)
        if t > T_GULP + 0.2:
            P["jax"].update(expr="smile", look=-6, puff=0)
    else:  # the note, the bill
        jump = 40 * math.sin(math.pi * seg(t, T_SLAM + 0.2, T_SLAM + 0.5)) if t < T_SLAM + 0.5 else 0
        for w in P:
            P[w].update(expr="shock", bob=jump, la=20, ra=20, looky=6)
        if t >= T_LAND:
            P["jax"].update(expr="shock", look=0, looky=8, la=150, le=-240, tilt=-5)
            P["rex"].update(expr="angry", ra=95, re=-5, look=14, tilt=6, talk=0)
            P["theo"].update(expr="panic", la=160, le=40, ra=160, re=40, sweat=3, looky=8,
                             bob=4 * math.sin(t * 40))
    return P, over


# ------------------------------------------------------------------ frame
def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    cam = camera(t)
    c.save()
    F.apply_camera(c, cam)
    c.save()
    c.translate(BX0, BY0)
    c.scale(1 / BS, 1 / BS)
    c.set_source_surface(background(), 0, 0)
    c.paint()
    c.restore()
    draw_lamp(c, t)
    P, over = poses(t)
    for who in ("theo", "rex", "jax"):
        p = dict(P[who])
        p.setdefault("talk", V.talk(who, t))
        tb.draw_bro(c, who, p)
    draw_table(c)
    draw_box_base(c, t)
    draw_lid(c, t)
    for who, side in over:
        tb.draw_bro_arm(c, who, P[who], side)
    draw_bill_paper(c, t)
    c.restore()
    # comic CHOMP
    if T_BITE <= t < T_BITE + 0.8:
        hx, hy = tb.to_world(P["jax"], (0, -380))
        sx, sy = F.to_screen(cam, hx, hy)
        k = back_out(seg(t, T_BITE, T_BITE + 0.2), 3)
        c.save()
        c.translate(sx - 220, sy - 170)
        c.rotate(-0.15)
        c.scale(max(0.01, k), max(0.01, k))
        tb.outlined_text(c, "CHOMP!", 0, 0, 110, rgb("#ffd23a"), INK, 18)
        c.restore()
    if T_GULP <= t < T_GULP + 0.6 and t < T_SLAM:
        hx, hy = tb.to_world(P["jax"], (0, -520))
        sx, sy = F.to_screen(cam, hx, hy)
        tb.outlined_text(c, "GULP.", sx, sy, 64, (1, 1, 1), INK, 12)
    F.narr_caption(c, TEXT["n1"], V.start["n1"], V.dur["n1"], t, hot=("ONE", "SLICE"), until=3.9)
    F.narr_caption(c, TEXT["n2"], V.start["n2"], V.dur["n2"], t, hot=("FREE",), until=T_LOGO)
    F.bubbles(c, t, cam, P, V, TEXT)
    F.flash(c, t, T_NOTE, 0.25, 0.55)
    F.flash(c, t, T_LAND, 0.2, 0.4)
    F.end_card(c, t, T_LOGO)
    F.vignette(c, 0.55)
    return surf


# ------------------------------------------------------------------ audio
def mix():
    n = int((END + 0.2) * SR)
    voice = V.track(n)
    fx = F.Sfx(n)
    t_ = np.arange(n) / SR
    # pizza "sizzle" sparkle on the hook
    fx.bell(0.3, 1760, 0.12, 0.6)
    fx.bell(0.42, 2349, 0.08, 0.6)
    fx.whoosh(3.75, 0.35, 0.2)
    fx.whoosh(6.85, 0.35, 0.2)
    # pencil scribbles
    for k in range(8):
        fx.put(T_DASH + k * 0.15, fx.lp(fx.noise(0.1), 3) * np.exp(-tt(0.1) * 20), 0.12)
    # grab + CHOMP + chewing + gulp
    fx.whoosh(T_GRAB - 0.05, 0.25, 0.5)
    fx.put(T_BITE, fx.lp(fx.noise(0.18), 6) * np.exp(-tt(0.18) * 18), 0.9)
    fx.boom(T_BITE, 0.4, 90)
    for k in range(9):
        fx.put(T_BITE + 0.3 + k * 0.24, fx.lp(fx.noise(0.08), 12) * np.exp(-tt(0.08) * 40), 0.35)
    x = tt(0.35)
    fx.put(T_GULP, np.sin(2 * np.pi * (300 - 220 * x) * x) * np.exp(-x * 6), 0.5)
    # awkward silence: crickets
    for k in range(5):
        for j in range(3):
            x = tt(0.04)
            fx.put(T_STARE + 0.3 + k * 0.45 + j * 0.06, np.sin(2 * np.pi * 4200 * x) * np.sin(np.pi * x / 0.04), 0.05)
    # lid slam, spring, bill drop
    fx.whoosh(T_SLAM - 0.1, 0.3, 0.4)
    fx.thud(T_SLAM + 0.2, 1.0)
    x = tt(0.5)
    fx.put(T_NOTE, np.sin(2 * np.pi * (220 + 300 * np.sin(2 * np.pi * 9 * x)) * x) * np.exp(-x * 5), 0.2)  # boing
    fx.whoosh(T_BILL, 0.3, 0.4)
    fx.boom(T_LAND, 1.0, 55)
    fx.thud(T_LAND, 0.8)
    fx.bell(T_LAND + 0.15, 2093, 0.18, 0.9)  # cash-register "ding"
    fx.logo(T_LOGO)
    # music: "two faced" with its drop on the note reveal; dips for the awkward silence
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, T_NOTE)
    gain = np.where(t_ < T_NOTE, 0.42, 0.6)
    gain = np.where((t_ > T_STARE - 0.2) & (t_ < T_NOTE), 0.08, gain)
    fade = np.clip(t_ / 0.4, 0, 1) * np.clip((END - t_) / 1.2, 0, 1)
    return F.master(voice + music * gain * F.duck_curve(voice) * fade + fx.out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
