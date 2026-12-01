"""TaleBros #7 "The ice that got colder" (hybrid 2D bros / 3D kitchen): composites the flat vector bros
(story.py) into the Cycles frames (scene.py), adds the hook rewind, salt stream, thermometer readouts, the science
labels (salt / freezing point / heat), the soda spray, bubbles, captions, freeze-frame ending and the mix
("two faced" low in the background, drop on the spray).

python3 projects/tb07_salty_ice/voices.py                       # once: voice lines
python3 projects/tb07_salty_ice/scene.py --pct 50 --samples 16   # 3D frames -> output/tb07_frames/
python3 projects/tb07_salty_ice/film.py                          # -> output/TaleBros_07_The_Ice_That_Got_Colder_9x16.mp4
"""
import json, math, os, sys

import cairo
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
import tbfilm as F  # noqa: E402
import story as S  # noqa: E402
from talebros import rgb, back_out, INK  # noqa: E402
from tbfilm import W, H, SR, seg, tt  # noqa: E402

FRAMES = os.path.join(ROOT, "output", "tb07_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_07_The_Ice_That_Got_Colder_9x16.mp4")
FPS = 30
LAST = S.F_END
T_FREEZE = S.T_FREEZE
T_LOGO = T_FREEZE + 0.5
END = T_FREEZE + 1.7

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"rex1": "Just use ice.", "jax0": "NEEDS SALT!", "theo1": "Wait. That's actually...",
        "jax1": "I MADE THE ICE DISAPPEAR!", "rex2": "YOU RUINED THE ICE!",
        "theo2": "Salt lowers water's freezing point.",
        "theo3": "The ice melts, but the mixture can become colder.", "jax2": "SCIENCE!"}
LOUD = ("jax0", "jax1", "rex2", "jax2")
NARR = {"n1": ("Theo added salt to ice... and made the mixture even colder.", ("SALT", "COLDER.")),
        "n2": ("He understood the science. Not the bottle.", ("SCIENCE.", "BOTTLE."))}
MACRO = ("C1", "C4", "C7", "C10", "C11")


# ------------------------------------------------------------------ compositing the 2D bros (as in #6)
def card_quad(pts):
    (u0, v0, z0), (u1, v1, z1), (u2, v2, z2) = pts
    z3 = z1 + z2 - z0
    u3 = 0.5 + ((u1 - .5) * z1 + (u2 - .5) * z2 - (u0 - .5) * z0) / z3
    v3 = 0.5 + ((v1 - .5) * z1 + (v2 - .5) * z2 - (v0 - .5) * z0) / z3
    k = S.CARD_B / -S.CARD_T
    out = []
    for (uf, vf, zf), (ut, vt, zt) in zip([(u0, v0, z0), (u1, v1, z1)], [(u2, v2, z2), (u3, v3, z3)]):
        zb = zf + (zf - zt) * k
        ub = 0.5 + ((uf - .5) * zf + ((uf - .5) * zf - (ut - .5) * zt) * k) / zb
        vb = 0.5 + ((vf - .5) * zf + ((vf - .5) * zf - (vt - .5) * zt) * k) / zb
        out.append((ub * W, vb * H))
    return [out[0], out[1], (u3 * W, v3 * H), (u2 * W, v2 * H)]


def persp_coeffs(dst, src):
    A, bv = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); bv.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); bv.append(v)
    return np.linalg.solve(np.array(A, float), np.array(bv, float)).tolist()


def card_point(pts, ux, uy):
    q = card_quad(pts)
    src = [(S.CARD_L, S.CARD_B), (S.CARD_R, S.CARD_B), (S.CARD_R, S.CARD_T), (S.CARD_L, S.CARD_T)]
    c = persp_coeffs(src, q)
    d = c[6] * ux + c[7] * uy + 1
    return (c[0] * ux + c[1] * uy + c[2]) / d, (c[3] * ux + c[4] * uy + c[5]) / d


def visible(pts):
    return min(p[2] for p in pts) > 0.05


def onscreen(pts, margin=0):
    q = card_quad(pts)
    xs, ys = [p[0] for p in q], [p[1] for p in q]
    return max(xs) > -margin and min(xs) < W + margin and max(ys) > 0 and min(ys) < H


