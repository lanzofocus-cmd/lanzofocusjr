"""Filler characters for TaleBros #13 in the same flat cartoon style as the bros (talebros.py design space: feet at
(0, 0), head radius ~80 px): a 1971 London police constable ("bobby", custodian helmet) and a radio amateur seen
from behind with headphones, plus the props the bros carry (walkie-talkie, lantern, canvas bag)."""
import math

import cairo

import talebros as tb
from talebros import rgb, INK, rrect, ellipse, fs, limb, adir

NAVY, NAVY_SH = rgb("#1f2a44"), rgb("#141c30")
SKIN, SKIN_SH = tb.SKIN, tb.SKIN_SH


def _arm(c, sgn, a, e, col, hand=True):
    sx, sy = sgn * 56, -316
    d1 = adir(a, sgn)
    ex, ey = sx + d1[0] * 78, sy + d1[1] * 78
    d2 = adir(a + e, sgn)
    hx, hy = ex + d2[0] * 74, ey + d2[1] * 74
    limb(c, [(sx, sy), (ex, ey), (hx, hy)], 34, col)
    if hand:
        ellipse(c, hx, hy, 19, 19)
        fs(c, SKIN, 5)
    return hx, hy


def draw_bobby(c, p):
    """front view constable. keys: walk, la, le, ra, re, expr (neutral|puzzled|shrug), lean, bob, back"""
    c.save()
    c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    c.rotate(math.radians(p.get("lean", 0)))
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    walk = p.get("walk")
    for sgn in (-1, 1):
        hipx, hipy = sgn * 22, -182
        if walk is not None:
            sw = math.sin(walk + (0 if sgn < 0 else math.pi))
            fx, fy = sgn * 24 + 34 * sw, -max(0.0, -math.cos(walk + (0 if sgn < 0 else math.pi))) * 22
        else:
            fx, fy = sgn * 27, 0
        limb(c, [(hipx, hipy), (fx, fy - 24)], 38, NAVY_SH)
        ellipse(c, fx + sgn * 8, fy - 14, 36, 18)
        fs(c, rgb("#111111"), 5.5)
    # tunic
    c.move_to(-28, -334)
    c.curve_to(-52, -330, -62, -316, -62, -296)
    c.line_to(-60, -150)
    c.curve_to(-30, -142, 30, -142, 60, -150)
    c.line_to(62, -296)
    c.curve_to(62, -316, 52, -330, 28, -334)
    c.close_path()
    fs(c, NAVY, 6)
    c.move_to(-56, -170)
    c.line_to(56, -170)
    c.set_source_rgb(*rgb("#0b0b0e"))
    c.set_line_width(14)
    c.stroke()
    c.rectangle(-9, -170, 18, 18)
    fs(c, rgb("#c9a24a"), 3)
    for k in range(4):
        ellipse(c, 0, -315 + k * 36, 6, 6)
        fs(c, rgb("#d9d9d9"), 2.5)
    ellipse(c, -34, -300, 12, 9)                                    # collar badge
    fs(c, rgb("#d9d9d9"), 3)
    _arm(c, -1, p.get("la", 8), p.get("le", 6), NAVY)
    _arm(c, 1, p.get("ra", 8), p.get("re", 6), NAVY)
    # head
    ellipse(c, 0, -410, 80, 78)
    fs(c, SKIN, 7)
    ex = p.get("look", 0)
    for sgn in (-1, 1):
        ellipse(c, sgn * 30, -408, 15, 19)
        fs(c, (1, 1, 1), 4)
        ellipse(c, sgn * 30 + ex, -405, 6.5, 8.5)
        c.set_source_rgb(*INK)
        c.fill()
    expr = p.get("expr", "neutral")
    for sgn in (-1, 1):
        c.move_to(sgn * 52, -438 + (8 if (expr == "puzzled" and sgn > 0) else 0))
        c.line_to(sgn * 10, -440 - (10 if expr == "puzzled" and sgn > 0 else -2))
        c.set_source_rgb(*rgb("#3a2618"))
        c.set_line_width(10)
        c.stroke()
    # moustache + mouth
    ellipse(c, -20, -372, 26, 12, 10)
    fs(c, rgb("#3a2618"), 4)
    ellipse(c, 20, -372, 26, 12, -10)
    fs(c, rgb("#3a2618"), 4)
    if expr == "shrug":
        c.arc(0, -350, 14, math.pi * 1.1, math.pi * 1.9)
        c.set_source_rgb(*INK)
        c.set_line_width(5)
        c.stroke()
    # custodian helmet (tall dome with a ridge + silver badge)
    c.move_to(-82, -432)
    c.curve_to(-86, -520, -48, -590, 0, -596)
    c.curve_to(48, -590, 86, -520, 82, -432)
    c.curve_to(40, -450, -40, -450, -82, -432)
    c.close_path()
    fs(c, NAVY_SH, 7)
    c.move_to(0, -596)
    c.line_to(0, -444)
    c.set_source_rgb(*rgb("#2c3a5e"))
    c.set_line_width(6)
    c.stroke()
    ellipse(c, 0, -300 - 160, 17, 19)
    fs(c, rgb("#c9c9cf"), 4)
    ellipse(c, 0, -564, 9, 9)                                          # ball top
    fs(c, rgb("#c9c9cf"), 3)
    rrect(c, -86, -446, 172, 14, 6)                                    # brim
    fs(c, rgb("#0d1320"), 5)
    c.restore()


