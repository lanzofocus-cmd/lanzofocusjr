"""HOW TO KEEP YOUR GIRLFRIEND HAPPY WITH CLAUDE (IN 7 LEVELS) — 9:16 Short (video 387).

Same "7 levels" film engine as video 386 (projects/s06_study_with_claude, imported below): node map around a glowing
CLAUDE hub, the camera flies level to level, mock app screens, ONE big word captions (words.json via tools_words.py).
The topic comes from the reference video the user sent (another creator's); the script, examples and graphics here are
our own, and every level uses a feature that really exists (checked 2026-12):
- "Read and Send iMessages" connector (Claude desktop on a Mac): read_imessages / get_unread_imessages.
- Scheduled tasks (Cowork, paid plans): Claude runs a saved prompt on a schedule (daily / weekly).
- Notion connector: Claude saves notes to a Notion page.
- Claude in Chrome: browses, fills forms and carts; purchases and other one-way steps wait for the user to confirm.
- Google Calendar connector: finds free time and creates events.
- Honest read of a fight / apology draft: ordinary chat.
The Sunday report numbers are an on-screen EXAMPLE (tagged as such). Product and restaurant names are made up/generic.
"""
import importlib.util, math, os, sys
from render import W, H, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, font, check
import render as R

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("lf7_engine", os.path.join(HERE, "..", "s06_study_with_claude", "scenes.py"))
E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E)
E.HERE = HERE            # word captions read THIS project's words.json
E._WORDS = None
from_e = lambda *n: [getattr(E, k) for k in n]
tx, glow, pop, panel, slide, card_frame, bubble = from_e("tx", "glow", "pop", "panel", "slide", "card_frame", "bubble")

FORMAT = "9:16"
TITLE = ("KEEP YOUR GIRLFRIEND", "HAPPY WITH CLAUDE")
OUTPUT = "387_How_To_Keep_Your_Girlfriend_Happy_With_Claude_9x16.mp4"
MUSIC = "vyzee"          # alternate with 386 (two faced)
INTRO = 0.0
SILENT_SECONDS = 1.8
FOLLOW_SUB = ("FOR DAILY IDEAS THAT", "MAKE YOU THINK.")

ORANGE, AMBER, GREEN, RED, SOFT, DIMW = E.ORANGE, E.AMBER, E.GREEN, E.RED, E.SOFT, E.DIMW
PINK = (255, 105, 150, 255)
IMSG = (52, 130, 255, 255)
CX = W / 2

# ------------------------------------------------------------------ extra icons
_base_glyph = E.glyph


