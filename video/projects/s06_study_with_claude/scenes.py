"""HOW TO STUDY SMARTER WITH CLAUDE (IN 7 LEVELS) — 9:16 Short, bespoke film (video 386).

Format borrowed from a "7 levels" explainer the user sent (another creator's video, used only as a FORMAT reference;
script, wording and graphics are our own): a node map around a glowing CLAUDE hub that the camera flies through level by
level, dark mock app screens for each workflow, a counting weekly report, then a comment-for-the-guide CTA.
Captions: ONE big word at a time (word times from tools_words.py -> words.json).

Facts (checked 2026-12):
- Learning mode: Socratic style that asks guiding questions instead of giving answers; available to all users
  (Anthropic, Aug 2025; launched for Claude for Education in Apr 2025).
- Projects: upload course files so every chat in the project uses them.
- Google Calendar connector: find free time, create events (claude.com/connectors/google-calendar).
- Voice mode in the Claude apps; artifacts can be interactive flashcards / quizzes.
- Roediger & Karpicke 2006, Psychological Science 17(3): one week later the study-test-test-test group recalled 61% of
  a passage vs 40% for the group that only studied (re-read) it (Washington University press release, 2006).
- The Sunday report numbers are an on-screen EXAMPLE (tagged as such), not a claim.
"""
import json, math, os, random, sys
from render import (W, H, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, font, s_follow, check)
import render as R

FORMAT = "9:16"
TITLE = ("STUDY SMARTER", "WITH CLAUDE")
OUTPUT = "386_How_To_Study_Smarter_With_Claude_9x16.mp4"
MUSIC = "twofaced"
INTRO = 0.0
SILENT_SECONDS = 1.8
FOLLOW_SUB = ("FOR DAILY IDEAS TO", "BECOME 1% BETTER.")

ORANGE = (238, 128, 84, 255)
AMBER = (255, 196, 84, 255)
GREEN = (90, 220, 140, 255)
RED = (255, 80, 100, 255)
SOFT = (200, 200, 200, 255)
DIMW = (140, 140, 140, 255)
PANEL = (18, 18, 20, 255)
PANEL2 = (34, 34, 38, 255)
CX = W / 2
HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------ helpers
def tx(d, x, y, s, size=40, a=1.0, c=WHITE, anchor="mm", bold=True):
    if a <= 0.004:
        return
    d.text((x, y), s, font=font(max(6, int(size)), bold), fill=col(c, a), anchor=anchor)


def glow(d, x, y, r, c, a, layers=10):
    for i in range(layers):
        k = 1 - i / layers
        d.ellipse([x - r * k, y - r * k, x + r * k, y + r * k], fill=col(c, a * 0.22 * (i + 1) / layers))


def pop(t, start, dur=0.35):
    """0 -> overshoot -> 1 scale for pop-ins."""
    x = clamp((t - start) / dur)
    return 0.0 if x <= 0 else x + 0.25 * math.sin(math.pi * x)


def panel(d, box, a, outline=GREY, fill=PANEL, r=34, width=3):
    d.rounded_rectangle(box, r, fill=(fill[0], fill[1], fill[2], int(255 * clamp(a))), outline=col(outline, a), width=width)


def slide(t, start=0.0, dist=120):
    """Card entrance: (alpha, y offset)."""
    k = ramp(t, start, 0.4)
    return k, (1 - k) * dist


