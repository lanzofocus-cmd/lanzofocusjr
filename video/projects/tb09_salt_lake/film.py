"""TaleBros #9 "The lake that made everyone float" (hybrid 2D bros / 3D salt lake): composites the flat vector bros
(story.py) into the Cycles frames (scene.py), adds splashes, the egg-experiment labels (plain vs very salty water,
dissolved salt, buoyancy arrows), crown sparkles, safety tags, bubbles, captions, freeze-frame ending and the mix
("two faced" low in the background, drop on Jax's crown).

python3 projects/tb09_salt_lake/voices.py                       # once: voice lines
python3 projects/tb09_salt_lake/scene.py --pct 50 --samples 16   # 3D frames -> output/tb09_frames/
python3 projects/tb09_salt_lake/film.py                          # -> output/TaleBros_09_The_Lake_That_Made_Everyone_Float_9x16.mp4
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

FRAMES = os.path.join(ROOT, "output", "tb09_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_09_The_Lake_That_Made_Everyone_Float_9x16.mp4")
FPS = 30
LAST = S.F_END
T_FREEZE = S.T_FREEZE
T_LOGO = T_FREEZE + 0.5
END = T_FREEZE + 1.7

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"jax1": "WHY AM I FLOATING LIKE THIS?!", "rex1": "Okay... this is actually amazing.",
        "theo1": "The water has so much dissolved salt that it's denser than normal water. That makes floating easier.",
        "jax2": "Finally. A lake that respects me.", "rex2": "It respects your buoyancy."}
LOUD = ("jax1",)
NARR = {"n1": ("Jax entered the world's saltiest lake... and suddenly became a floating chair.", ("SALTIEST", "FLOATING", "CHAIR.")),
        "n2": ("Please don't try this in random lakes.", ("DON'T", "RANDOM"))}
MACRO = ("C7",)
import lake as K  # noqa: E402
T_HIT = S.T_EGG + math.sqrt((0.5 - (K.TANK_Z + K.WATER_IN - K.TABLE_Z)) / 4.9)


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


def ring(c, p, t, col=(1.0, 0.2, 0.12), a=1.0, r0=30):
    for k in range(3):
        u = (t * 1.4 + k / 3) % 1.0
        c.arc(p[0], p[1], r0 + 120 * u, 0, 2 * math.pi)
        c.set_source_rgba(*col, a * (1 - u))
        c.set_line_width(9 * (1 - u) + 2)
        c.stroke()
    c.arc(p[0], p[1], r0 * 0.5, 0, 2 * math.pi)
    c.set_source_rgba(*col, a)
    c.fill()


def force(c, p, a, label="FORCE", size=50, length=260):
    if p is None or a <= 0:
        return
    x, y = p
    if not label:
        arrow(c, x, y - length - 40, x, y - 30, rgb("#ff5a3c"), 22, min(1, a), 56)
        return
    bounce = 10 * math.sin(a * 10) * (a < 1)
    arrow(c, x, y - length - 40 + bounce, x, y - 30 + bounce, rgb("#ff5a3c"), 22, min(1, a), 56)
    tag(c, label, x, y - length - 100, a, "#ff8a5c", size)


def splash(c, p, t0, t, s=1.0):
    """Water burst at a screen point (a bro popping up)."""
    u = (t - t0) / 0.7
    if p is None or not 0 <= u < 1:
        return
    rng = np.random.default_rng(int(t0 * 100))
    for i in range(22):
        ang = rng.uniform(0.15, math.pi - 0.15)
        sp = rng.uniform(250, 650) * s
        x = p[0] + math.cos(ang) * sp * u * 0.9
        y = p[1] - math.sin(ang) * sp * u + 1500 * s * u * u
        r = rng.uniform(7, 15) * s * (1 - 0.5 * u)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgba(0.92, 0.99, 1.0, 0.9 * (1 - u))
        c.fill_preserve()
        c.set_source_rgba(0.2, 0.55, 0.6, 0.6 * (1 - u))
        c.set_line_width(3)
        c.stroke()
    for k in range(2):
        v = min(1, u * 1.6 + k * 0.25)
        c.save()
        c.translate(*p)
        c.scale(1, 0.22)
        c.arc(0, 0, (120 + 260 * v) * s, 0, 2 * math.pi)
        c.restore()
        c.set_source_rgba(1, 1, 1, 0.8 * (1 - v))
        c.set_line_width(8 * (1 - v) + 2)
        c.stroke()


def sparkles(c, p, t, a=1.0, r=150):
    if p is None or a <= 0:
        return
    for k in range(6):
        ang = k * math.pi / 3 + t * 1.5
        u = (t * 1.8 + k / 6) % 1.0
        x, y = p[0] + math.cos(ang) * r * (0.6 + 0.4 * u), p[1] + math.sin(ang) * r * 0.7 * (0.6 + 0.4 * u)
        s = 26 * math.sin(math.pi * u)
        c.move_to(x, y - s)
        for q in range(1, 8):
            rr = s if q % 2 == 0 else s * 0.3
            c.line_to(x + rr * math.sin(q * math.pi / 4), y - rr * math.cos(q * math.pi / 4))
        c.close_path()
        c.set_source_rgba(1, 0.9, 0.3, a)
        c.fill()


def bro_point(meta, who, ux, uy):
    pts = meta["cards"][who]
    return card_point(pts, ux, uy) if visible(pts) and onscreen(pts) else None


def science(c, t, meta):
    sh = S.shot_at(t)
    for who, tp in S.T_POP.items():
        if tp <= t < tp + 0.7:
            q = meta["cards"][who]
            if visible(q) and onscreen(q, 200):
                p = bro_point(meta, who, 0, -S.WL)
                sp = math.dist(card_quad(q)[0], card_quad(q)[1]) / (S.CARD_R - S.CARD_L)
                splash(c, p, tp, t, max(0.25, min(1.6, sp)))
    if sh == "C1":
        tag(c, "SHALLOW, SUPERVISED SWIM AREA", W / 2, H - 330, seg(t, 0.5, 0.8) * (1 - seg(t, 1.8, 1.95)), "#8fe3ff", 40)
    elif sh == "C2":
        if t > S.T_POP["jax"] + 0.3:
            k = seg(t, S.T_POP["jax"] + 0.3, S.T_POP["jax"] + 0.45)
            c.save()
            c.translate(W / 2, H - 480)
            c.scale(back_out(k, 2.5) if k < 1 else 1, back_out(k, 2.5) if k < 1 else 1)
            tag(c, "FLOATING CHAIR MODE: ON", 0, 0, k, "#ffd23a", 56)
            c.restore()
    elif sh == "C3":
        tag(c, "CAN'T SINK!", W / 2, H - 420, seg(t, 6.0, 6.15), "#ff8a5c", 70)
    elif sh == "C7":          # the egg experiment
        tp, ts = scr(meta, "tank_top_plain"), scr(meta, "tank_top_salty")
        if not (tp and ts):
            return
        pxm = math.dist(tp, ts) / 0.3
        a = seg(t, 14.15, 14.4)
        tag(c, "NORMAL WATER", tp[0], tp[1] - 60, a, "#ffffff", 34)
        tag(c, "VERY SALTY WATER", ts[0], ts[1] - 60, a, "#8fe3ff", 34)
        # dissolved salt: drifting specks inside the salty tank
        sb, st_ = scr(meta, "tank_bot_salty"), scr(meta, "surf_salty")
        a2 = seg(t, 14.5, 14.9)
        if sb and st_ and a2 > 0:
            rng = np.random.default_rng(3)
            for i in range(70):
                fx, fy = rng.uniform(-0.8, 0.8), rng.uniform(0.05, 0.95)
                x = st_[0] + fx * K.TANK_R * pxm + 6 * math.sin(t * 2 + i)
                y = st_[1] + (sb[1] - st_[1]) * fy + 5 * math.cos(t * 1.7 + i * 1.3)
                tb.rrect(c, x - 5, y - 5, 10, 10, 2)
                c.set_source_rgba(1, 1, 1, 0.9 * a2)
                c.fill()
            tag(c, "+ LOTS OF DISSOLVED SALT", W / 2, H - 400, a2 * (1 - seg(t, 16.7, 16.9)), "#ffffff", 40)
        ep, es = scr(meta, "egg_plain"), scr(meta, "egg_salty")
        if t > S.T_SINK - 0.1 and ep and es:
            a3 = seg(t, S.T_SINK - 0.1, S.T_SINK + 0.1)
            tag(c, "SINKS", ep[0], H - 520, a3, "#ff5a3c", 46)
            tag(c, "FLOATS ✓", es[0], H - 520, a3, "#5cff7a", 46)
        if t > 15.4 and ep and es:       # "...denser than normal water" -> buoyancy arrows
            a4 = seg(t, 15.4, 15.7)
            arrow(c, ep[0], ep[1] + 110, ep[0], ep[1] + 40, rgb("#ffd23a"), 10, a4, 26)
            arrow(c, es[0], es[1] + 260, es[0], es[1] + 40, rgb("#ffd23a"), 18, a4, 44)
            tag(c, "DENSER WATER = MORE PUSH UP", W / 2, H - 400, seg(t, 16.85, 17.1), "#ffd23a", 44)
    elif sh == "C8":
        p = bro_point(meta, "jax", 0, -520)
        sparkles(c, p, t, seg(t, S.T_CROWN, S.T_CROWN + 0.2), 170)
    elif sh == "C10":
        tag(c, "SAFE · SHALLOW · SUPERVISED", W / 2, H - 330, seg(t, 22.7, 23.0), "#8fe3ff", 44)
        if S.T_SPIN[0] < t:
            p = bro_point(meta, "jax", 0, -520)
            sparkles(c, p, t, 1 - seg(t, S.T_SPIN[1] + 0.3, S.T_SPIN[1] + 0.6), 90)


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
            tb.speech_bubble(c, TEXT[k], W / 2, 600, 1, prog, size=size, maxw=640,
                             above=90)
            continue
        sx, sy = card_point(pts, 0, -600)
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
    for t0, amp in tuple((tp, 14) for tp in S.T_POP.values()) + ((S.T_CROWN, 10),):
        if t0 <= t < t0 + 0.25:            # impact shake
            k = 1 - (t - t0) / 0.25
            c.translate(amp * k * math.sin(t * 95), amp * 0.6 * k * math.cos(t * 77))
    c.set_source_surface(img, 0, 0)
    c.paint()
    c.restore()
    if not frozen:
        science(c, t, meta)
        bubbles(c, t, meta)
    F.flash(c, t, S.T_CROWN, 0.15, 0.4)
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=230,
                       until={"n1": 5.25, "n2": T_FREEZE}[k])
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
    fx = F.Sfx(n, seed=9)
    # open-air lake: soft wind + gentle lapping waves
    wind = fx.lp(fx.noise(n / SR), 300) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * t_))
    fx.put(0, wind, 0.06)
    lap = fx.lp(fx.noise(n / SR), 900) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.45 * t_) ** 2)
    fx.put(0, lap, 0.07)
    for t0, _ in S.SHOTS[1:]:
        fx.whoosh(t0 - 0.15, 0.35, 0.1)

    def slosh(t0, a=0.25):
        d = 0.35
        x = tt(d)
        fx.put(t0, fx.lp(fx.noise(d), 1200) * np.sin(np.pi * x / d) ** 2, a)

    for who, (y0, w0, w1) in S.WALK.items():   # wading steps
        k = 0
        tw = w0 + 0.6
        while tw < w1:
            slosh(tw, 0.12 if who == "jax" else 0.07)
            tw += 0.36
            k += 1
    for who, tp in S.T_POP.items():            # pop up: bloop + splash
        x = tt(0.25)
        fx.put(tp, np.sin(2 * np.pi * (180 + 900 * x) * x) * np.exp(-x * 10), 0.3)
        d = 0.6
        fx.put(tp + 0.03, (fx.noise(d) - fx.lp(fx.noise(d), 6)) * np.exp(-tt(d) * 6), 0.35)
        slosh(tp + 0.2, 0.3)
    for k in range(5):                          # Jax flailing
        slosh(5.4 + k * 0.3, 0.2)
    fx.bell(3.6, 1320, 0.06, 0.5)
    fx.bell(6.0, 990, 0.06, 0.5)
    # eggs: plop into each tank, glug for the sinking one, bob for the floater
    for dt in (0.0, 0.03):
        x = tt(0.18)
        fx.put(T_HIT + dt, np.sin(2 * np.pi * (700 - 400 * x / 0.18) * x) * np.exp(-x * 25), 0.3)
    for k in range(4):
        x = tt(0.1)
        fx.put(T_HIT + 0.2 + k * 0.17, np.sin(2 * np.pi * (300 + 150 * k) * x) * np.exp(-x * 30), 0.12)
    for tl in (14.15, 14.5, 15.0, 15.4, 16.85):
        fx.bell(tl, 1760, 0.04, 0.5)
    # crown: sparkle chime
    for k, f in enumerate((1568, 2093, 2637, 3136)):
        fx.bell(S.T_CROWN + k * 0.06, f, 0.1, 0.9)
    x = tt(0.7)                                  # the spin: whoosh-whoosh
    fx.put(S.T_SPIN[0], fx.lp(fx.noise(0.7), 1500) * np.abs(np.sin(2 * np.pi * 1.45 * x)), 0.25)
    fx.bell(S.T_SPIN[1] + 0.05, 2600, 0.15, 0.6)
    xs = tt(0.35)
    fx.put(T_FREEZE, fx.lp(fx.noise(0.35), 2) * np.sin(2 * np.pi * (14 * xs ** 0.5)) * np.exp(-xs * 4), 0.5)
    fx.logo(T_LOGO)
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = np.where(t_ < S.T_DROP, 0.13, 0.3)
    gain = np.where(t_ < 2.0, 0.2, gain)
    gain *= np.clip(t_ / 0.5, 0, 1) * np.clip((T_FREEZE + 0.05 - t_) / 0.08, 0, 1)
    out = voice + music * gain * F.duck_curve(voice) + fx.out
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