def glyph(d, kind, x, y, s, a, c=WHITE):
    w = max(2, int(5 * s))
    C = col(c, a)
    if kind == "heart":
        d.ellipse([x - 26 * s, y - 22 * s, x + 2 * s, y + 4 * s], outline=C, width=w)
        d.ellipse([x - 2 * s, y - 22 * s, x + 26 * s, y + 4 * s], outline=C, width=w)
        d.line([x - 24 * s, y - 2 * s, x, y + 26 * s, x + 24 * s, y - 2 * s], fill=C, width=w)
    elif kind == "bell":
        d.arc([x - 20 * s, y - 26 * s, x + 20 * s, y + 14 * s], 180, 360, fill=C, width=w)
        d.line([x - 20 * s, y - 6 * s, x - 22 * s, y + 14 * s, x + 22 * s, y + 14 * s, x + 20 * s, y - 6 * s], fill=C, width=w)
        d.ellipse([x - 6 * s, y + 18 * s, x + 6 * s, y + 28 * s], outline=C, width=w)
    elif kind == "cart":
        d.line([x - 30 * s, y - 22 * s, x - 18 * s, y - 22 * s, x - 10 * s, y + 10 * s, x + 22 * s, y + 10 * s, x + 28 * s, y - 12 * s, x - 14 * s, y - 12 * s], fill=C, width=w)
        for k in (-6, 18):
            d.ellipse([x + k * s - 5 * s, y + 18 * s, x + k * s + 5 * s, y + 28 * s], outline=C, width=w)
    elif kind == "pin":
        d.ellipse([x - 18 * s, y - 30 * s, x + 18 * s, y + 6 * s], outline=C, width=w)
        d.line([x - 15 * s, y - 2 * s, x, y + 28 * s, x + 15 * s, y - 2 * s], fill=C, width=w)
        d.ellipse([x - 6 * s, y - 18 * s, x + 6 * s, y - 6 * s], fill=C)
    elif kind == "people":
        for dx, r in ((-12, 9), (12, 9)):
            d.ellipse([x + (dx - r) * s, y - 26 * s, x + (dx + r) * s, y - 8 * s], outline=C, width=w)
            d.arc([x + (dx - 16) * s, y - 2 * s, x + (dx + 16) * s, y + 30 * s], 180, 360, fill=C, width=w)
    elif kind == "bolt":
        d.line([x + 8 * s, y - 30 * s, x - 14 * s, y + 2 * s, x + 10 * s, y + 2 * s, x - 8 * s, y + 30 * s], fill=C, width=w)
    elif kind == "scale":
        d.line([x, y - 26 * s, x, y + 24 * s], fill=C, width=w)
        d.line([x - 16 * s, y + 24 * s, x + 16 * s, y + 24 * s], fill=C, width=w)
        d.line([x - 26 * s, y - 16 * s, x + 26 * s, y - 16 * s], fill=C, width=w)
        for k in (-1, 1):
            d.arc([x + k * 26 * s - 12 * s, y - 16 * s, x + k * 26 * s + 12 * s, y + 6 * s], 0, 180, fill=C, width=w)
    elif kind == "send":
        d.polygon([(x - 26 * s, y - 20 * s), (x + 28 * s, y), (x - 26 * s, y + 20 * s), (x - 14 * s, y)], outline=C, width=w)
    else:
        _base_glyph(d, kind, x, y, s, a, c)


E.glyph = glyph  # the map's nodes use the extended icon set

E.LEVELS[:] = [
    ((90, 160, 255, 255), ("chat", "She texts"), ("bell", "Flagged")),
    ((255, 105, 150, 255), ("heart", "\"I love that\""), ("notes", "Saved in Notion")),
    ((255, 170, 70, 255), ("cal", "Birthday soon"), ("cart", "Cart from her list")),
    ((90, 220, 140, 255), ("cal", "Your calendar"), ("block", "Date night")),
    ((240, 220, 90, 255), ("pin", "Her list"), ("check_", "Table for two")),
    ((170, 120, 255, 255), ("people", "Her friends"), ("notes", "Party rundown")),
    ((255, 80, 100, 255), ("bolt", "The fight"), ("scale", "Who was wrong?")),
]
LV = E.LEVELS


def _check_glyph(d, kind, x, y, s, a, c=WHITE):
    if kind == "check_":
        d.ellipse([x - 26 * s, y - 26 * s, x + 26 * s, y + 26 * s], outline=col(c, a), width=max(2, int(5 * s)))
        check(d, x, y + 2 * s, 0.75 * s, 1.0, max(2, int(6 * s)), col(c, a))
    else:
        glyph(d, kind, x, y, s, a, c)


E.glyph = _check_glyph


# ------------------------------------------------------------------ hook
def headline(d, t, a=1.0, y=330):
    rows = [("HOW TO", "KEEP", "YOUR"), ("GIRLFRIEND", "HAPPY"), ("WITH", "CLAUDE")]
    sizes = [70, 84, 84]
    bw = max(sum(font(sz).getlength(w) for w in row) + 24 * (len(row) - 1) for row, sz in zip(rows, sizes)) / 2 + 46
    panel(d, [CX - bw, y - 95, CX + bw, y + 255], a * ramp(t, 0, 0.25), PINK, (8, 8, 10, 255), 26, 5)
    idx, yy = 0, y - 38
    for row, sz in zip(rows, sizes):
        f = font(sz)
        ws = [f.getlength(w) for w in row]
        x = CX - (sum(ws) + 24 * (len(row) - 1)) / 2
        for w, wd in zip(row, ws):
            q = clamp((t - (0.06 + idx * 0.12)) / 0.12)
            if q > 0:
                c = ORANGE if w == "CLAUDE" else PINK if w == "HAPPY" else WHITE
                d.text((x + wd / 2, yy), w, font=font(int(sz * (1.5 - 0.5 * q))), fill=col(c, a * q), anchor="mm")
            x += wd + 24
            idx += 1
        yy += 92
    tx(d, CX, y + 215, "( IN 7 LEVELS )", 40, a * ramp(t, 1.2, 0.3), AMBER)