# ------------------------------------------------------------------ glyph icons (line art, centred on x,y, size s)
def glyph(d, kind, x, y, s, a, c=WHITE):
    w = max(2, int(5 * s))
    C = col(c, a)
    if kind == "notes":
        d.rounded_rectangle([x - 22 * s, y - 28 * s, x + 22 * s, y + 28 * s], int(6 * s), outline=C, width=w)
        for k in range(3):
            d.line([x - 13 * s, y - 12 * s + k * 12 * s, x + (13 - 8 * k) * s, y - 12 * s + k * 12 * s], fill=C, width=w)
    elif kind == "cards":
        d.rounded_rectangle([x - 18 * s, y - 24 * s, x + 26 * s, y + 18 * s], int(6 * s), outline=col(c, a * 0.5), width=w)
        d.rounded_rectangle([x - 26 * s, y - 16 * s, x + 18 * s, y + 26 * s], int(6 * s), outline=C, width=w)
    elif kind == "chat":
        d.rounded_rectangle([x - 28 * s, y - 22 * s, x + 28 * s, y + 14 * s], int(12 * s), outline=C, width=w)
        d.line([x - 12 * s, y + 14 * s, x - 18 * s, y + 28 * s, x - 2 * s, y + 14 * s], fill=C, width=w)
    elif kind == "q":
        d.arc([x - 16 * s, y - 28 * s, x + 16 * s, y + 4 * s], 180, 80, fill=C, width=w)
        d.line([x + 2 * s, y + 2 * s, x, y + 10 * s], fill=C, width=w)
        d.ellipse([x - 4 * s, y + 18 * s, x + 4 * s, y + 26 * s], fill=C)
    elif kind == "folder":
        d.polygon([(x - 28 * s, y - 20 * s), (x - 8 * s, y - 20 * s), (x - 2 * s, y - 12 * s), (x + 28 * s, y - 12 * s),
                   (x + 28 * s, y + 22 * s), (x - 28 * s, y + 22 * s)], outline=C, width=w)
    elif kind == "brain":
        d.ellipse([x - 26 * s, y - 22 * s, x + 4 * s, y + 20 * s], outline=C, width=w)
        d.ellipse([x - 4 * s, y - 22 * s, x + 26 * s, y + 20 * s], outline=C, width=w)
    elif kind == "cal":
        d.rounded_rectangle([x - 26 * s, y - 22 * s, x + 26 * s, y + 26 * s], int(6 * s), outline=C, width=w)
        d.line([x - 26 * s, y - 8 * s, x + 26 * s, y - 8 * s], fill=C, width=w)
        for k in (-12, 12):
            d.line([x + k * s, y - 30 * s, x + k * s, y - 16 * s], fill=C, width=w)
    elif kind == "block":
        d.rounded_rectangle([x - 26 * s, y - 14 * s, x + 26 * s, y + 14 * s], int(6 * s), fill=col(c, a * 0.35), outline=C, width=w)
    elif kind == "quiz":
        for k in range(3):
            d.ellipse([x - 24 * s, y - 22 * s + k * 18 * s, x - 14 * s, y - 12 * s + k * 18 * s], outline=C, width=max(2, w - 1))
            d.line([x - 6 * s, y - 17 * s + k * 18 * s, x + 24 * s, y - 17 * s + k * 18 * s], fill=C, width=w)
    elif kind == "chart":
        d.line([x - 26 * s, y + 24 * s, x + 26 * s, y + 24 * s], fill=C, width=w)
        d.rectangle([x - 18 * s, y - 2 * s, x - 4 * s, y + 24 * s], outline=C, width=w)
        d.rectangle([x + 6 * s, y - 24 * s, x + 20 * s, y + 24 * s], fill=C)
    elif kind == "paper":
        d.polygon([(x - 22 * s, y - 28 * s), (x + 12 * s, y - 28 * s), (x + 22 * s, y - 18 * s), (x + 22 * s, y + 28 * s),
                   (x - 22 * s, y + 28 * s)], outline=C, width=w)
        for k in range(3):
            d.line([x - 12 * s, y - 8 * s + k * 12 * s, x + 12 * s, y - 8 * s + k * 12 * s], fill=C, width=w)
    elif kind == "exam":
        glyph(d, "paper", x, y, s, a, c)
        d.text((x + 16 * s, y + 20 * s), "A+", font=font(max(8, int(20 * s))), fill=col(ORANGE, a), anchor="mm")
    elif kind == "mic":
        d.rounded_rectangle([x - 11 * s, y - 28 * s, x + 11 * s, y + 6 * s], int(11 * s), outline=C, width=w)
        d.arc([x - 20 * s, y - 14 * s, x + 20 * s, y + 18 * s], 0, 180, fill=C, width=w)
        d.line([x, y + 18 * s, x, y + 28 * s], fill=C, width=w)
    elif kind == "target":
        for r in (26, 15, 5):
            d.ellipse([x - r * s, y - r * s, x + r * s, y + r * s], outline=C, width=w)


# ------------------------------------------------------------------ the level map
LEVELS = [  # (colour, (icon, label), (icon, label))
    ((90, 200, 230, 255), ("notes", "Your notes"), ("cards", "Flashcards")),
    ((170, 120, 255, 255), ("chat", "Learning mode"), ("q", "Guided questions")),
    ((90, 220, 140, 255), ("folder", "Claude Project"), ("brain", "Knows your course")),
    ((255, 170, 70, 255), ("cal", "Your calendar"), ("block", "Study blocks")),
    ((255, 90, 120, 255), ("quiz", "Quiz me"), ("chart", "61% vs 40%")),
    ((80, 150, 255, 255), ("paper", "Old exam"), ("exam", "New mock exam")),
    ((240, 220, 90, 255), ("mic", "Voice mode"), ("target", "Finds the gaps")),
]
MAP_C = (CX, 700)  # screen position of the camera's look-at point
R_LV, R_CH, SPREAD = 250, 440, 17


def lv_pos(i, r=R_LV, off=0.0):
    ang = math.radians(-90 + i * 360 / 7 + off)
    return r * math.cos(ang), r * math.sin(ang)


def child_pos(i, j):
    return lv_pos(i, R_CH, (-SPREAD if j == 0 else SPREAD))


def to_screen(p, cam):
    cx, cy, z = cam
    return MAP_C[0] + (p[0] - cx) * z, MAP_C[1] + (p[1] - cy) * z


FADE_Y = [1060]


def yfade(y):
    return 1 - clamp((y - FADE_Y[0]) / 140)


def node(d, x, y, s, kind, c, a, lit=1.0, done=0.0, lbl=None):
    a *= yfade(y)
    if a <= 0.01:
        return
    r = 42 * s
    if lit > 0.05:
        glow(d, x, y, r * 1.9, c, a * lit * 0.8, 8)
    d.rounded_rectangle([x - r, y - r, x + r, y + r], int(16 * s), fill=(14, 14, 16, int(255 * a)),
                        outline=col(c if lit > 0.5 else GREY, a), width=max(2, int(4 * s)))
    glyph(d, kind, x, y, s * 0.95, a, c if lit > 0.5 else SOFT)
    if done > 0:
        bx, by = x + r * 0.9, y - r * 0.9
        rr = 17 * s * min(1.2, pop(done, 0))
        d.ellipse([bx - rr, by - rr, bx + rr, by + rr], fill=col(GREEN, a))
        check(d, bx, by, 0.5 * s, done, max(2, int(4 * s)), (0, 0, 0, int(255 * a)))
    if lbl and s > 0.45:
        tx(d, x, y + r + 26 * s, lbl, max(12, int(24 * s)), a * (0.6 + 0.4 * lit), WHITE if lit > 0.5 else SOFT, bold=False)


