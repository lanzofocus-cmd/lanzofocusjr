"""vkit: data-driven 9:16 Shorts for the 50-script batch (S1).

A project's scenes.py only declares RAW lines + a hook config; `make()` builds scenes:
  line 0   = THE STUNT (faux-3D cold open, one of six templates) + a slammed question
  line 1   = THE TURN ("But you know who ..." -> YOU)
  lines 2+ = explanation scenes chosen from the sentence itself (study card / big number / concept / question)
  last-1   = takeaway,   last = follow card
Honest limit: 2D glowing line art with perspective, depth scaling, shadows and camera moves (not photoreal 3D).
"""
import math, random, re
from render import (W, H, WHITE, GREY, col, ramp, ease, clamp, lerp, polyline, person, dashed, pill, caption, font, s_follow)

CX = W / 2
GOLD = (255, 196, 84, 255)
WARM = (255, 204, 150, 255)
RED = (255, 80, 100, 255)
BLUE = (70, 130, 230, 255)
DIMW = (150, 150, 150, 255)
SOFT = (200, 200, 200, 255)
HZ = 820  # horizon y of the stage
FLOOR = 1060


def tx(d, x, y, s, size=40, a=1.0, c=WHITE, anchor="mm"):
    d.text((x, y), s, font=font(size), fill=col(c, a), anchor=anchor)


def glow(d, x, y, r, c, a, layers=10):
    for i in range(layers):  # alpha grows toward the centre (pixels are overwritten, not blended)
        k = 1 - i / layers
        d.ellipse([x - r * k, y - r * k * 0.8, x + r * k, y + r * k * 0.8], fill=col(c, a * 0.2 * (i + 1) / layers))


def flash(d, a, c=WHITE):
    if a > 0.01:
        d.rectangle([0, 0, W, H], fill=col(c, min(0.85, a)))


def wrap(text, size, maxw):
    f = font(size)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


# ------------------------------------------------------------------ faux-3D stage
def P3(wx, z, cam=1.0):
    """world x in [-1.4,1.4], depth z in (0,1.6]; returns screen x, ground y, scale."""
    s = lerp(0.22, 1.0, min(z, 1.6) / 1.0) * cam
    return CX + wx * 430 * s, HZ + (FLOOR - HZ) * min(z, 1.6) * cam ** 0.5, s


def stage(d, T, a=1.0, cam=1.0, tint=GOLD):
    # horizon glow + floor grid in perspective
    glow(d, CX, HZ - 40, 620, tint, 0.28 * a, 8)
    d.line([(60, HZ), (W - 60, HZ)], fill=col(WHITE, 0.35 * a), width=3)
    for i in range(-8, 9):
        x0 = CX + i * 60
        x1 = CX + i * 260 * cam
        d.line([(x0, HZ), (x1, FLOOR + 160)], fill=col(WHITE, 0.10 * a), width=2)
    for k in range(9):
        zz = ((k / 9) + (T * 0.0)) % 1.0
        y = HZ + (FLOOR + 160 - HZ) * zz ** 1.6
        d.line([(0, y), (W, y)], fill=col(WHITE, 0.10 * a), width=2)
    # far skyline silhouettes for depth
    rnd = random.Random(7)
    for i in range(14):
        bx = i * 80 - 20
        bh = rnd.randint(40, 170)
        d.rectangle([bx, HZ - bh, bx + 62, HZ], outline=col(WHITE, 0.12 * a), width=2)


def shadow(d, x, y, r, a=1.0):
    for i in range(5):
        k = 1 - i / 5
        d.ellipse([x - r * k, y - r * 0.22 * k, x + r * k, y + r * 0.22 * k], fill=(0, 0, 0, int(70 * (i + 1) / 5 * a)))


def actor(d, wx, z, a=1.0, cam=1.0, c=WHITE, bob=0.0, k=1.0):
    x, y, s = P3(wx, z, cam)
    shadow(d, x, y + 4, 60 * s * k, a)
    person(d, x, y - bob * s, 1.15 * s * k, a, c)
    return x, y, s


def slam(d, text, T, start, a=1.0):
    q = ramp(T, start, 0.16) * a
    if q <= 0:
        return
    s_ = 1.0 + 0.07 * (1 - ease((T - start) / 0.35))
    lines = wrap(text.upper(), 62, 800)
    hh = 36 + 76 * len(lines)
    d.rounded_rectangle([CX - 470 * s_, 215, CX + 470 * s_, 215 + hh], 30, fill=(0, 0, 0, int(235 * q)), outline=col(GOLD, q), width=5)
    for i, ln in enumerate(lines):
        tx(d, CX, 215 + 18 + 38 + i * 76, ln, int(62 * s_), q, WHITE if i == 0 else GOLD)