def sc_hook(d, t, dur):
    cam = E.cam_lerp((0, 0, 1.2), (0, 0, 0.8), ease(t / 1.6))
    cam = (cam[0], cam[1] - 230 / cam[2], cam[2])
    E.FADE_Y[0] = 1180
    E.draw_map(d, t, cam, 1.0, None, grow=clamp(t / 1.5), lit_all=t > 1.5)
    E.FADE_Y[0] = 1060
    headline(d, t)


# ------------------------------------------------------------------ cards
def card_imsg(d, t, dur):  # level 1
    c = LV[0][0]
    a, dy = card_frame(d, t, "Messages", c, "chat")
    tx(d, CX, 400 + dy, "Babe", 40, a, WHITE)
    tx(d, CX, 440 + dy, "Today 2:14 PM", 24, a, DIMW, bold=False)
    bubble(d, 110, 800, 490 + dy, ["today was honestly", "so much. can we talk", "tonight?"], a * ramp(t, 0.15, 0.25), False, c)
    tx(d, W - 120, 730 + dy, "Read 2:20 PM", 24, a * ramp(t, 0.4, 0.3), DIMW, "rm", bold=False)
    q = ramp(t, 0.9, 0.3)
    if q > 0:  # Claude's evening check
        s = max(0.1, min(1.12, pop(t, 0.9, 0.35)))
        y = 900 + dy
        hw, hh = 430 * s, 120 * s
        d.rounded_rectangle([CX - hw, y - hh, CX + hw, y + hh], 30, fill=(40, 22, 18, int(255 * q)), outline=col(ORANGE, q), width=4)
        glyph(d, "bell", CX - 360 * s, y - 30 * s, 0.9 * s, q, ORANGE)
        tx(d, CX - 310 * s, y - 40 * s, "Claude · 8:00 PM check", int(32 * s), q, ORANGE, "lm")
        tx(d, CX - 310 * s, y + 10 * s, "Babe asked to talk tonight.", int(32 * s), q, WHITE, "lm", bold=False)
        tx(d, CX - 310 * s, y + 55 * s, "You haven't replied yet.", int(32 * s), q, WHITE, "lm")


def card_notion(d, t, dur):  # level 2
    c = LV[1][0]
    a, dy = card_frame(d, t, "Notion · Things she loves", c, "heart")
    items = ["Tiny ceramic vases", "Anything pistachio", "The candle from the market", "Sunset walks, no phones", "That one Lana song"]
    for k, it in enumerate(items):
        q = ramp(t, 0.15 + k * 0.32, 0.28)
        if q <= 0:
            continue
        y = 430 + k * 118 + dy
        d.rounded_rectangle([120, y - 46, W - 120, y + 46], 20, fill=(30, 30, 34, int(255 * a * q)))
        glyph(d, "heart", 180, y, 0.55, a * q, c)
        tx(d, 230, y, it, 38, a * q, WHITE, "lm", bold=False)
        if k == len(items) - 1:
            tx(d, W - 150, y, "NEW", 26, a * q * (0.6 + 0.4 * math.sin(t * 8)), c, "rm")