def hub(d, x, y, s, a, t):
    glow(d, x, y, 150 * s * (1 + 0.04 * math.sin(t * 3)), ORANGE, a, 12)
    d.ellipse([x - 62 * s, y - 62 * s, x + 62 * s, y + 62 * s], fill=col(ORANGE, a))
    for k in range(8):  # a simple sparkle (not anyone's logo)
        ang = k * math.pi / 4 + t * 0.4
        L = (34 if k % 2 == 0 else 22) * s
        d.line([x + math.cos(ang) * 8 * s, y + math.sin(ang) * 8 * s, x + math.cos(ang) * L, y + math.sin(ang) * L],
               fill=(255, 255, 255, int(255 * a)), width=max(2, int(7 * s)))
    tx(d, x, y + 92 * s, "CLAUDE", max(14, int(30 * s)), a)


def draw_map(d, t, cam, a=1.0, focus=None, done=(0, 0), grow=1.0, lit_all=False):
    """grow: 0..1 how much of the map has appeared (hook). focus: index of the level in focus."""
    hx, hy = to_screen((0, 0), cam)
    z = cam[2]
    for i, (c, ch1, ch2) in enumerate(LEVELS):  # faint colour wedges, like light rays from the hub
        g = clamp(grow * 7 - i)
        if g <= 0:
            continue
        k = (1.0 if focus == i else 0.45) * g
        p1 = to_screen(lv_pos(i, 900, -12), cam)
        p2 = to_screen(lv_pos(i, 900, 12), cam)
        d.polygon([(hx, hy), p1, p2], fill=col(c, a * 0.07 * k))
    for i, (c, ch1, ch2) in enumerate(LEVELS):
        g = clamp(grow * 7 - i)
        if g <= 0:
            continue
        lit = 1.0 if (focus == i or lit_all) else 0.0
        lp = to_screen(lv_pos(i), cam)
        polyline(d, [(hx, hy), lp], g, col(c if lit else GREY, a * (0.9 if lit else 0.5)), max(2, int(4 * z)))
        for j, (kind, lbl) in enumerate((ch1, ch2)):
            cp = to_screen(child_pos(i, j), cam)
            polyline(d, [lp, cp], clamp(g * 1.5 - 0.5), col(c if lit else GREY, a * (0.9 if lit else 0.45)), max(2, int(3 * z)))
            dn = done[j] if focus == i else (1.0 if lit_all else 0.0)
            node(d, cp[0], cp[1], z * clamp(g * 1.6 - 0.6), kind, c, a, lit, dn, lbl)
        r = 26 * z * min(1.25, pop(g, 0, 1.0) if g < 1 else 1)
        a0, a = a, a * yfade(lp[1])
        if lit:
            glow(d, lp[0], lp[1], r * 2.4, c, a, 8)
        d.ellipse([lp[0] - r, lp[1] - r, lp[0] + r, lp[1] + r], fill=col(c if lit else (60, 60, 64, 255), a),
                  outline=col(c, a), width=max(2, int(3 * z)))
        tx(d, lp[0], lp[1] + 1, str(i + 1), max(10, int(30 * z)), a, (0, 0, 0, 255) if lit else WHITE)
        a = a0
    if yfade(hy) > 0.01:
        hub(d, hx, hy, z, a * yfade(hy), t)


def level_cam(i, z=1.9):
    lx, ly = lv_pos(i, (R_LV + R_CH) / 2 + 10)
    return (lx, ly, z)


OVER = (0, 60, 0.82)  # whole map


def cam_lerp(c0, c1, k):
    return tuple(lerp(a, b, k) for a, b in zip(c0, c1))


# ------------------------------------------------------------------ single-word captions
_WORDS = None


def words():
    global _WORDS
    if _WORDS is None:
        p = os.path.join(HERE, "words.json")
        _WORDS = json.load(open(p)) if os.path.exists(p) else []
    return _WORDS


ACCENT = set()


def word_caption(d, T):
    ws = words()
    cur = None
    for k, (w, s, e, li) in enumerate(ws):
        if s <= T + 0.03:
            nxt = ws[k + 1][1] if k + 1 < len(ws) else e + 0.5
            if T < min(nxt, e + 0.45):
                cur = (w, s, li)
        else:
            break
    if not cur:
        return
    w, s, li = cur
    key = w.upper().strip(".,?!:;\"'")
    txt = w.upper().rstrip(".,;:")
    size = 124 if len(txt) <= 8 else 104 if len(txt) <= 11 else 88
    k = clamp((T - s) / 0.09)
    sc = 0.78 + 0.22 * k + 0.06 * math.sin(k * math.pi)
    f = font(int(size * sc))
    c = AMBER if key in ACCENT else WHITE
    d.text((CX, 1300), txt, font=f, fill=col(c, 0.4 + 0.6 * k), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0, 255))