def draw_operator(c, p):
    """radio amateur seen from behind, headphones on, cardigan. keys: lean (toward the set), phone (0..1 receiver at ear)."""
    c.save()
    c.translate(p.get("x", 0), p.get("y", 0) - p.get("bob", 0))
    c.rotate(math.radians(p.get("lean", 0)))
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    cardi, cardi_sh = rgb("#5a4a2e"), rgb("#403420")
    # seated: chair back + torso only (legs are under the desk)
    rrect(c, -86, -330, 172, 250, 24)
    fs(c, rgb("#3a2618"), 6)
    c.move_to(-34, -340)
    c.curve_to(-72, -334, -84, -316, -84, -290)
    c.line_to(-76, -140)
    c.curve_to(-30, -128, 30, -128, 76, -140)
    c.line_to(84, -290)
    c.curve_to(84, -316, 72, -334, 34, -340)
    c.close_path()
    fs(c, cardi, 6)
    c.move_to(0, -338)
    c.line_to(0, -140)
    c.set_source_rgb(*cardi_sh)
    c.set_line_width(5)
    c.stroke()
    ph = p.get("phone", 0.0)
    limb(c, [(-70, -300), (-96, -220), (-62, -176)], 34, cardi)          # left arm to the set
    if ph > 0.02:
        hx, hy = 92 - 14 * (1 - ph), -330 - 40 * ph
        limb(c, [(70, -300), (112, -300 + 24 * (1 - ph)), (hx, hy)], 34, cardi)
        rrect(c, hx - 16, hy - 70, 34, 120, 14)
        fs(c, rgb("#0d0d10"), 5)
    else:
        limb(c, [(70, -300), (100, -220), (66, -176)], 34, cardi)
    # head from behind: grey hair, headphones
    ellipse(c, 0, -420, 78, 76)
    fs(c, rgb("#b9b4aa"), 7)
    ellipse(c, 0, -440, 58, 40)
    fs(c, rgb("#d4cfc4"), 3)
    c.arc(0, -430, 86, math.pi * 1.04, math.pi * 1.96)
    c.set_source_rgb(*rgb("#111114"))
    c.set_line_width(16)
    c.stroke()
    for sgn in (-1, 1):
        ellipse(c, sgn * 84, -420, 24, 36)
        fs(c, rgb("#1a1a1f"), 6)
        ellipse(c, sgn * 84, -420, 11, 20)
        c.set_source_rgb(*rgb("#2a2a30"))
        c.fill()
    ellipse(c, 0, -352, 38, 16)
    fs(c, rgb("#c9a37e"), 4)
    c.restore()


# ------------------------------------------------------------------ props (hold callables: (ctx, hand_x, hand_y, forearm_dir))
def walkie(c, hx, hy, d):
    c.save()
    c.translate(hx, hy)
    c.rotate(math.atan2(d[0], -d[1]) + 0.0)
    rrect(c, -20, -78, 40, 88, 8)
    fs(c, rgb("#2a2c31"), 5)
    c.move_to(14, -78)
    c.line_to(18, -150)
    c.set_source_rgb(*INK)
    c.set_line_width(7)
    c.stroke()
    rrect(c, -13, -64, 26, 22, 4)
    fs(c, rgb("#9ab0a0"), 3)
    ellipse(c, 0, -26, 7, 7)
    fs(c, rgb("#e03a2c"), 3)
    c.restore()


def lantern(c, hx, hy, d):
    c.save()
    c.translate(hx, hy)
    g = cairo.RadialGradient(0, 30, 4, 0, 30, 120)
    g.add_color_stop_rgba(0, 1.0, 0.85, 0.45, 0.55)
    g.add_color_stop_rgba(1, 1.0, 0.7, 0.3, 0.0)
    c.set_source(g)
    c.arc(0, 30, 120, 0, 2 * math.pi)
    c.fill()
    c.move_to(-16, 4)
    c.curve_to(-16, -26, 16, -26, 16, 4)
    c.set_source_rgb(*INK)
    c.set_line_width(6)
    c.stroke()
    rrect(c, -22, 4, 44, 54, 9)
    fs(c, rgb("#ffcf5a"), 5)
    rrect(c, -22, 52, 44, 12, 4)
    fs(c, rgb("#3a2a1a"), 4)
    c.restore()


def bag(size=1.0):
    def f(c, hx, hy, d):
        c.save()
        c.translate(hx, hy + 8)
        s = size
        ellipse(c, 0, 48 * s, 52 * s, 56 * s)
        fs(c, rgb("#a89868"), 6)
        c.move_to(-16 * s, -2)
        c.curve_to(-12, -26, 12, -26, 16 * s, -2)
        c.close_path()
        fs(c, rgb("#8a7a55"), 5)
        c.move_to(-24 * s, 10)
        c.line_to(24 * s, 10)
        c.set_source_rgb(*INK)
        c.set_line_width(7)
        c.stroke()
        c.restore()
    return f


def spyglass(c, hx, hy, d):
    """brass telescope held up to the eye."""
    c.save()
    c.translate(hx, hy)
    c.rotate(math.atan2(d[0], -d[1]) * 0.6 - 0.35)
    rrect(c, -14, -120, 28, 100, 6)
    fs(c, rgb("#b8903c"), 5)
    rrect(c, -19, -150, 38, 40, 6)
    fs(c, rgb("#8a6a28"), 5)
    rrect(c, -11, -20, 22, 24, 4)
    fs(c, rgb("#6a4a1c"), 4)
    c.restore()


def oar(c, hx, hy, d):
    """a long wooden oar held in one hand, blade down."""
    c.save()
    c.translate(hx, hy)
    c.rotate(0.35)
    c.move_to(0, -150)
    c.line_to(0, 210)
    c.set_source_rgb(*INK)
    c.set_line_width(20)
    c.stroke_preserve()
    c.set_source_rgb(*rgb("#9a7344"))
    c.set_line_width(11)
    c.stroke()
    rrect(c, -26, 150, 52, 130, 12)
    fs(c, rgb("#b08850"), 5)
    c.restore()