def composite(i, t, freeze=0.0):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    meta = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    proj = meta["cards"]
    S.HANDS.clear()
    for who in sorted(proj, key=lambda w: -(proj[w][0][2] + proj[w][1][2])):
        if not visible(proj[who]):
            continue
        quad = card_quad(proj[who])
        span = max(math.dist(quad[0], quad[1]) / (S.CARD_R - S.CARD_L), math.dist(quad[0], quad[3]) / (S.CARD_B - S.CARD_T))
        scale = min(4.0, max(0.12, span * 1.15))
        spr = S.sprite(who, t, scale, meta["back"][who])
        sw, sh = spr.size
        src = [(0, sh), (sw, sh), (sw, 0), (0, 0)]
        layer.alpha_composite(spr.transform((W, H), Image.PERSPECTIVE, persp_coeffs(quad, src), Image.BICUBIC))
    ch = np.asarray(layer, dtype=np.float32) / 255.0
    ch[:, :, :3] *= ch[:, :, 3:4]
    rgb3 = a3[:, :, :3] * a3[:, :, 3:4]
    ca = ch[:, :, 3:4] * vis
    out = rgb3 * (1 - ca) + ch[:, :, :3] * vis
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB")
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=3))
    if freeze:
        img = ImageEnhance.Color(img).enhance(1 + 0.45 * freeze)
        img = ImageEnhance.Contrast(img).enhance(1 + 0.15 * freeze)
    a = np.asarray(img.convert("RGBA"), dtype=np.uint8)[:, :, [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_ARGB32, W, H), a, meta


def scr(meta, key):
    p = meta["pts"][key]
    return (p[0] * W, p[1] * H) if p[2] > 0 else None


def hand(meta, who):
    """Screen position of the held prop's marked point (salt spout / bottle mouth)."""
    if who not in S.HANDS or not visible(meta["cards"][who]):
        return None
    return card_point(meta["cards"][who], *S.HANDS[who])


# ------------------------------------------------------------------ overlays
def tag(c, txt, x, y, a, col="#ffd23a", size=46, txt_col=None):
    if a <= 0:
        return
    c.push_group()
    w = tb.text_size(c, txt, size)[0] + 60
    tb.rrect(c, x - w / 2, y - size * 0.87, w, size * 1.74, size * 0.82)
    tb.fs(c, rgb("#1d1d24"), 5, rgb(col))
    tb.outlined_text(c, txt, x, y + 2, size, rgb(txt_col or col), INK, 6)
    c.pop_group_to_source()
    c.paint_with_alpha(min(1, a))


def arrow(c, x0, y0, x1, y1, col, w=14, a=1.0, head=34):
    ang = math.atan2(y1 - y0, x1 - x0)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for lw, cc in ((w + 10, INK), (w, col)):
        c.move_to(x0, y0)
        c.line_to(x1 - math.cos(ang) * head * 0.6, y1 - math.sin(ang) * head * 0.6)
        c.set_source_rgba(*cc, a)
        c.set_line_width(lw)
        c.stroke()
    c.move_to(x1, y1)
    c.line_to(x1 - head * math.cos(ang - 0.5), y1 - head * math.sin(ang - 0.5))
    c.line_to(x1 - head * math.cos(ang + 0.5), y1 - head * math.sin(ang + 0.5))
    c.close_path()
    c.set_source_rgba(*col, a)
    c.fill_preserve()
    c.set_source_rgba(*INK, a)
    c.set_line_width(5)
    c.stroke()


def leader(c, p, x, y, a):
    c.move_to(*p)
    c.line_to(x, y)
    c.set_source_rgba(1, 1, 1, a)
    c.set_line_width(5)
    c.stroke()
    c.arc(p[0], p[1], 10, 0, 2 * math.pi)
    c.set_source_rgba(1, 1, 1, a)
    c.fill()


def fmt_temp(T):
    return f"{T:+.0f} °C".replace("+0 ", "0 ").replace("-", "−")


def readout(c, t, meta):
    """Thermometer reading next to the top of the red column."""
    sh = S.shot_at(t)
    if sh not in ("C1", "C4", "C7", "C12"):
        return
    p = scr(meta, "temp")
    if p is None or not (-50 < p[0] < W + 50 and 0 < p[1] < H):
        return
    T = S.temp_at(t)
    col = "#7ff0ff" if T < 0.5 else "#ff8a5c"
    big = sh in ("C1", "C7")
    x = min(W - 200, p[0] + (230 if big else 170))
    y = max(300, min(H - 300, p[1]))
    leader(c, p, x - 120, y, 0.9)
    tag(c, fmt_temp(T), x, y, 1.0, col, 74 if big else 56)
    if sh in ("C1", "C7") and T < 0:
        z = scr(meta, "zero")
        if z:
            tag(c, "0 °C", max(140, z[0] - 210), z[1], seg(t, 8.9 if sh == "C7" else 0.3, 9.2 if sh == "C7" else 0.6),
                "#ffffff", 40)


def salt_stream(c, t, meta):
    if not (S.T_SALT0 <= t < S.T_SALT1 + 0.2):
        return
    a = hand(meta, "jax")
    b = scr(meta, "bowl_in")
    if a is None or b is None:
        return
    rng = np.random.default_rng(int(t * 30))
    k = 1 - seg(t, S.T_SALT1, S.T_SALT1 + 0.2)
    sc = max(0.5, min(3.0, math.dist(a, b) / 500))
    for i in range(int(90 * k)):
        u = (rng.random() + t * 3) % 1.0
        x = a[0] + (b[0] - a[0]) * u + rng.normal(0, 7 + 30 * u) * sc
        y = a[1] + (b[1] - a[1]) * u * u * 0.6 + (b[1] - a[1]) * 0.4 * u
        c.rectangle(x - 3 * sc, y - 3 * sc, 6 * sc, 6 * sc)
        c.set_source_rgba(1, 1, 1, 0.95)
        c.fill()
    # little pile-up puff at the bowl
    for i in range(6):
        c.arc(b[0] + rng.normal(0, 40) * sc, b[1] + rng.normal(0, 10) * sc, rng.uniform(8, 18) * sc, 0, 2 * math.pi)
        c.set_source_rgba(1, 1, 1, 0.5 * k)
        c.fill()


def shake_lines(c, t, meta):
    if not (S.T_SHAKE0 <= t < S.T_SHAKE1):
        return
    p = hand(meta, "jax")
    if p is None:
        return
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    sc = 1.0 if S.shot_at(t) == "C13" else 0.5
    for i, (dx, dy) in enumerate(((-90, -20), (90, -10), (-80, 60), (85, 70))):
        w = 1 if (int(t * 14) + i) % 2 else 0.6
        c.move_to(p[0] + dx * sc, p[1] + dy * sc)
        c.line_to(p[0] + dx * 1.5 * sc, p[1] + (dy - 30) * sc)
        c.set_source_rgba(*INK, w)
        c.set_line_width(9 * sc)
        c.stroke()


def spray(c, t, meta):
    """Soda geyser from the bottle mouth toward Rex + Theo; the cap pops off."""
    if not (S.T_OPEN - 0.02 <= t < S.T_OPEN + 1.5):
        return
    p = hand(meta, "jax")
    if p is None:
        return
    tgt = []
    for who in ("rex", "theo"):
        pts = meta["cards"][who]
        if visible(pts):
            tgt.append(card_point(pts, 0, -420))
    if not tgt:
        tgt = [(p[0] - 700, p[1] - 150)]
    u = t - S.T_OPEN
    sc = max(0.6, min(2.0, math.dist(p, tgt[0]) / 600))
    # cap flying up
    cx, cy = p[0] + 60 * u * sc * 10, p[1] - (900 * u - 1600 * u * u) * sc
    if u < 0.7:
        tb.rrect(c, cx - 14 * sc, cy - 9 * sc, 28 * sc, 18 * sc, 4)
        tb.fs(c, rgb("#d8322a"), 4)
    strength = 1 - seg(u, 0.75, 1.5)
    rng = np.random.default_rng(11)
    for i in range(140):
        t_emit = rng.uniform(0, 1.2)
        age = u - t_emit
        if age < 0 or age > 0.45 or t_emit > 0.75 + 0.6 * strength:
            continue
        g = tgt[i % len(tgt)]
        k = age / 0.45
        jx, jy = rng.normal(0, 60) * sc, rng.normal(0, 50) * sc
        x = p[0] + (g[0] + jx - p[0]) * k
        y = p[1] + (g[1] + jy - p[1]) * k - math.sin(k * math.pi) * 160 * sc
        r = (10 + 26 * k) * sc * rng.uniform(0.6, 1.3)
        c.arc(x, y, r, 0, 2 * math.pi)
        col = (0.95, 0.88, 0.74) if i % 3 else (0.62, 0.32, 0.12)
        c.set_source_rgba(*col, 0.92)
        c.fill()
    if u < 0.25:   # foam burst at the mouth
        for i in range(8):
            ang = rng.uniform(0, 2 * math.pi)
            c.arc(p[0] + math.cos(ang) * 30 * sc, p[1] + math.sin(ang) * 30 * sc, 22 * sc * (1 - u * 2), 0, 2 * math.pi)
            c.set_source_rgba(0.98, 0.93, 0.82, 0.95)
            c.fill()


def science(c, t, meta):
    sh = S.shot_at(t)
    if sh == "C10":       # macro: salt grains on the ice -> meltwater
        g, cu, wa = scr(meta, "grain"), scr(meta, "cube"), scr(meta, "water")
        if g:
            a = seg(t, 12.5, 12.8)
            leader(c, g, 300, 860, a)
            tag(c, "SALT", 280, 860, a, "#ffffff", 64)
        if cu:
            a = seg(t, 12.9, 13.2)
            leader(c, (cu[0] + 60, cu[1] + 40), W - 300, 820, a)
            tag(c, "ICE", W - 280, 820, a, "#7ff0ff", 64)
        if wa:
            a = seg(t, 13.3, 13.6)
            wx, wy = min(W - 200, max(200, wa[0])), min(H - 300, wa[1])
            leader(c, (wx, wy), W / 2, H - 420, a)
            tag(c, "MELTWATER", W / 2, H - 420, a, "#9fd0ff", 60)
    elif sh == "C11":     # the freezing point drops
        z, m = scr(meta, "zero"), scr(meta, "m12")
        if z and m:
            a1, a2 = seg(t, 14.0, 14.3), seg(t, 14.5, 14.8)
            for p, a in ((z, a1), (m, a2)):
                c.move_to(p[0] - 150, p[1])
                c.line_to(p[0] + 150, p[1])
                c.set_source_rgba(1, 1, 1, a)
                c.set_line_width(6)
                c.set_dash([18, 12])
                c.stroke()
                c.set_dash([])
            tag(c, "PLAIN WATER FREEZES: 0 °C", W / 2, max(300, z[1] - 110), a1, "#ffffff", 46)
            tag(c, "SALT WATER: STILL LIQUID AT −12 °C", W / 2, min(H - 330, m[1] + 110), a2, "#7ff0ff", 42)
            if a2 > 0:
                arrow(c, z[0] - 240, z[1] + 20, z[0] - 240, z[0] * 0 + m[1] - 10, rgb("#7ff0ff"), 16, a2)
            tag(c, "FREEZING POINT ↓", W / 2, 360, seg(t, 14.9, 15.1), "#ffd23a", 58)
    elif sh == "C12":     # heat leaves the soda/bowl and goes into melting the ice
        cu, bo, wl = scr(meta, "cube"), scr(meta, "bottle"), scr(meta, "wall")
        if cu and bo and wl:
            a = seg(t, 15.6, 15.9)
            ph = (t * 1.6) % 1.0
            for src in (bo, wl):
                for j in range(2):
                    k = (ph + j * 0.5) % 1.0
                    x0 = src[0] + (cu[0] - src[0]) * k * 0.4
                    y0 = src[1] + (cu[1] - src[1]) * k * 0.4 - 30
                    arrow(c, x0, y0, x0 + (cu[0] - src[0]) * 0.45, y0 + (cu[1] - src[1]) * 0.45,
                          rgb("#ff8a3a"), 12, a * math.sin(k * math.pi), 28)
            tag(c, "HEAT", (bo[0] + wl[0]) / 2, min(bo[1], wl[1]) - 120, a, "#ff8a3a", 54)
            tag(c, "MELTING PULLS HEAT IN", W / 2, H - 470, seg(t, 16.4, 16.7), "#ffd23a", 50)
            tag(c, "= COLDER SODA", W / 2, H - 370, seg(t, 17.3, 17.6), "#7ff0ff", 50)


def rewind(c, t):
    if not (S.T_REWIND - 0.18 <= t < S.T_REWIND + 0.3):
        return
    k = 1 - abs(t - S.T_REWIND) / 0.3
    rng = np.random.default_rng(int(t * 60))
    for i in range(10):
        y = rng.uniform(0, H)
        c.rectangle(0, y, W, rng.uniform(6, 30))
        c.set_source_rgba(1, 1, 1, 0.25 * k)
        c.fill()
    c.push_group()
    for dx in (0, 70):
        c.move_to(110 + dx, 380)
        c.line_to(170 + dx, 345)
        c.line_to(170 + dx, 415)
        c.close_path()
        tb.fs(c, (1, 1, 1), 6)
    tb.outlined_text(c, "REWIND", 330, 382, 54, (1, 1, 1), INK, 10, center=False)
    c.pop_group_to_source()
    c.paint_with_alpha(min(1, k * 2))


def bubbles(c, t, meta):
    sh = S.shot_at(t)
    for k, who in S.SPEAKER.items():
        t0, d = S.START[k], V.dur[k]
        if not (t0 - 0.05 <= t < t0 + d + 0.25):
            continue
        pts = meta["cards"][who]
        prog = (t - t0 + 0.05) / 0.22
        size = 70 if k in LOUD else 50
        if sh in MACRO or not visible(pts) or not onscreen(pts, -60):
            tb.speech_bubble(c, TEXT[k], W / 2, 600 if sh != "C11" else H - 160, 1, prog, size=size, maxw=640,
                             above=90)
            continue
        sx, sy = card_point(pts, 0, -570)
        sx = max(250, min(W - 250, sx))
        sy = max(470, min(H - 380, sy))
        tb.speech_bubble(c, TEXT[k], sx, sy, 1 if sx < W / 2 else -1, prog, size=size, maxw=640, above=90)


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    frozen = t >= T_FREEZE
    idx = LAST if frozen else min(LAST, int(round(t * FPS)))
    ti = idx / FPS
    img, _keep, meta = composite(idx, ti, 1.0 if frozen else 0.0)
    c.save()
    if frozen:
        z = 1 + 0.08 * back_out(seg(t, T_FREEZE, T_FREEZE + 0.25), 2)
        c.translate(W / 2, H * 0.45)
        c.scale(z, z)
        c.translate(-W / 2, -H * 0.45)
    if S.T_REWIND - 0.18 <= t < S.T_REWIND + 0.3:   # rewind wobble
        c.translate(30 * math.sin(t * 90), 0)
    c.set_source_surface(img, 0, 0)
    c.paint()
    salt_stream(c, ti, meta)
    shake_lines(c, ti, meta)
    spray(c, ti, meta)
    c.restore()
    if not frozen:
        readout(c, t, meta)
        science(c, t, meta)
        bubbles(c, t, meta)
    rewind(c, t)
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, until=3.75 if k == "n1" else T_FREEZE, y=230)
    if frozen:
        F.flash(c, t, T_FREEZE, 0.22, 0.85)
        if t >= T_LOGO:
            k = (t - T_LOGO) / 0.3
            tb.ribbon(c, "TaleBros", W / 2, 1560, rgb("#d8322a"), 120, k)
            if t > T_LOGO + 0.2:
                tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 1705, 54, rgb("#ffd23a"), INK, 12)
    F.vignette(c, 0.35)
    return surf