# ------------------------------------------------------------------ scenes
def headline(d, t, a=1.0, y=330):
    rows = [("HOW TO", "STUDY", "SMARTER"), ("WITH", "CLAUDE")]
    sizes = [74, 96]
    idx = 0
    tops = []
    for ri, row in enumerate(rows):
        f = font(sizes[ri])
        widths = [f.getlength(w) for w in row]
        total = sum(widths) + 26 * (len(row) - 1)
        tops.append(total)
    bw = max(tops) / 2 + 50
    k = ramp(t, 0.0, 0.25)
    panel(d, [CX - bw, y - 90, CX + bw, y + 205], a * k, ORANGE, (8, 8, 10, 255), 26, 5)
    yy = y - 30
    for ri, row in enumerate(rows):
        f = font(sizes[ri])
        widths = [f.getlength(w) for w in row]
        x = CX - (sum(widths) + 26 * (len(row) - 1)) / 2
        for w, wd in zip(row, widths):
            st = 0.08 + idx * 0.16
            q = clamp((t - st) / 0.12)
            if q > 0:
                sz = int(sizes[ri] * (1.5 - 0.5 * q))
                c = ORANGE if w == "CLAUDE" else WHITE
                d.text((x + wd / 2, yy), w, font=font(sz), fill=col(c, a * q), anchor="mm")
            x += wd + 26
            idx += 1
        yy += 104
    q = ramp(t, 1.4, 0.3)
    tx(d, CX, y + 160, "( IN 7 LEVELS )", 44, a * q, AMBER)


def sc_hook(d, t, dur):
    cam = cam_lerp((0, 0, 1.2), (0, 0, 0.85), ease(t / 1.6))
    cam = (cam[0], cam[1] - 180 / cam[2], cam[2])
    FADE_Y[0] = 1180
    # the map builds, then every node lights up at once
    draw_map(d, t, cam, 1.0, None, grow=clamp(t / 1.5), lit_all=t > 1.5)
    FADE_Y[0] = 1060
    headline(d, t)


PREV = {"cam": OVER}


def make_level(i):
    """'Level N.' — the camera flies from wherever it was to level N, which lights up."""
    def sc(d, t, dur):
        c0 = (0, 0, 0.86) if i == 0 else level_cam(i - 1)
        k = ease(t / 0.55)
        mid = (0, 0, 0.75)  # pull back through the hub between levels
        cam = cam_lerp(cam_lerp(c0, mid, k), cam_lerp(mid, level_cam(i), k), k)
        draw_map(d, t, cam, 1.0, i if k > 0.6 else None)
        c = LEVELS[i][0]
        q = ramp(t, 0.15, 0.2)
        s = min(1.15, pop(t, 0.15, 0.3)) if t < 0.45 else 1.0
        s = max(s, 0.1)
        f = font(int(64 * s))
        lbl = f"LEVEL {i + 1}"
        wbox = f.getlength(lbl) / 2 + 40
        panel(d, [CX - wbox, 1106, CX + wbox, 1194], q, c, (8, 8, 10, 255), 44, 4)
        tx(d, CX, 1150, lbl, int(64 * s), q, c)
    sc.__name__ = f"sc_level{i + 1}"
    return sc


def map_then(i, card, at=0.32):
    """Workflow line: the level's two nodes tick off, then the mock screen slides up over the map."""
    def sc(d, t, dur):
        cut = max(0.9, dur * at)
        cam = level_cam(i, 1.9 + 0.1 * t / dur)
        done = (ramp(t, 0.15, 0.3), ramp(t, 0.5, 0.3))
        dim = 1 - 0.75 * ramp(t, cut, 0.3)
        draw_map(d, t, cam, dim, i, done)
        if t > cut:
            card(d, t - cut, dur - cut)
    sc.__name__ = f"sc_flow{i + 1}"
    return sc


def card_frame(d, t, title, c, icon, top=250, bot=1100):
    a, dy = slide(t)
    panel(d, [70, top + dy, W - 70, bot + dy], a, c)
    glyph(d, icon, 130, top + 62 + dy, 0.7, a, c)
    tx(d, 172, top + 62 + dy, title, 40, a, WHITE, "lm")
    d.line([110, top + 112 + dy, W - 110, top + 112 + dy], fill=col(GREY, a * 0.6), width=2)
    return a, dy


# --- level 1: notes -> flashcards
def card_flash(d, t, dur):
    c = LEVELS[0][0]
    a, dy = card_frame(d, t, "Flashcards from your notes", c, "cards")
    # the messy notes shrink into the corner
    k = ramp(t, 0.3, 0.5)
    nx, ny, s = lerp(CX, 210, k), lerp(640, 470, k) + dy, lerp(1.0, 0.35, k)
    d.rounded_rectangle([nx - 300 * s, ny - 200 * s, nx + 300 * s, ny + 200 * s], 16, fill=(240, 236, 220, int(255 * a)))
    rnd = random.Random(3)
    for r in range(7):
        y = ny - 160 * s + r * 50 * s
        pts = [(nx - 260 * s + q * 30 * s, y + rnd.uniform(-8, 8) * s) for q in range(rnd.randint(9, 17))]
        d.line(pts, fill=(40, 40, 90, int(255 * a)), width=max(2, int(5 * s)))
    if t > 0.7:  # the card flips
        f = ramp(t, 1.3, 0.5)
        sx = abs(math.cos(f * math.pi))
        back = f > 0.5
        cx, cy, hw, hh = CX + 60, 700 + dy, 360, 230
        cc = c if back else WHITE
        d.rounded_rectangle([cx - hw * sx, cy - hh, cx + hw * sx, cy + hh], 30, fill=(24, 24, 28, int(255 * a)),
                            outline=col(cc, a), width=5)
        if sx > 0.3:
            if not back:
                tx(d, cx, cy - 120, "QUESTION", 28, a * sx, DIMW)
                tx(d, cx, cy - 10, "What does the", 46, a * sx)
                tx(d, cx, cy + 50, "mitochondria do?", 46, a * sx)
            else:
                tx(d, cx, cy - 120, "ANSWER", 28, a * sx, c)
                tx(d, cx, cy - 10, "Makes the cell's", 46, a * sx)
                tx(d, cx, cy + 50, "energy (ATP)", 46, a * sx, c)
        tx(d, cx, cy + hh + 50, "1 / 24", 34, a * ramp(t, 0.8, 0.3), DIMW)