def card_cart(d, t, dur):  # level 3
    c = LV[2][0]
    a, dy = card_frame(d, t, "Cart · from her list", c, "cart")
    tx(d, W - 120, 312 + dy, "Her birthday in 14 days", 26, a, c, "rm")
    rows = [("Ceramic bud vase set", "$34"), ("Pistachio gift box", "$22"), ("Market candle, fig", "$28")]
    for k, (nm, pr) in enumerate(rows):
        q = ramp(t, 0.2 + k * 0.3, 0.3)
        if q <= 0:
            continue
        y = 450 + k * 130 + dy
        d.rounded_rectangle([120, y - 52, W - 120, y + 52], 20, fill=(30, 30, 34, int(255 * a * q)))
        d.rounded_rectangle([140, y - 36, 212, y + 36], 14, fill=col((70, 60, 56, 255), a * q))
        tx(d, 240, y, nm, 36, a * q, WHITE, "lm", bold=False)
        tx(d, W - 150, y, pr, 36, a * q, WHITE, "rm")
    q = ramp(t, 1.2, 0.3)
    tx(d, 130, 860 + dy, "Total", 34, a * q, DIMW, "lm")
    tx(d, W - 130, 860 + dy, "$84", 44, a * q, WHITE, "rm")
    k = ramp(t, 1.5, 0.3)
    pulse = 1 + 0.03 * math.sin(t * 9) * (t > 1.8)
    y = 990 + dy
    d.rounded_rectangle([CX - 300 * pulse, y - 50 * pulse, CX + 300 * pulse, y + 50 * pulse], 50, fill=col(AMBER, a * k))
    tx(d, CX, y, "Place order", 40, a * k, (0, 0, 0, 255))
    if t > 1.9:  # the user's finger: only you press buy
        q2 = ramp(t, 1.9, 0.3)
        tx(d, CX + 330, y + 70, "YOU", 30, a * q2, WHITE)
        d.ellipse([CX + 200, y - 10, CX + 240, y + 30], outline=col(WHITE, a * q2), width=5)


def card_cal(d, t, dur):  # level 4
    c = LV[3][0]
    a, dy = card_frame(d, t, "Google Calendar · this week", c, "cal")
    days_ = ["MON", "TUE", "WED", "THU", "FRI"]
    x0, x1, y0, y1 = 150, W - 110, 440 + dy, 1060 + dy
    cw, rh = (x1 - x0) / 5, (y1 - y0) / 6
    for k, dn in enumerate(days_):
        tx(d, x0 + cw * (k + 0.5), 400 + dy, dn, 30, a, DIMW)
    for h in range(6):
        y = y0 + h * rh
        d.line([x0, y, x1, y], fill=col(GREY, a * 0.35), width=1)
        tx(d, x0 - 20, y + 4, f"{9 + h * 2}", 22, a * 0.7, DIMW, "rm", bold=False)
    busy = [(0, 0, 4), (1, 0, 3), (1, 4, 6), (2, 0, 4), (2, 5, 6), (3, 0, 5), (4, 0, 3), (0, 5, 6), (3, 5, 6)]
    for dd, s0, s1 in busy:
        d.rounded_rectangle([x0 + cw * dd + 8, y0 + s0 * rh + 6, x0 + cw * (dd + 1) - 8, y0 + s1 * rh - 6], 12, fill=(60, 60, 66, int(255 * a)))
    # the scan bar sweeps the week, then the free evening lights up
    sx = x0 + (x1 - x0) * clamp((t - 0.2) / 0.9)
    if t < 1.15:
        d.line([sx, y0, sx, y1], fill=col(c, a), width=4)
    q = ramp(t, 1.15, 0.3)
    if q > 0:
        s = max(0.1, min(1.15, pop(t, 1.15, 0.3)))
        cx, cy = x0 + cw * 4.5, y0 + 4.5 * rh
        hw, hh = (cw / 2 - 8) * s, (rh * 1.5 - 6) * s
        d.rounded_rectangle([cx - hw, cy - hh, cx + hw, cy + hh], 14, fill=col(PINK, a * q))
        tx(d, cx, cy - 22, "DATE", 28, a * q, (0, 0, 0, 255))
        tx(d, cx, cy + 14, "NIGHT", 28, a * q, (0, 0, 0, 255))