# ------------------------------------------------------------------ the six hook stunts (u = 0..1 over the hook line)
def st_projectile(d, T, u, p):
    cam = lerp(1.0, 1.12, ease(u))
    stage(d, T, 1, cam)
    ax, ay, asx = actor(d, -0.75, 0.78, 1, cam)
    tgx, tgy, ts = P3(0.8, 0.62, cam)
    th = 520 * ts
    bow = 0.0
    if 0.42 < u < 0.62:
        bow = math.sin((u - 0.42) / 0.2 * math.pi)
    pts = [(tgx + bow * 90 * ts * math.sin(i / 12 * math.pi), tgy - th * i / 12) for i in range(13)]
    d.line(pts, fill=col(WHITE, 1.0), width=int(12 * ts + 3))
    d.line([(tgx - 130 * ts, tgy), (tgx - 30 * ts, tgy)], fill=col(WHITE, 0.5), width=4)
    d.line([(tgx + 30 * ts, tgy), (tgx + 130 * ts, tgy)], fill=col(WHITE, 0.5), width=4)
    tx(d, tgx, tgy + 38, p.get("target", "THE WALL"), 24, 0.7, SOFT)
    # launcher
    hx, hy = ax + 40 * asx, ay - 150 * asx
    ang = lerp(-0.25, -0.05, ease(u / 0.3))
    d.line([(hx, hy), (hx + 190 * asx * math.cos(ang), hy + 190 * asx * math.sin(ang))], fill=col(GOLD, 1.0), width=int(16 * asx + 4))
    if 0.3 <= u < 0.38:
        glow(d, hx + 200 * asx, hy, 90 * asx, GOLD, 0.8, 8)
    if 0.3 <= u < 0.45:
        k = (u - 0.3) / 0.15
        px, py = lerp(hx + 200 * asx, tgx, ease(k)), lerp(hy, tgy - th * 0.55, ease(k))
        d.line([(lerp(hx, px, 0.0), lerp(hy, py, 0.0)), (px, py)], fill=col(GOLD, 0.35), width=6)
        d.ellipse([px - 16, py - 16, px + 16, py + 16], fill=col(GOLD, 1.0))
    if 0.43 <= u < 0.52:
        k = (u - 0.43) / 0.09
        for i in range(3):
            r = 40 + 160 * k + i * 40
            d.ellipse([tgx - r, tgy - th * 0.55 - r * 0.7, tgx + r, tgy - th * 0.55 + r * 0.7], outline=col(GOLD, (1 - k) * 0.7), width=4)
    if 0.52 <= u < 0.9:
        k = ease((u - 0.52) / 0.36)
        px, py = lerp(tgx, CX + 20, k), lerp(tgy - th * 0.55, 1000, k)
        r = lerp(14, 130, k ** 1.6)
        d.line([(tgx, tgy - th * 0.55), (px, py)], fill=col(GOLD, 0.35), width=int(6 + 10 * k))
        glow(d, px, py, r * 2.4, GOLD, 0.7, 8)
        d.ellipse([px - r, py - r, px + r, py + r], fill=col(GOLD, 1.0))


def st_crowd(d, T, u, p):
    cam = lerp(1.0, 1.1, ease(u))
    stage(d, T, 1, cam)
    rnd = random.Random(3)
    rows = [(0.32, 9, 0.28), (0.45, 7, 0.34), (0.6, 6, 0.4)]
    for z, n, sp in rows:
        for i in range(n):
            wx = (i - (n - 1) / 2) * (2.6 / n) * 1.1
            if abs(wx) < 0.25 and z > 0.5:
                continue
            x, y, s = actor(d, wx, z, 0.9, cam, DIMW, bob=2 * math.sin(T * 2 + i), k=1.0)
            # phone glow, head bowed
            d.rectangle([x - 12 * s, y - 62 * s, x + 12 * s, y - 36 * s], fill=col(BLUE, 0.9))
    # the hero, bright, with a ridiculous prop
    hx, hy, hs = actor(d, 0.0, 0.92, 1.0, cam, WHITE, bob=3 * abs(math.sin(T * 3)))
    prop = p.get("prop", "crescent")
    top = hy - 175 * hs
    if prop == "crescent":
        d.arc([hx - 70 * hs, top - 90 * hs, hx + 70 * hs, top + 60 * hs], 200, 340, fill=col(GOLD, 1.0), width=int(26 * hs))
    elif prop == "cone":
        d.polygon([(hx - 40 * hs, top + 20 * hs), (hx, top - 110 * hs), (hx + 40 * hs, top + 20 * hs)], fill=col(GOLD, 1.0))
    elif prop == "crown":
        d.polygon([(hx - 50 * hs, top + 20 * hs), (hx - 50 * hs, top - 50 * hs), (hx - 20 * hs, top - 15 * hs), (hx, top - 70 * hs), (hx + 20 * hs, top - 15 * hs), (hx + 50 * hs, top - 50 * hs), (hx + 50 * hs, top + 20 * hs)], fill=col(GOLD, 1.0))
    else:
        d.rectangle([hx - 60 * hs, top - 60 * hs, hx + 60 * hs, top + 20 * hs], outline=col(GOLD, 1.0), width=int(12 * hs))
    # spotlight cone: onto the hero, then swings away to the crowd
    sw = ease((u - 0.45) / 0.3)
    tgt = lerp(hx, CX - 330, sw)
    d.polygon([(CX, 230), (tgt - 150, hy), (tgt + 150, hy)], fill=col(GOLD, 0.10))
    if u > 0.78:
        tx(d, hx, top - 120, "…", 70, ramp(u, 0.78, 0.1), GOLD)