# --- level 2: learning mode chat
def bubble(d, x0, x1, y, text_rows, a, mine, c):
    h = 30 + 54 * len(text_rows)
    if mine:
        d.rounded_rectangle([x0, y, x1, y + h], 30, fill=col(c, a))
    else:
        d.rounded_rectangle([x0, y, x1, y + h], 30, fill=(40, 40, 46, int(255 * a)))
    for k, row in enumerate(text_rows):
        tx(d, x0 + 34, y + 42 + k * 54, row, 38, a, (0, 0, 0, 255) if mine else WHITE, "lm", bold=not mine)
    return y + h


def card_learn(d, t, dur):
    c = LEVELS[1][0]
    a, dy = card_frame(d, t, "Learning mode", c, "chat")
    # toggle
    on = ramp(t, 0.3, 0.3)
    bx, by = W - 200, 312 + dy
    d.rounded_rectangle([bx - 50, by - 26, bx + 50, by + 26], 26, fill=col(lerp_c(GREY, c, on), a))
    kx = lerp(bx - 24, bx + 24, on)
    d.ellipse([kx - 20, by - 20, kx + 20, by + 20], fill=col(WHITE, a))
    y = 430 + dy
    if t > 0.5:
        y = bubble(d, 330, W - 110, y, ["Just give me the", "answer to Q3"], a * ramp(t, 0.5, 0.2), True, WHITE) + 40
    if t > 1.1:
        rows = ["What happens to the", "pressure if the volume", "is cut in half?"]
        n = int(clamp((t - 1.3) / 1.2) * sum(len(r) for r in rows))
        shown = []
        for r in rows:
            shown.append(r[:max(0, n)])
            n -= len(r)
        if t < 1.3:
            shown = ["..."]
        bubble(d, 110, W - 260, y, shown, a * ramp(t, 1.1, 0.2), False, c)
        glyph(d, "q", W - 190, y + 80, 1.0, a * ramp(t, 2.0, 0.3), c)


def lerp_c(c0, c1, k):
    return tuple(int(lerp(a, b, k)) for a, b in zip(c0, c1))


# --- level 3: project
def card_project(d, t, dur):
    c = LEVELS[2][0]
    a, dy = card_frame(d, t, "Project: BIO 101", c, "folder")
    files = ["Syllabus.pdf", "Lectures 1-12.pdf", "Lab notes.docx", "Past papers.pdf"]
    for k, fn in enumerate(files):
        q = ramp(t, 0.3 + k * 0.28, 0.3)
        if q <= 0:
            continue
        y = 450 + k * 120 + dy - (1 - q) * 160
        d.rounded_rectangle([130, y - 44, W - 130, y + 44], 22, fill=(30, 30, 34, int(255 * a * q)), outline=col(GREY, a * q), width=2)
        glyph(d, "paper", 190, y, 0.6, a * q, c)
        tx(d, 240, y, fn, 38, a * q, WHITE, "lm", bold=False)
        if t > 0.6 + k * 0.28:
            check(d, W - 190, y, 0.9, ramp(t, 0.6 + k * 0.28, 0.25), 7, GREEN)
    q = ramp(t, 1.7, 0.4)
    if q > 0:
        y = 960 + dy
        d.rounded_rectangle([130, y - 50, W - 130, y + 50], 50, fill=col(c, a * q))
        tx(d, CX, y, "Every chat already knows your course", 34, a * q, (0, 0, 0, 255))


# --- level 4: calendar
def card_cal(d, t, dur):
    c = LEVELS[3][0]
    a, dy = card_frame(d, t, "Your week", c, "cal")
    days = ["MON", "TUE", "WED", "THU", "FRI"]
    x0, x1, y0, y1 = 150, W - 110, 440 + dy, 1060 + dy
    cw = (x1 - x0) / 5
    for k, dn in enumerate(days):
        tx(d, x0 + cw * (k + 0.5), 400 + dy, dn, 30, a, RED if dn == "FRI" else DIMW)
    for h in range(6):
        y = y0 + h * (y1 - y0) / 6
        d.line([x0, y, x1, y], fill=col(GREY, a * 0.35), width=1)
        tx(d, x0 - 20, y + 4, f"{9 + h * 2}", 22, a * 0.7, DIMW, "rm", bold=False)
    busy = [(0, 0, 2), (1, 1, 3), (2, 0, 1), (3, 2, 4), (0, 3, 4), (2, 4, 6), (1, 4, 5)]
    rh = (y1 - y0) / 6
    for k, (dd, s0, s1) in enumerate(busy):
        d.rounded_rectangle([x0 + cw * dd + 8, y0 + s0 * rh + 6, x0 + cw * (dd + 1) - 8, y0 + s1 * rh - 6], 12,
                            fill=(60, 60, 66, int(255 * a)))
        tx(d, x0 + cw * (dd + 0.5), y0 + (s0 + s1) / 2 * rh, "Class" if k % 2 == 0 else "Work", 24, a * 0.8, SOFT, bold=False)
    # the exam
    d.rounded_rectangle([x0 + cw * 4 + 8, y0 + 0 * rh + 6, x0 + cw * 5 - 8, y0 + 2 * rh - 6], 12, fill=col(RED, a))
    tx(d, x0 + cw * 4.5, y0 + rh, "EXAM", 30, a, WHITE)
    free = [(0, 2, 3), (1, 3, 4), (2, 1, 2), (3, 0, 1), (3, 4, 5), (1, 0, 1)]
    for k, (dd, s0, s1) in enumerate(free):
        q = ramp(t, 0.5 + k * 0.22, 0.25)
        if q <= 0:
            continue
        s = min(1.15, pop(t, 0.5 + k * 0.22, 0.3))
        cx, cy = x0 + cw * (dd + 0.5), y0 + (s0 + s1) / 2 * rh
        hw, hh = (cw / 2 - 8) * s, (rh / 2 - 6) * s
        d.rounded_rectangle([cx - hw, cy - hh, cx + hw, cy + hh], 12, fill=col(c, a * q))
        tx(d, cx, cy, "STUDY", 26, a * q, (0, 0, 0, 255))