def card_book(d, t, dur):  # level 5
    c = LV[4][0]
    a, dy = card_frame(d, t, "Claude in Chrome · booking", c, "pin")
    tx(d, 130, 420 + dy, "Little Fig Trattoria", 46, a, WHITE, "lm")
    tx(d, 130, 470 + dy, "On her \"want to try\" list since May", 28, a, c, "lm", bold=False)
    fields = [("Date", "Fri, Dec 26"), ("Time", "7:30 PM"), ("Party size", "2"), ("Note", "Window seat if possible")]
    for k, (lb, v) in enumerate(fields):
        y = 570 + k * 100 + dy
        d.rounded_rectangle([120, y - 40, W - 120, y + 40], 16, fill=(30, 30, 34, int(255 * a)), outline=col(GREY, a * 0.6), width=2)
        tx(d, 150, y, lb, 30, a, DIMW, "lm", bold=False)
        n = int(clamp((t - 0.25 - k * 0.3) / 0.3) * len(v))
        tx(d, W - 150, y, v[:n], 32, a, WHITE, "rm")
    k = ramp(t, 1.6, 0.3)
    y = 1000 + dy
    d.rounded_rectangle([CX - 280, y - 46, CX + 280, y + 46], 46, fill=col(c, a * k))
    tx(d, CX, y, "Confirm booking", 38, a * k, (0, 0, 0, 255))
    if t > 2.0:
        q2 = ramp(t, 2.0, 0.3)
        tx(d, CX + 330, y + 64, "YOU", 30, a * q2, WHITE)
        d.ellipse([CX + 190, y - 12, CX + 230, y + 28], outline=col(WHITE, a * q2), width=5)


def card_friends(d, t, dur):  # level 6
    c = LV[5][0]
    a, dy = card_frame(d, t, "Before Saturday's party", c, "people")
    rows = [("Maya", "Got the job. Congratulate her first.", WHITE),
            ("Jordan", "Training for a half marathon.", WHITE),
            ("Priya", "Just moved. Ask about the new place.", WHITE),
            ("Don't mention", "The ex. At all.", RED)]
    for k, (nm, note, cc) in enumerate(rows):
        q = ramp(t, 0.2 + k * 0.35, 0.3)
        if q <= 0:
            continue
        y = 440 + k * 150 + dy
        d.rounded_rectangle([120, y - 60, W - 120, y + 60], 22, fill=(30, 30, 34, int(255 * a * q)), outline=col(cc if cc == RED else GREY, a * q * 0.8), width=2)
        tx(d, 150, y - 22, nm, 36, a * q, cc if cc == RED else c, "lm")
        tx(d, 150, y + 24, note, 32, a * q, cc, "lm", bold=False)


def card_fight(d, t, dur):  # level 7: tell Claude what happened
    c = LV[6][0]
    a, dy = card_frame(d, t, "Claude", ORANGE, "chat")
    y = bubble(d, 280, W - 110, 400 + dy, ["I was an hour late", "to her thing again.", "Who's in the wrong?"], a * ramp(t, 0.1, 0.25), True, WHITE) + 40
    if t > 0.7:
        bubble(d, 110, W - 220, y, ["Her side: she planned it", "and felt like an afterthought.", "Yours: you didn't mean it.", "Both are real."], a * ramp(t, 0.7, 0.25), False, c)
    glyph(d, "scale", W - 150, y + 300, 1.4, a * ramp(t, 1.1, 0.3), c)


def scale_scene(d, t, dur):  # "And sometimes, the honest answer is you." (the drop)
    a = ramp(t, 0, 0.15)
    tilt = ease(clamp((t - 0.25) / 0.7)) * 0.32 + 0.02 * math.sin(t * 6) * (1 - clamp(t - 1.2))
    cx, cy = CX, 520
    L = 330
    lx, ly = cx - L * math.cos(tilt), cy - L * math.sin(tilt)
    rx, ry = cx + L * math.cos(tilt), cy + L * math.sin(tilt)
    d.line([cx, cy, cx, 1000], fill=col(WHITE, a), width=10)
    d.line([cx - 160, 1000, cx + 160, 1000], fill=col(WHITE, a), width=10)
    d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=col(WHITE, a))
    d.line([lx, ly, rx, ry], fill=col(WHITE, a), width=10)
    for (px, py), lbl, heavy in (((lx, ly), "HER", False), ((rx, ry), "YOU", True)):
        pan_y = py + 150
        if heavy and t > 0.9:  # glow first: later shapes overwrite it
            glow(d, px, pan_y, 180, RED, 0.6 * ramp(t, 0.9, 0.3), 8)
        d.line([px, py, px - 90, pan_y], fill=col(SOFT, a), width=4)
        d.line([px, py, px + 90, pan_y], fill=col(SOFT, a), width=4)
        d.chord([px - 130, pan_y - 50, px + 130, pan_y + 50], 0, 180, fill=col(RED if heavy and t > 0.9 else GREY, a))
        tx(d, px, pan_y + 115, lbl, 64, a, RED if heavy and t > 0.9 else WHITE)