def st_repeat(d, T, u, p):
    cam = lerp(1.0, 1.12, ease(u))
    stage(d, T, 1, cam)
    kind = p.get("object", "seed")
    ox, oy, os_ = P3(0.75, 0.7, cam)
    r = 90 * os_
    if kind == "mug":
        d.rounded_rectangle([ox - r * 0.7, oy - r * 1.3, ox + r * 0.7, oy - 4], 14, outline=col(WHITE, 1.0), width=6)
        d.arc([ox + r * 0.5, oy - r, ox + r * 1.1, oy - r * 0.3], -90, 90, fill=col(WHITE, 1.0), width=6)
    elif kind == "door":
        d.rectangle([ox - r * 0.7, oy - r * 2.1, ox + r * 0.7, oy], outline=col(WHITE, 1.0), width=6)
        d.ellipse([ox + r * 0.4, oy - r, ox + r * 0.5, oy - r * 0.9], fill=col(WHITE, 1.0))
    elif kind == "coin":
        d.ellipse([ox - r * 0.7, oy - r * 1.4, ox + r * 0.7, oy - r * 0.1], outline=col(GOLD, 1.0), width=7)
    elif kind == "clock":
        d.ellipse([ox - r, oy - r * 2, ox + r, oy], outline=col(WHITE, 1.0), width=6)
        d.line([(ox, oy - r), (ox + r * 0.6 * math.cos(T * 4), oy - r + r * 0.6 * math.sin(T * 4))], fill=col(GOLD, 1.0), width=6)
    else:  # seed / mound with a tiny sprout
        d.arc([ox - r, oy - r * 0.8, ox + r, oy + r * 0.8], 180, 360, fill=col(WHITE, 1.0), width=6)
        g = 0.15 + 0.5 * u
        d.line([(ox, oy - r * 0.4), (ox, oy - r * (0.4 + g))], fill=col(GOLD, 1.0), width=5)
    glow(d, ox, oy - r, 160 * os_, GOLD, 0.25, 6)
    # the repeating person + arm swing
    ax, ay, asx = actor(d, -0.55, 0.85, 1, cam, bob=0)
    swing = math.sin(T * 7)
    d.line([(ax + 40 * asx, ay - 120 * asx), (ax + (130 + 50 * swing) * asx, ay - (60 + 60 * swing) * asx)], fill=col(WHITE, 1.0), width=int(14 * asx + 3))
    n = int(1 + u * 28)
    d.rounded_rectangle([CX - 150, 260, CX + 150, 340], 24, outline=col(GOLD, 1.0), width=4)
    tx(d, CX, 300, f"ATTEMPT {n}", 36, 1.0, GOLD)
    # time passing: sun/moon arc
    ang = math.pi * (0.1 + 0.8 * ((u * 3) % 1.0))
    sx, sy = CX + 420 * math.cos(math.pi - ang), 520 - 200 * math.sin(ang)
    d.ellipse([sx - 28, sy - 28, sx + 28, sy + 28], outline=col(WARM, 0.9), width=4)


def st_tower(d, T, u, p):
    cam = lerp(1.0, 1.14, ease(u))
    stage(d, T, 1, cam)
    bx, by, bs = P3(0.45, 0.7, cam)
    n = int(2 + 12 * ease(min(1.0, u / 0.5)))
    wavek = clamp((u - 0.55) / 0.3)
    for i in range(n):
        w = (200 - i * 8) * bs
        lean = wavek * (i / 12) * 0.5
        y1 = by - i * 38 * bs
        x_off = lean * (i * 30) * bs * (1 if i % 2 else -1)
        fall = wavek * max(0, i - 3) * 30 * bs * wavek
        d.rectangle([bx - w / 2 + x_off, y1 - 36 * bs + fall, bx + w / 2 + x_off, y1 + fall], outline=col(WHITE, 1.0), width=max(2, int(5 * bs)))
    ax, ay, asx = actor(d, -0.7, 0.85, 1, cam)
    d.rectangle([ax + 50 * asx, ay - 120 * asx, ax + 100 * asx, ay - 60 * asx], outline=col(GOLD, 1.0), width=4)  # clipboard
    if wavek > 0:  # the thing that undoes it: a rising wave
        for k in range(3):
            pts = [(x, FLOOR - wavek * (170 - k * 40) + 14 * math.sin(x / 70 + T * 3 + k)) for x in range(0, W + 40, 40)]
            d.line(pts, fill=col(BLUE, 0.9 - 0.2 * k), width=6)
    tx(d, bx, by + 60, p.get("target", "ALMOST DONE"), 24, ramp(u, 0.2, 0.2), SOFT)