# --- level 5a: quiz
def card_quiz(d, t, dur):
    c = LEVELS[4][0]
    a, dy = card_frame(d, t, "Quiz: Chapter 4", c, "quiz")
    tx(d, 130, 450 + dy, "Q7. Which organelle makes ATP?", 40, a, WHITE, "lm")
    opts = ["Nucleus", "Mitochondria", "Ribosome", "Golgi body"]
    pick = 1
    for k, o in enumerate(opts):
        y = 570 + k * 120 + dy
        q = ramp(t, 0.2 + k * 0.1, 0.25)
        chosen = t > 1.2 and k == pick
        d.rounded_rectangle([130, y - 46, W - 130, y + 46], 24, fill=col(GREEN if chosen else (30, 30, 34, 255), a * q),
                            outline=col(GREEN if chosen else GREY, a * q), width=3)
        tx(d, 180, y, "ABCD"[k], 34, a * q, (0, 0, 0, 255) if chosen else DIMW, "lm")
        tx(d, 240, y, o, 38, a * q, (0, 0, 0, 255) if chosen else WHITE, "lm", bold=chosen)
        if chosen:
            check(d, W - 190, y, 0.9, ramp(t, 1.25, 0.25), 7, (0, 0, 0, 255))
    q = ramp(t, 1.5, 0.3)
    tx(d, CX, 1050 + dy, "STREAK  7", 36, a * q, c)


# --- level 5b: the study (drop line)
def sc_study(d, t, dur):
    c = LEVELS[4][0]
    a = ramp(t, 0, 0.2)
    tx(d, CX, 300, "RECALL ONE WEEK LATER", 46, a, WHITE)
    tx(d, CX, 360, "Roediger & Karpicke, 2006", 32, a, DIMW, bold=False)
    base = 1010
    bars = [("ONLY REREAD", 40, GREY, 0.3), ("TESTED THEMSELVES", 61, c, 0.9)]
    for k, (lbl, v, cc, st) in enumerate(bars):
        x = CX - 200 + k * 400
        g = ramp(t, st, 1.1)
        h = 7.6 * v * g
        if k == 1 and g > 0.2:
            glow(d, x, base - h / 2, 220, cc, 0.6 * g, 8)
        d.rounded_rectangle([x - 120, base - h, x + 120, base], 18, fill=col(cc, a))
        tx(d, x, base - h - 60, f"{int(round(v * g))}%", 92, a * ramp(t, st, 0.2), cc if k else SOFT)
        tx(d, x, base + 50, lbl, 32, a, SOFT if k == 0 else WHITE)
    d.line([CX - 380, base, CX + 380, base], fill=col(WHITE, a), width=4)


# --- level 6: exam
def card_exam(d, t, dur):
    c = LEVELS[5][0]
    a, dy = card_frame(d, t, "Mock exam", c, "exam")

    def sheet(x, y, s, lbl, accent, p, rows=7):
        d.polygon([(x - 150 * s, y - 210 * s), (x + 110 * s, y - 210 * s), (x + 150 * s, y - 170 * s), (x + 150 * s, y + 210 * s),
                   (x - 150 * s, y + 210 * s)], fill=(236, 236, 236, int(255 * a)))
        tx(d, x, y - 160 * s, lbl, int(28 * s), a, accent)
        for r in range(rows):
            yy = y - 100 * s + r * 42 * s
            L = (220 - (r % 3) * 50) * s
            polyline(d, [(x - 115 * s, yy), (x - 115 * s + L, yy)], clamp(p * rows - r), (90, 90, 100, int(255 * a)), max(2, int(6 * s)))

    sheet(280, 640 + dy, 0.85, "2023 PAPER", (60, 60, 60, 255), 1.0)
    q = ramp(t, 0.35, 0.3)
    polyline(d, [(445, 640 + dy), (585, 640 + dy)], q, col(c, a), 8)
    polyline(d, [(560, 615 + dy), (590, 640 + dy), (560, 665 + dy)], q, col(c, a), 8)
    if t > 0.5:
        sheet(790, 640 + dy, 0.95, "NEW MOCK EXAM", c, ramp(t, 0.5, 1.0))
    if t > 1.6:
        k = min(1.2, pop(t, 1.6, 0.3))
        tx(d, 790, 905 + dy, "SCORE 72%", int(52 * k), a, RED)
        y = 1020 + dy
        q2 = ramp(t, 1.9, 0.3)
        d.rounded_rectangle([170, y - 50, W - 170, y + 50], 50, fill=col(RED, a * q2))
        tx(d, CX, y, "WEAKEST TOPIC: GENETICS", 36, a * q2, WHITE)