def card_apology(d, t, dur):  # an apology with no "but"
    a, dy = card_frame(d, t, "Drafted with Claude", ORANGE, "send")
    lines = ["I'm sorry I was late again.", "You planned it, and I made it", "feel like it didn't matter.", "Next time I'll be there early."]
    for k, ln in enumerate(lines):
        n = int(clamp((t - 0.2 - k * 0.45) / 0.45) * len(ln))
        tx(d, 130, 430 + k * 70 + dy, ln[:n], 40, a, WHITE, "lm", bold=False)
    q = ramp(t, 0.4, 0.3)
    y = 830 + dy
    tx(d, 130, y, "...but you also", 44, a * q * (1 - 0.5 * ramp(t, 0.9, 0.3)), DIMW, "lm", bold=False)
    if t > 0.9:  # the "but" gets struck out
        w = font(44, False).getlength("...but you also")
        polyline(d, [(120, y), (140 + w, y)], ramp(t, 0.9, 0.35), col(RED, a), 8)
        tx(d, 170 + w, y, "deleted", 30, a * ramp(t, 1.2, 0.3), RED, "lm")


TILES = [("Date nights this month", 3, ""), ("Gifts from her list", 2, " of 6"), ("Texts left on read", 0, ""), ("Her birthday in", 14, " days")]


def report(d, t, a, reveal):
    panel(d, [70, 240, W - 70, 1110], a, PINK)
    tx(d, 120, 300, "Sunday Relationship Report", 44, a, WHITE, "lm")
    d.rounded_rectangle([W - 270, 340, W - 120, 388], 24, outline=col(DIMW, a), width=2)
    tx(d, W - 195, 364, "EXAMPLE", 24, a, DIMW)
    tx(d, 120, 364, "a scheduled task, every Sunday", 28, a, DIMW, "lm", bold=False)
    for k, (lbl, v, unit) in enumerate(TILES):
        q = clamp(reveal * 4 - k)
        if q <= 0:
            continue
        x0 = 110 if k % 2 == 0 else CX + 15
        y0 = 420 + (k // 2) * 330
        x1, y1 = x0 + (CX - 125), y0 + 300
        good = k == 2
        d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(26, 26, 30, int(255 * a * ease(q))), outline=col(GREEN if good and q >= 1 else GREY, a * ease(q)), width=3)
        tx(d, x0 + 30, y0 + 50, lbl, 28, a * q, DIMW, "lm", bold=False)
        n = int(round(v * ease(q))) if v else 0
        tx(d, x0 + 30, y0 + 150, f"{n}{unit}", 80, a * q, GREEN if good else WHITE, "lm")
        if k == 1:
            d.rounded_rectangle([x0 + 30, y0 + 225, x1 - 30, y0 + 255], 15, fill=(50, 50, 56, int(255 * a * q)))
            d.rounded_rectangle([x0 + 30, y0 + 225, x0 + 30 + (x1 - x0 - 60) * 2 / 6 * ease(q), y0 + 255], 15, fill=col(PINK, a * q))


def sc_report_intro(d, t, dur):
    report(d, t, ramp(t, 0, 0.3), ramp(t, 0.5, 1.0) * 0.2)


def sc_report(d, t, dur):
    report(d, t, 1.0, 0.2 + 0.8 * clamp(t / max(0.5, dur * 0.8)))