# ------------------------------------------------------------------ sound
def mix():
    n = int((END + 0.3) * SR)
    t_ = np.arange(n) / SR
    voice = V.track(n)
    fx = F.Sfx(n, seed=7)
    # kitchen room tone: fridge hum + a faint bird outside the window
    hum = np.sin(2 * np.pi * 60 * t_) * 0.5 + np.sin(2 * np.pi * 120 * t_) * 0.25
    fx.put(0, hum * (0.5 + 0.5 * fx.lp(np.abs(fx.noise(n / SR)), 4000)), 0.025)
    fx.put(0, fx.lp(fx.noise(n / SR), 300), 0.12)
    rng = np.random.default_rng(5)
    for tb_ in np.cumsum(rng.uniform(1.5, 3.5, 14)):
        if tb_ < END - 1:
            x = tt(0.08)
            fx.put(tb_, np.sin(2 * np.pi * (3200 + 800 * np.sin(x * 70)) * x) * np.sin(np.pi * x / 0.08), 0.015)
    for t0, _ in S.SHOTS[1:]:
        fx.whoosh(t0 - 0.15, 0.35, 0.1)
    # hook: descending "plunge" tone + crackle of frost
    x = tt(1.5)
    fx.put(0.15, np.sin(2 * np.pi * (900 - 500 * x) * x) * np.exp(-x * 1.2) * np.sin(np.pi * x / 1.5), 0.08)
    # rewind: reversed whoosh + tape squeal
    x = tt(0.45)
    fx.put(S.T_REWIND - 0.2, np.sin(2 * np.pi * (2400 - 1800 * x) * x) * np.sin(np.pi * x / 0.45), 0.1)
    fx.whoosh(S.T_REWIND - 0.2, 0.45, 0.35)
    # ice cubes clinking into the steel bowl
    for i in range(len(S.SPAWN)):
        tc = S.T_FALL + i * 0.045 + 0.34
        for f in (2900 + 170 * i, 4100 + 90 * i):
            fx.bell(tc, f, 0.05, 0.35)
        fx.put(tc, fx.lp(fx.noise(0.05), 3) * np.exp(-tt(0.05) * 60), 0.12)
    # salt pouring hiss
    d = S.T_SALT1 - S.T_SALT0
    hiss = fx.noise(d) - fx.lp(fx.noise(d), 6)
    fx.put(S.T_SALT0, hiss * np.sin(np.pi * tt(d) / d) ** 0.3, 0.05)
    # melting: crackles and pops of ice
    for tc in np.sort(rng.uniform(S.T_MELT0, S.T_MELT1 + 1.5, 40)):
        fx.put(tc, fx.lp(fx.noise(0.02), 2) * np.exp(-tt(0.02) * 200), 0.25 * rng.uniform(0.3, 1))
    x = tt(2.4)                                       # thermometer sliding down
    fx.put(8.7, np.sin(2 * np.pi * (700 - 230 * x) * x) * np.sin(np.pi * x / 2.4), 0.05)
    for tl in (12.5, 12.9, 13.3, 14.0, 14.5, 14.9, 15.6, 16.4, 17.3):   # label pings
        fx.bell(tl, 1320 if tl < 15 else 1760, 0.04, 0.5)
    # shaking: slosh
    d = S.T_SHAKE1 - S.T_SHAKE0
    sl = fx.lp(fx.noise(d), 30) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * tt(d)))
    fx.put(S.T_SHAKE0, sl, 0.35)
    # cap pop + spray + splats
    fx.pop(S.T_OPEN, 0.5)
    fx.boom(S.T_OPEN, 0.3, 70)
    d = 1.3
    spr = fx.noise(d) - fx.lp(fx.noise(d), 4)
    fx.put(S.T_OPEN + 0.02, spr * np.exp(-tt(d) * 1.6), 0.25)
    for k in range(5):
        fx.put(S.T_OPEN + 0.2 + k * 0.11, fx.lp(fx.noise(0.12), 12) * np.exp(-tt(0.12) * 30), 0.3)
    for k in range(6):                                # drips
        fx.bell(21.8 + k * 0.45, 1500 + 120 * (k % 3), 0.03, 0.15)
    xs = tt(0.35)
    fx.put(T_FREEZE, fx.lp(fx.noise(0.35), 2) * np.sin(2 * np.pi * (14 * xs ** 0.5)) * np.exp(-xs * 4), 0.5)
    fx.logo(T_LOGO)
    # music: "two faced", low in the background; drop on the spray
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = np.where(t_ < S.T_DROP, 0.13, 0.3)
    gain = np.where(t_ < S.T_REWIND, 0.2, gain)
    gain *= np.clip(t_ / 0.5, 0, 1) * np.clip((T_FREEZE + 0.05 - t_) / 0.08, 0, 1)
    out = voice + music * gain * F.duck_curve(voice) + fx.out
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