# --- level 7: voice mode
def card_voice(d, t, dur):
    c = LEVELS[6][0]
    a, dy = card_frame(d, t, "Voice mode", c, "mic")
    cy = 520 + dy
    for k in range(34):  # live waveform
        x = 150 + k * 23.5
        h = 12 + 70 * abs(math.sin(t * 7 + k * 0.7)) * abs(math.sin(k * 0.31 + t * 2)) * (1 - ramp(t, 1.4, 0.3) * 0.8)
        d.rounded_rectangle([x, cy - h, x + 12, cy + h], 6, fill=col(c, a))
    rows = [("So the enzyme lowers", False), ("the activation energy...", False), ("and that's why it works.", True)]
    for k, (r, gap) in enumerate(rows):
        y = 700 + k * 66 + dy
        q = ramp(t, 0.3 + k * 0.3, 0.3)
        if gap and t > 1.4:
            w = font(40, False).getlength(r)
            d.rounded_rectangle([130, y - 32, 150 + w, y + 32], 12, fill=col(RED, a * 0.35 * ramp(t, 1.4, 0.2)))
        tx(d, 140, y, r, 40, a * q, WHITE, "lm", bold=False)
    q = ramp(t, 1.6, 0.3)
    if q > 0:
        y = 980 + dy
        d.rounded_rectangle([110, y - 62, W - 110, y + 62], 30, fill=(40, 40, 46, int(255 * a * q)), outline=col(c, a * q), width=3)
        tx(d, 150, y - 22, "Gap: WHY does lowering it", 34, a * q, c, "lm")
        tx(d, 150, y + 24, "make the reaction faster?", 34, a * q, WHITE, "lm", bold=False)


# --- weekly report
TILES = [("Cards reviewed", 140, "", None), ("Avg quiz score", 81, "%", "+12 vs last week"),
         ("Study blocks done", 5, " of 6", None), ("Weakest topic", None, "Genetics", None)]


def report(d, t, a, reveal, hl=0.0):
    panel(d, [70, 240, W - 70, 1110], a, ORANGE)
    tx(d, 120, 300, "Sunday Study Report", 46, a, WHITE, "lm")
    d.rounded_rectangle([W - 270, 276, W - 120, 324], 24, outline=col(DIMW, a), width=2)
    tx(d, W - 195, 300, "EXAMPLE", 24, a, DIMW)
    tx(d, 120, 350, "made by Claude, every Sunday", 28, a, DIMW, "lm", bold=False)
    for k, (lbl, v, unit, sub) in enumerate(TILES):
        q = clamp(reveal * 4 - k)
        if q <= 0:
            continue
        x0 = 110 if k % 2 == 0 else CX + 15
        y0 = 400 + (k // 2) * 330
        x1, y1 = x0 + (CX - 125), y0 + 300
        weak = v is None
        oc = RED if weak and hl > 0 else GREY
        d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(26, 26, 30, int(255 * a * ease(q))), outline=col(oc, a * ease(q)), width=3)
        tx(d, x0 + 30, y0 + 50, lbl, 30, a * q, DIMW, "lm", bold=False)
        if weak:
            tx(d, x0 + 30, y0 + 150, unit, 62, a * q, RED, "lm")
        else:
            n = int(round(v * ease(clamp(q * 1.0))))
            tx(d, x0 + 30, y0 + 150, f"{n}{unit}", 86, a * q, WHITE, "lm")
        if sub:
            tx(d, x0 + 30, y0 + 240, "▲ " + sub, 26, a * q, GREEN, "lm", bold=False)
        if k == 2:
            d.rounded_rectangle([x0 + 30, y0 + 225, x1 - 30, y0 + 255], 15, fill=(50, 50, 56, int(255 * a * q)))
            d.rounded_rectangle([x0 + 30, y0 + 225, x0 + 30 + (x1 - x0 - 60) * 5 / 6 * ease(q), y0 + 255], 15, fill=col(ORANGE, a * q))
    if hl > 0:
        y = 1060
        d.rounded_rectangle([110, y - 0, W - 110, y + 0], 0)


def sc_report_intro(d, t, dur):  # "And every Sunday, ask Claude for your study report."
    a = ramp(t, 0, 0.3)
    report(d, t, a, ramp(t, 0.4, 1.2) * 0.25)


def sc_report(d, t, dur):  # the numbers count up
    report(d, t, 1.0, 0.25 + 0.75 * clamp(t / max(0.5, dur * 0.85)))


def sc_next(d, t, dur):  # "So you know exactly what to study next week."
    report(d, t, 1.0 - 0.6 * ramp(t, 0.2, 0.3), 1.0, 1.0)
    q = ramp(t, 0.3, 0.3)
    s = max(0.1, min(1.15, pop(t, 0.3, 0.35))) if t < 0.65 else 1.0
    y = 690
    hw, hh = 420 * s, 150 * s
    d.rounded_rectangle([CX - hw, y - hh, CX + hw, y + hh], 36, fill=(14, 14, 16, int(255 * q)), outline=col(ORANGE, q), width=5)
    tx(d, CX, y - 70 * s, "NEXT WEEK", int(40 * s), q, DIMW)
    tx(d, CX, y + 0 * s, "GENETICS", int(80 * s), q, ORANGE)
    tx(d, CX, y + 80 * s, "3 study blocks booked", int(34 * s), q, WHITE, bold=False)