def sc_cta(d, t, dur):
    a = ramp(t, 0, 0.3)
    E.draw_map(d, t, (0, 0, 0.62), 0.35 * a, None, lit_all=True)
    y = 600
    panel(d, [90, y - 80, W - 90, y + 80], a, GREY, (24, 24, 28, 255), 80)
    typed = "HER"[:int(clamp((t - 0.6) / 0.5) * 3)]
    caret = "|" if int(t * 3) % 2 == 0 else ""
    tx(d, 150, y, (typed + caret) if typed else ("Add a comment..." if t < 0.6 else caret), 52, a, WHITE if typed else DIMW, "lm", bold=bool(typed))
    d.ellipse([W - 210, y - 50, W - 110, y + 50], fill=col(PINK, a * (0.4 + 0.6 * ramp(t, 1.3, 0.3))))
    polyline(d, [(W - 182, y + 2), (W - 140, y - 20), (W - 152, y + 24)], a, (0, 0, 0, 255), 6)
    if t > 1.6:
        q = ramp(t, 1.6, 0.3)
        d.rounded_rectangle([CX - 380, 760, CX + 380, 900], 30, fill=(30, 30, 34, int(255 * q)), outline=col(PINK, q), width=3)
        glyph(d, "heart", CX - 310, 830, 0.8, q, PINK)
        tx(d, CX - 250, 805, "Keep her happy with Claude:", 32, q, WHITE, "lm")
        tx(d, CX - 250, 855, "the 7-level setup guide", 30, q, DIMW, "lm", bold=False)
    k = ramp(t, max(2.0, dur * 0.55), 0.4)
    d.rounded_rectangle([CX - 190, 990, CX + 190, 1082], 46, fill=col(WHITE, k))
    tx(d, CX, 1036, "+ FOLLOW", 40, k, (0, 0, 0, 255))


def sc_follow(d, t, dur):
    R.s_follow(d, t, dur)


# ------------------------------------------------------------------ script
L, M = E.make_level, E.map_then
SPEC = [
    ("How to keep your girlfriend happy with Claude, in seven levels.", sc_hook, ""),
    ("Level one.", L(0), ""),
    ("Connect iMessage on your Mac, and every evening Claude checks if she sent you something you never answered.", M(0, card_imsg), "IMESSAGE NEVER ANSWERED"),
    ("Level two.", L(1), ""),
    ("Every time she says \"I love that,\" tell Claude. It keeps the list in Notion, so you stop forgetting.", M(1, card_notion), "LOVE NOTION FORGETTING"),
    ("Level three.", L(2), ""),
    ("Two weeks before her birthday, Claude in Chrome fills a cart from that list. You just press buy.", M(2, card_cart), "BIRTHDAY CART BUY"),
    ("Level four.", L(3), ""),
    ("Connect Google Calendar, and Claude finds your next free evening and blocks it as date night.", M(3, card_cal), "FREE DATE NIGHT"),
    ("Level five.", L(4), ""),
    ("Then it opens the booking page for a place she's been dying to try, and fills in a table for two. You hit confirm.", M(4, card_book), "DYING TRY TWO CONFIRM"),
    ("Level six.", L(5), ""),
    ("Tell Claude about her friends, and before every party you get a rundown. Maya got the job. Don't mention the ex.", M(5, card_friends), "FRIENDS RUNDOWN EX"),
    ("Level seven.", L(6), ""),
    ("After a fight, tell Claude what happened, and it gives you an honest read of both sides.", M(6, card_fight, 0.28), "FIGHT HONEST BOTH"),
    ("And sometimes, the honest answer is you.", scale_scene, "YOU"),
    ("Then it helps you write an apology with no \"but\" in it.", card_apology, "APOLOGY BUT"),
    ("And every Sunday, a scheduled task sends you your relationship report.", sc_report_intro, "SUNDAY REPORT"),
    ("Date nights this month, 3. Gifts from her list, 2. Texts left on read, 0.", sc_report, "3 2 0"),
    ("Want the full setup? Follow LanzoFocus, comment HER, and I'll send you the guide.", sc_cta, "HER LANZOFOCUS GUIDE"),
    ("", sc_follow, None),
]
DROP_LINE = 15
PAUSES = {i: (0.08 if line.startswith("Level") else 0.26) for i, (line, _, _) in enumerate(SPEC)}
PAUSES.update({0: 0.25, 14: 0.35, 15: 0.4, 16: 0.3, 18: 0.3})

E.ACCENT.clear()
for _, _, acc in SPEC:
    if acc:
        E.ACCENT.update(acc.split())


def with_words(fn):
    def scene(d, t, dur):
        fn(d, t, dur)
        E.word_caption(d, R.NOW)
    scene.__name__ = fn.__name__
    return scene


LINES = [s[0] for s in SPEC]
SCENES = [fn if fn is sc_follow else with_words(fn) for _, fn, _ in SPEC]