def st_gauge(d, T, u, p):
    cam = lerp(1.0, 1.1, ease(u))
    stage(d, T, 1, cam)
    wx = lerp(-0.9, 0.5, ease(u))
    drain = p.get("mode", "drain") == "drain"
    x, y, s = actor(d, wx, 0.85, 1, cam, bob=6 * abs(math.sin(T * 6)) * (1 - 0.6 * u))
    v = (1 - u) if drain else u
    # meter on its back
    mx, my = x - 20 * s, y - 130 * s
    d.rounded_rectangle([mx - 70 * s, my - 60 * s, mx - 10 * s, my + 60 * s], 10, outline=col(GOLD if v > 0.3 else RED, 1.0), width=5)
    d.rectangle([mx - 62 * s, my + 52 * s - 104 * s * v, mx - 18 * s, my + 52 * s], fill=col(GOLD if v > 0.3 else RED, 0.95))
    pill(d, CX, 330, f"{p.get('meter', 'ENERGY')} {int(v * 100)}%", 1.0, 34, inverted=False)
    for i in range(3):  # passing street lamps for motion
        lx = (CX + 500 - ((T * 220 + i * 420) % 1300))
        d.line([(lx, HZ), (lx, HZ - 160)], fill=col(WHITE, 0.25), width=4)