def sc_cta(d, t, dur):  # follow + comment STUDY
    a = ramp(t, 0, 0.3)
    draw_map(d, t, (0, 0, 0.62), 0.35 * a, None, lit_all=True)
    y = 600
    panel(d, [90, y - 80, W - 90, y + 80], a, GREY, (24, 24, 28, 255), 80)
    typed = "STUDY"[:int(clamp((t - 0.6) / 0.7) * 5)]
    caret = "|" if int(t * 3) % 2 == 0 else ""
    tx(d, 150, y, (typed + caret) if typed else ("Add a comment..." if t < 0.6 else caret), 52,
       a, WHITE if typed else DIMW, "lm", bold=bool(typed))
    send = ramp(t, 1.5, 0.3)
    d.ellipse([W - 210, y - 50, W - 110, y + 50], fill=col(ORANGE, a * (0.4 + 0.6 * send)))
    polyline(d, [(W - 182, y + 2), (W - 140, y - 20), (W - 152, y + 24)], a, (0, 0, 0, 255), 6)
    if t > 1.8:
        q = ramp(t, 1.8, 0.3)
        d.rounded_rectangle([CX - 360, 760, CX + 360, 900], 30, fill=(30, 30, 34, int(255 * q)), outline=col(ORANGE, q), width=3)
        glyph(d, "paper", CX - 290, 830, 0.8, q, ORANGE)
        tx(d, CX - 230, 805, "Study with Claude:", 34, q, WHITE, "lm")
        tx(d, CX - 230, 855, "the 7-level setup guide", 32, q, DIMW, "lm", bold=False)
    k = ramp(t, max(2.2, dur * 0.55), 0.4)
    d.rounded_rectangle([CX - 190, 990, CX + 190, 1082], 46, fill=col(WHITE, k))
    tx(d, CX, 1036, "+ FOLLOW", 40, k, (0, 0, 0, 255))


def sc_follow(d, t, dur):
    s_follow(d, t, dur)


# ------------------------------------------------------------------ script
L = make_level
SPEC = [
    ("How to study smarter with Claude, in seven levels.", sc_hook, ""),
    ("Level one.", L(0), ""),
    ("Paste in your messy lecture notes, and Claude turns them into flashcards you can actually flip.", map_then(0, card_flash), "FLASHCARDS FLIP"),
    ("Level two.", L(1), ""),
    ("Switch on Learning mode. Instead of handing you the answer, Claude asks the questions that get you there.", map_then(1, card_learn), "LEARNING QUESTIONS"),
    ("Level three.", L(2), ""),
    ("Drop your syllabus, slides and past papers into one Claude Project, so every chat already knows your course.", map_then(2, card_project), "PROJECT COURSE"),
    ("Level four.", L(3), ""),
    ("Connect your Google Calendar, and Claude finds the free gaps before your exam and books study blocks into them.", map_then(3, card_cal), "CALENDAR GAPS EXAM STUDY"),
    ("Level five.", L(4), ""),
    ("Have Claude quiz you, instead of rereading your notes.", map_then(4, card_quiz, 0.25), "QUIZ REREADING"),
    ("In one study, students who tested themselves remembered 61 percent a week later. The ones who just reread? 40.", sc_study, "TESTED 61 40"),
    ("Level six.", L(5), ""),
    ("Upload an old exam, and Claude writes a brand new one in the same style, then marks it, and shows your weakest topic.", map_then(5, card_exam), "EXAM NEW WEAKEST"),
    ("Level seven.", L(6), ""),
    ("Open voice mode and teach the topic back out loud. Claude points out exactly where your explanation breaks.", map_then(6, card_voice), "VOICE TEACH BREAKS"),
    ("And every Sunday, ask Claude for your study report.", sc_report_intro, "SUNDAY REPORT"),
    ("Cards reviewed, 140. Quiz score, up 12 percent. Weakest topic, genetics.", sc_report, "GENETICS 140 12"),
    ("So you know exactly what to study next week.", sc_next, "EXACTLY NEXT"),
    ("Want the full setup? Follow LanzoFocus, comment STUDY, and I'll send you the guide.", sc_cta, "STUDY LANZOFOCUS GUIDE"),
    ("", sc_follow, None),
]
DROP_LINE = 11
PAUSES = {i: 0.12 for i in range(len(SPEC))}
for i, (line, fn, acc) in enumerate(SPEC):
    if line.startswith("Level"):
        PAUSES[i] = 0.08
    else:
        PAUSES[i] = 0.28
PAUSES.update({0: 0.25, 10: 0.2, 11: 0.4, 15: 0.35, 18: 0.3})

for _, _, acc in SPEC:
    if acc:
        ACCENT.update(acc.split())


def with_words(fn):
    def scene(d, t, dur):
        fn(d, t, dur)
        word_caption(d, R.NOW)
    scene.__name__ = fn.__name__
    return scene


LINES = [s[0] for s in SPEC]
SCENES = [fn if fn is sc_follow else with_words(fn) for _, fn, _ in SPEC]