def st_doors(d, T, u, p):
    cam = lerp(1.0, 1.18, ease(u))
    stage(d, T, 1, cam)
    n = int(p.get("n", 3))
    for i in range(n):
        z = 0.38 + 0.12 * (n - 1 - i)
        wx = (i - (n - 1) / 2) * 0.9
        x, y, s = P3(wx, z, cam)
        w, h = 120 * s * 1.6, 300 * s * 1.6
        lit = (i == n // 2)
        d.rectangle([x - w / 2, y - h, x + w / 2, y], outline=col(GOLD if lit else WHITE, 1.0 if lit else 0.6), width=max(2, int(6 * s)))
        if lit:
            glow(d, x, y - h / 2, 160 * s * 2, GOLD, 0.45 * (0.6 + 0.4 * math.sin(T * 4)), 8)
            ap = ease((u - 0.45) / 0.3)
            d.rectangle([x - w / 2 * (1 - 0.8 * ap), y - h, x + w / 2 * (1 - 0.8 * ap), y], fill=col(GOLD, 0.35 + 0.5 * ap))
    # the character hesitates, sways, then turns
    sway = math.sin(T * 2.2) * 18 * (1 - ease((u - 0.6) / 0.3))
    drift = lerp(0, 160 * (1 if p.get("leave") else -0.2), ease((u - 0.6) / 0.3))
    ax, ay, asx = actor(d, 0.0 + (sway + drift) / 430, 1.05, 1, cam)
    if u > 0.2 and p.get("tag"):
        tx(d, CX, 330, p["tag"], 34, ramp(u, 0.2, 0.2), GOLD)


STUNTS = dict(projectile=st_projectile, crowd=st_crowd, repeat=st_repeat, tower=st_tower, gauge=st_gauge, doors=st_doors)
STUNTS["gridrocket"] = st_projectile


_frame_cache = {}
_vig = None


def _graded(path):
    """3D hook frame -> 1080x1920 with cinematic grade (vignette, grain, a little contrast)."""
    global _vig
    import numpy as np
    from PIL import Image
    if path in _frame_cache:
        return _frame_cache[path]
    im = Image.open(path).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype("float32")
    if _vig is None:
        yy, xx = np.mgrid[0:H, 0:W].astype("float32")
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        _vig = (1.0 - 0.38 * np.clip(r - 0.45, 0, 1) ** 1.4)[..., None]
    a = (a - 128) * 1.08 + 128
    sc = np.clip((np.arange(H, dtype='float32') - 1000) / 700, 0, 1) ** 1.1 * 0.45  # caption scrim
    a = a * (1 - sc)[:, None, None]
    a = a * _vig + np.random.default_rng(int(abs(hash(path)) % 10**6)).normal(0, 5.0, a.shape[:2])[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGB").convert("RGBA")
    if len(_frame_cache) > 8:
        _frame_cache.clear()
    _frame_cache[path] = out
    return out


def make_hook(cfg, intro, est=6.5):
    import os, json
    fn = STUNTS.get(cfg["stunt"], st_projectile)  # custom 3D stunts (hook3d/v2/stunts/*.js) fall back to the 2D projectile
    fdir = os.path.join(cfg.get("dir", "."), "hook3d")
    has3d = os.path.isdir(fdir) and os.path.exists(os.path.join(fdir, "flash.json"))
    flashes = json.load(open(os.path.join(fdir, "flash.json"))) if has3d else []
    nfr = len(flashes)

    def frame3d(d, T):
        i = max(0, min(nfr - 1, int(T * 30)))
        d._image.paste(_graded(os.path.join(fdir, "%04d.jpg" % i)), (0, 0))
        flash(d, flashes[i] * 0.95)

    def shot(d, T, total):
        if has3d:
            frame3d(d, T)
            return
        u = clamp(T / max(total, 0.1))
        fn(d, T, u, cfg.get("params", {}))
        flash(d, clamp(1 - abs(u - 0.47) / 0.025) * 0.5)
        slam(d, cfg["slam"], T, total * 0.8)

    def cold(d, T, dur):
        shot(d, T, est)
        if not has3d:
            flash(d, clamp(1 - T / 0.2) * 0.9)
            if 0.2 < T < 0.7:
                q = (T - 0.2) / 0.5
                r = 80 + 700 * q
                d.ellipse([CX - r, 700 - r * 0.6, CX + r, 700 + r * 0.6], outline=col(WHITE, 0.6 * (1 - q)), width=4)

    def line0(d, t, dur):
        import render as _r
        _r.HARD_CAP = bool(has3d)
        try:
            shot(d, t + intro, dur + intro)
        finally:
            _r.HARD_CAP = False

    line0.__name__ = "hook"  # no fade-in: it continues the cold open
    line0.has3d = has3d
    return cold, line0


# ------------------------------------------------------------------ explanation scenes (chosen from the sentence)
STOP = set("""across nothing people because believe something anything everyone everything perfectly predict looks looking things thing really actually already always never maybe might still first second third around roughly average finished finish finally simply simple makes making means today tomorrow yesterday asked asking tells telling comes coming going getting takes started starts trying tried youre theyre doesnt didnt isnt arent wont cant dont often usually exactly entire person someone anyone along another better worse best worst whole little least without within itself yourself themselves myself ever even ahead away keep kept goes gone wanted wants need needs likely rarely hardly almost quite rather real feel feels felt common outcome about above after again against could would should their there these those which while where when what with from have this that they them then than your yours into over under between because through during before being doing every other some such only also just very more most much many each both either neither whether though until""".split())
NUMW = ["two thirds", "three quarters", "half", "quarter", "twice", "twenty-four", "twenty", "thirty-four", "thirty", "fifty-five", "forty", "sixty-six", "sixty-five", "sixty", "seventy-five", "seventy", "eighty", "ninety", "hundred", "thousand", "nine hundred", "ten", "twelve", "fifteen", "seventeen", "nineteen", "eighteen", "three", "four", "five", "six", "seven", "eight", "nine", "two", "one"]
FRACTION = {"two thirds": .66, "three quarters": .75, "half": .5, "quarter": .25, "twice": .5}


def keywords(s, k=3):
    ws = re.findall(r"[A-Za-z]{6,}", s)
    out = []
    for w in ws:
        lw = w.lower()
        if lw in STOP or lw in [o.lower() for o in out]:
            continue
        out.append(w.upper())
    out.sort(key=lambda w: -len(w))
    pick = [w for w in out[:k]]
    ordered = [w for w in [x.upper() for x in re.findall(r"[A-Za-z]{6,}", s)] if w in pick]
    seen, res = set(), []
    for w in ordered:
        if w not in seen:
            seen.add(w)
            res.append(w)
    return res[:k] or ["IDEA"]


def find_number(s):
    m = re.search(r"\b(\d[\d,.]*\s*(?:%|percent|days?|years?|hours?|labs?|minutes?)?)", s)
    if m:
        return m.group(1).strip().upper()
    low = s.lower()
    for w in NUMW:
        mm = re.search(r"\b(about |roughly |around )?" + w + r"( percent| days| hours| years| times| minutes| quarters| thirds)?\b", low)
        if mm:
            return mm.group(0).strip().upper()
    return None


def frac_of(num):
    n = (num or "").lower()
    for k, v in FRACTION.items():
        if k in n:
            return v
    m = re.search(r"(\d+)\s*(%|percent)", n)
    return int(m.group(1)) / 100 if m else None


def card(d, cx, cy, w, h, a, c=GOLD):
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 30, fill=(0, 0, 0, int(215 * a)), outline=col(c, a), width=5)


def sc_turn(d, t, dur, sentence=""):
    glow(d, CX, 640, 420, GOLD, 0.35, 8)
    person(d, CX, 800, 2.4, 1.0, WHITE)
    for i in range(3):
        r = 260 + i * 110 + 30 * math.sin(t * 3 + i)
        d.ellipse([CX - r, 560 - r * 0.7, CX + r, 560 + r * 0.7], outline=col(GOLD, 0.5 - 0.15 * i), width=3)
    tx(d, CX, 305, "THIS IS ABOUT", 46, ramp(t, 0.3, 0.3), SOFT)
    tx(d, CX, 400, "YOU.", 130, ramp(t, 0.8, 0.25), GOLD)


def sc_number(d, t, dur, sentence=""):
    num = find_number(sentence) or "?"
    fr = frac_of(num)
    glow(d, CX, 560, 460, GOLD, 0.3, 8)
    card(d, CX, 560, 900, 330, ramp(t, 0.1, 0.3))
    size = 120 if len(num) <= 9 else 86 if len(num) <= 13 else 62
    tx(d, CX, 560, num, size, ramp(t, 0.3, 0.3), GOLD)
    if fr is not None:
        d.rounded_rectangle([140, 830, 940, 880], 26, outline=col(WHITE, 0.9), width=4)
        d.rounded_rectangle([146, 836, 146 + 788 * fr * ease((t - 0.7) / 1.0), 874], 20, fill=col(GOLD, 0.95))
    else:
        for i in range(10):
            ang = i * 0.628 + t
            d.ellipse([CX + 360 * math.cos(ang) - 8, 840 + 40 * math.sin(ang) - 8, CX + 360 * math.cos(ang) + 8, 840 + 40 * math.sin(ang) + 8], fill=col(WHITE, 0.5))


def sc_study(d, t, dur, sentence=""):
    yr = re.search(r"\b(19\d\d|20\d\d)\b", sentence)
    names = [w for w in re.findall(r"(?:[A-Z][a-z]{3,} )*([A-Z][a-z]{3,})\b", sentence) if w not in ("But", "And", "That", "This", "They", "When", "Then", "Some", "Most", "What", "Your", "People", "Researchers", "Psychologists", "Psychologist")]
    glow(d, CX, 580, 440, GOLD, 0.25, 8)
    card(d, CX, 560, 880, 520, ramp(t, 0.1, 0.3), WHITE)
    tx(d, CX, 360, "THE STUDY", 60, ramp(t, 0.3, 0.3), GOLD)
    d.line([(190, 420), (890, 420)], fill=col(WHITE, 0.5), width=3)
    # researcher + a row of participants
    person(d, 300, 700, 1.3, 1.0, WHITE)
    d.ellipse([360, 560, 440, 640], outline=col(GOLD, 1.0), width=6)  # magnifier
    d.line([(430, 630), (470, 670)], fill=col(GOLD, 1.0), width=8)
    for i in range(4):
        person(d, 600 + i * 85, 700, 0.55, ramp(t, 0.6 + i * 0.2, 0.3) * 0.85, DIMW)
    tx(d, CX, 770, (names[0].upper() if names else "RESEARCHERS") + (f"  ·  {yr.group(1)}" if yr else ""), 40, ramp(t, 1.0, 0.3), WHITE)


def sc_concept(d, t, dur, sentence="", variant=0):
    kw = keywords(sentence, 3)
    v = variant % 4
    if len(kw) < 2 and v in (1, 2):
        v = 0 if v == 1 else 3
    glow(d, CX, 600, 420, GOLD, 0.22, 8)
    if v == 0:  # figure thinking the key idea
        person(d, CX - 150, 900, 1.8, 1.0, WHITE)
        for i, (bx, by, br) in enumerate(((CX - 20, 640, 22), (CX + 40, 580, 34))):
            d.ellipse([bx - br, by - br, bx + br, by + br], outline=col(GOLD, ramp(t, 0.2 + i * 0.15, 0.3)), width=4)
        w = 660
        card(d, CX + 120, 450, w, 220, ramp(t, 0.5, 0.3))
        tx(d, CX + 120, 450, kw[0], 70 if len(kw[0]) < 9 else 52, ramp(t, 0.7, 0.3), GOLD)
    elif v == 1:  # A vs B
        a = ramp(t, 0.2, 0.3)
        card(d, 300, 560, 400, 420, a, WHITE)
        card(d, 780, 560, 400, 420, ramp(t, 0.6, 0.3), GOLD)
        tx(d, 300, 560, kw[0], 44 if len(kw[0]) < 9 else 34, a, WHITE)
        tx(d, 780, 560, (kw[1] if len(kw) > 1 else "REALITY"), 44 if len(kw[-1]) < 9 else 34, ramp(t, 0.6, 0.3), GOLD)
        tx(d, CX, 560, "≠", 90, ramp(t, 1.0, 0.3), RED)
    elif v == 2:  # chain A → B → C
        ks = (kw + ["RESULT", "NEXT"])[:3]
        for i, k in enumerate(ks):
            cx_ = 210 + i * 330
            a = ramp(t, 0.2 + i * 0.4, 0.3)
            d.rounded_rectangle([cx_ - 140, 480, cx_ + 140, 640], 28, outline=col(GOLD if i == 2 else WHITE, a), width=5)
            tx(d, cx_, 560, k, 34 if len(k) > 8 else 42, a, GOLD if i == 2 else WHITE)
            if i < 2:
                tx(d, cx_ + 165, 560, "→", 60, ramp(t, 0.5 + i * 0.4, 0.2), SOFT)
    else:  # rings + a single word
        for i in range(4):
            r = 120 + i * 95 + 15 * math.sin(t * 2 + i)
            d.ellipse([CX - r, 560 - r, CX + r, 560 + r], outline=col(GOLD if i == 0 else WHITE, (0.9 - 0.2 * i) * ramp(t, 0.1 * i, 0.4)), width=4)
        tx(d, CX, 560, kw[0], 74 if len(kw[0]) < 9 else 54, ramp(t, 0.6, 0.3), WHITE)


def sc_question(d, t, dur, sentence=""):
    glow(d, CX, 600, 440, GOLD, 0.3, 8)
    s = 1 + 0.05 * math.sin(t * 5)
    tx(d, CX, 600, "?", int(520 * s), ramp(t, 0.1, 0.3), GOLD)
    kw = keywords(sentence, 2)
    pill(d, CX, 960, kw[0], ramp(t, 0.6, 0.3), 36, inverted=False)


def sc_takeaway(d, t, dur, sentence=""):
    glow(d, CX, 700, 560, WARM, 0.5, 10)
    x = lerp(CX - 300, CX + 40, ease(t / max(dur, 1) * 1.2))
    person(d, x, 980, 1.5, 1.0, WHITE)
    d.line([(CX - 420, 980), (CX + 420, 980)], fill=col(WHITE, 0.45), width=3)
    d.line([(CX + 300, 980), (CX + 300, 420)], fill=col(WARM, 0.35), width=6)
    kw = keywords(sentence, 3)
    for i, k in enumerate(kw):
        tx(d, CX, 380 + i * 90, k, 62, ramp(t, 0.3 + i * 0.4, 0.3), WARM if i == len(kw) - 1 else WHITE)


# ------------------------------------------------------------------ captions + assembly
_cap = {}


def cap_lines(text, size, maxw=920):
    key = (text, size)
    if key not in _cap:
        _cap[key] = wrap(text.upper().replace("’", "'"), size, maxw)
    return _cap[key]


def with_caption(fn, text, acc):
    n = len(text)
    size = 84 if n <= 34 else 72 if n <= 70 else 62 if n <= 110 else 54
    while len(cap_lines(text, size)) > (3 if size >= 62 else 6) and size > 46:
        size -= 4
    lines = cap_lines(text, size)
    lh = size * 1.18
    yc = 1160 + size * 0.6 + (len(lines) - 1) * lh / 2
    accent = set(acc) if acc else None

    def scene(d, t, dur):
        fn(d, t, dur)
        caption(d, lines, t, dur, y=yc, size=size, accent=accent)
    scene.__name__ = fn.__name__
    return scene


def split_sentences(txt):
    return [s.strip() for s in re.split(r"(?<=[.?!…])\s+", txt.strip()) if s.strip()]


def group_lines(sents):
    """line 0 = hook sentences up to the turn; line 1 = the turn; then merge tiny sentences; last = CTA."""
    cta = sents[-1] if sents[-1].lower().startswith("follow lanzofocus") else None
    body = sents[:-1] if cta else sents
    ti = next((i for i, s in enumerate(body) if re.match(r"(But|And) you know|Now here's the lesson", s)), 2)
    hook = " ".join(body[:ti])
    turn = body[ti]
    # the turn sentence may continue with its answer ("... You.") in the next tiny sentence
    j = ti + 1
    while j < len(body) and len(body[j].split()) <= 4 and len(turn.split()) < 24:
        turn += " " + body[j]
        j += 1
    rest, cur = [], ""
    for s in body[j:]:
        cur = (cur + " " + s).strip()
        if len(cur.split()) >= 9:
            rest.append(cur)
            cur = ""
    if cur:
        if rest:
            rest[-1] += " " + cur
        else:
            rest.append(cur)
    return [hook, turn] + rest, cta


def bigwords(fn, text, times=None, y=1290, cap=180):
    """3D-hook captions in the reference style: one huge outlined word at a time, long words in red."""
    import re as _re
    ws = text.upper().replace("\u2019", "'").split()
    wt = [len(w.strip(".,?!")) + 2.5 + (3 if w[-1:] in ".?!" else 1.2 if w[-1:] == "," else 0) for w in ws]
    tot = sum(wt)

    starts = [s for _w, s in times] if times and len(times) == len(ws) else None

    def scene(d, t, dur):
        fn(d, t, dur)
        k = 0.97 * dur / tot
        a = 0.0
        for wi, (w, x) in enumerate(zip(ws, wt)):
            if starts is not None:   # real narration timing: a word is on screen from when it is spoken until the next one
                s0 = starts[wi] - 0.04
                s1 = starts[wi + 1] - 0.04 if wi + 1 < len(ws) else 1e9
                hit = s0 <= t < s1
                age = t - s0
            else:
                hit = a * k <= t < (a + x) * k or w is ws[-1] and t >= a * k
                age = t - a * k
            if hit:
                core = w.strip(".,?!")
                size = int(min(cap, 1180 / max(3, len(core))))
                import math as _m
                q = min(1.0, age / 0.16)
                pop = 1 + 0.55 * (1 - q) ** 2 + 0.07 * _m.sin(q * _m.pi * 3) * (1 - q)   # overshoot-and-settle
                tilt = (-5 if (len(core) % 2) else 5) * (1 - q) ** 1.5
                f = font(int(size * pop))
                red = len(core) >= 7
                fill = (255, 62, 78, 255) if red else (255, 255, 255, 255)
                tw = int(d.textlength(core, font=f)) + 140; th = int(size * pop * 1.9)
                from PIL import Image as _I, ImageDraw as _D
                lay = _I.new("RGBA", (tw, th), (0, 0, 0, 0)); ld = _D.Draw(lay)
                ld.text((tw / 2, th / 2 + 10), core, font=f, fill=(0, 0, 0, 255), anchor="mm", stroke_width=24, stroke_fill=(0, 0, 0, 255))
                ld.text((tw / 2, th / 2), core, font=f, fill=fill, anchor="mm", stroke_width=12, stroke_fill=(10, 14, 30, 255))
                if tilt: lay = lay.rotate(tilt, resample=_I.BICUBIC, expand=True)
                d._image.paste(lay, (int(W / 2 - lay.width / 2 + 6 * _m.sin(age * 90) * (1 - q)), int(y - lay.height / 2)), lay)
                break
            a += x
    scene.__name__ = "hook"
    return scene


def make(raw, cfg, intro):
    sents = split_sentences(raw)
    lines, cta = (list(cfg["lines"]), sents[-1]) if cfg.get("lines") else group_lines(sents)
    cold, line0 = make_hook(cfg, intro, len(lines[0].split()) * 0.27 + intro)
    spec = [(lines[0], line0, ["…"]), (lines[1], lambda d, t, dur, s=lines[1]: sc_turn(d, t, dur, s), ["YOU?", "YOU."])]
    body = lines[2:]
    vi = 0
    for i, ln in enumerate(body):
        last = i == len(body) - 1
        low = ln.lower()
        if last:
            fn = sc_takeaway
        elif "?" in ln and i == 0:
            fn = sc_question
        elif re.search(r"\b(study|experiment|researchers?|psychologists?|professor|economist|scientists?|trial)\b", low) and i < 3 and not find_number(ln) or re.search(r"\b(19|20)\d\d\b", ln):
            fn = sc_study
        elif find_number(ln):
            fn = sc_number
        else:
            vi += 1
            fn = (lambda v: (lambda d, t, dur, s="": sc_concept(d, t, dur, s, v)))(vi)
        spec.append((ln, (lambda f, s: (lambda d, t, dur: f(d, t, dur, s)))(fn, ln), None))
    acc = lambda ln: [w.upper().strip(".,?'") for w in re.findall(r"[A-Za-z']{7,}", ln)][:4]
    spec = [(ln, fn, a if a is not None else acc(ln)) for ln, fn, a in spec]
    scenes = [with_caption(fn, ln, a) for ln, fn, a in spec]
    _times = None
    try:
        import json as _j, os as _o, wordtimes as _wt
        _tp = _o.path.join(cfg.get("dir", "."), "timings.json")
        if _o.path.exists(_tp):
            _tm = _j.load(open(_tp))
            _times = _wt.line_word_times(cfg.get("dir", "."), [s[0] for s in spec], _tm["segments"], _tm["intro"])
    except Exception as _e:
        print("word timing unavailable:", _e)
    if getattr(line0, 'has3d', False):
        scenes[0] = bigwords(line0, lines[0], _times[0] if _times else None)
    follow_text = cta or "Follow LanzoFocus for daily ideas that make you think."
    texts = [s[0] for s in spec] + [follow_text]
    scenes.append(s_follow)
    if "become" in follow_text.lower():
        sub = ("FOR DAILY IDEAS TO", "BECOME 1% BETTER.")
    else:
        sub = ("FOR DAILY IDEAS THAT", "MAKE YOU THINK.")
    return texts, scenes, [(t, s, None) for t, s in zip(texts, scenes)], cold, sub, 1
