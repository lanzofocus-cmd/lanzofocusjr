"""TaleBros "The Island That Moved" (hybrid 2D bros / 3D island world): composites the flat vector bros
(story.py) into the Cycles frames (scene.py) and adds the hook map, sea spray, jungle motes, glyph sparks, dust
when the tower rises, water pouring off the creature, shakes/flashes, captions + bubbles, the cut to black and
the logo. Mix: deep narrator, ocean/jungle ambience, motor, creaks, countdown ticks, rumble, heartbeat in the
silence, creature roar, "two faced" low underneath with its drop on the eye opening.

python3 projects/tb11_island_moved/voices.py                       # once: voice lines
python3 projects/tb11_island_moved/scene.py --pct 50 --samples 14   # 3D frames -> output/tb11_frames/
python3 projects/tb11_island_moved/film.py                          # -> output/TaleBros_06_The_Island_That_Moved_9x16.mp4
"""
import json, math, os, sys

import cairo
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import talebros as tb  # noqa: E402
import tbfilm as F  # noqa: E402
import story as S  # noqa: E402
from talebros import rgb, back_out, ease, INK  # noqa: E402
from tbfilm import W, H, SR, seg, tt  # noqa: E402

FRAMES = os.path.join(ROOT, "output", "tb11_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_06_The_Island_That_Moved_9x16.mp4")
FPS = 30
LAST = S.F_END
END = S.END

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"jax1": "LAND! FINALLY!", "jax2": "Guys... why is that tree looking at me?",
        "theo1": "We need to leave. Now.", "jax3": "I'M NOT STAYING FOR BREAKFAST!"}
LOUD = ("jax1", "jax3")
NARR = {"n1": ("Every morning, this island appeared in a different place. And nobody knew why.", ("DIFFERENT", "WHY.")),
        "n2": ("So Rex, Theo, and Jax decided to find it... before it disappeared again.", ("REX,", "THEO,", "JAX", "DISAPPEARED")),
        "n3": ("But when they arrived, they noticed something strange. The trees were moving... even though there was no wind.", ("STRANGE.", "MOVING...")),
        "n4": ("Theo discovered an ancient symbol carved into the ground. It wasn't a map. It was a countdown.", ("SYMBOL", "MAP.", "COUNTDOWN.")),
        "n5": ("Because the island wasn't moving across the ocean...", ("WASN'T",)),
        "n7": ("And suddenly, finding the island... wasn't their biggest problem.", ("BIGGEST", "PROBLEM."))}
UNTIL = {"n1": 4.5, "n2": 9.4, "n3": 16.8, "n4": 24.7, "n5": 32.4, "n7": S.T_BLACK}


# ------------------------------------------------------------------ compositing the 2D bros (as in #6-#10)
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


def composite(i, t):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    meta = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    proj = meta["cards"]
    for who in sorted(proj, key=lambda w: -(proj[w][0][2] + proj[w][1][2])):
        if not visible(proj[who]) or not onscreen(proj[who], 200):
            continue
        quad = card_quad(proj[who])
        span = max(math.dist(quad[0], quad[1]) / (S.CARD_R - S.CARD_L), math.dist(quad[0], quad[3]) / (S.CARD_B - S.CARD_T))
        if span < 0.02:
            continue
        scale = min(4.0, max(0.05, span * 1.15))
        spr = S.sprite(who, t, scale, meta["back"][who])
        sw, sh = spr.size
        src = [(0, sh), (sw, sh), (sw, 0), (0, 0)]
        layer.alpha_composite(spr.transform((W, H), Image.PERSPECTIVE, persp_coeffs(quad, src), Image.BICUBIC))
    ch = np.asarray(layer, dtype=np.float32) / 255.0
    ch[:, :, :3] *= ch[:, :, 3:4]
    rgb3 = a3[:, :, :3] * a3[:, :, 3:4]
    ca = ch[:, :, 3:4] * vis
    # flat bros pick up a little of the scene's mood (dusk tint in the second half)
    dusk = seg(t, 28.6, 32.4)
    if dusk > 0:
        tint = np.array([1 - 0.32 * dusk, 1 - 0.27 * dusk, 1 - 0.14 * dusk], np.float32)
        ch[:, :, :3] *= tint
    out = rgb3 * (1 - ca) + ch[:, :, :3] * vis
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB")
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=3))
    a = np.asarray(img.convert("RGBA"), dtype=np.uint8)[:, :, [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_ARGB32, W, H), a, meta


def scr(meta, key):
    p = meta["pts"].get(key)
    return (p[0] * W, p[1] * H) if p and p[2] > 0 else None


# ------------------------------------------------------------------ overlays
def rnd(i, k=0):
    return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0


def hook_map(c, t):
    """Sea chart sliding up: the island marked at three spots on three mornings."""
    if not (1.15 <= t < 4.55):
        return
    k_in = ease(seg(t, 1.15, 1.55))
    k_out = ease(seg(t, 4.2, 4.55))
    y0 = 1330 + 520 * (1 - k_in) + 560 * k_out
    c.save()
    c.translate(W / 2, y0)
    c.rotate(-0.03)
    tb.rrect(c, -430, -240, 860, 480, 22)
    tb.fs(c, rgb("#f0dcab"), 8)
    c.set_source_rgba(0.45, 0.33, 0.18, 0.25)
    c.set_line_width(2)
    for gx in range(-400, 401, 80):
        c.move_to(gx, -230)
        c.line_to(gx, 230)
    for gy in range(-200, 201, 80):
        c.move_to(-420, gy)
        c.line_to(420, gy)
    c.stroke()
    for wx, wy in ((-300, -150), (220, 160), (-120, 170), (330, -60)):    # little waves
        for d in (0, 22):
            c.arc(wx + d, wy, 10, math.pi, 2 * math.pi)
        c.set_source_rgba(0.3, 0.45, 0.6, 0.6)
        c.set_line_width(3)
        c.stroke()
    spots = [(-270, 90, "MON"), (20, -120, "TUE"), (280, 80, "WED")]
    shown = [seg(t, 1.7 + 0.75 * i, 1.85 + 0.75 * i) for i in range(3)]
    c.set_dash([10, 12])
    for i in range(2):
        if shown[i + 1] > 0:
            (x0, y0_, _), (x1, y1, _) = spots[i], spots[i + 1]
            u = shown[i + 1]
            c.move_to(x0, y0_)
            c.line_to(x0 + (x1 - x0) * u, y0_ + (y1 - y0_) * u)
    c.set_source_rgb(0.6, 0.2, 0.12)
    c.set_line_width(5)
    c.stroke()
    c.set_dash([])
    for i, (x, y, lbl) in enumerate(spots):
        if shown[i] <= 0:
            continue
        s = back_out(shown[i], 2.5)
        c.save()
        c.translate(x, y)
        c.scale(s, s)
        latest = i == 2 or shown[min(2, i + 1)] <= 0
        alpha = 1.0 if latest else 0.4
        tb.ellipse(c, 0, 0, 52, 30)
        c.set_source_rgba(0.85, 0.75, 0.5, alpha)
        c.fill_preserve()
        c.set_source_rgba(*INK, alpha)
        c.set_line_width(5)
        c.stroke()
        for px in (-18, 4, 22):                      # palm tufts
            tb.ellipse(c, px, -14, 14, 9)
            c.set_source_rgba(0.3, 0.6, 0.25, alpha)
            c.fill()
        if not latest:                               # crossed out: gone
            c.move_to(-40, -34)
            c.line_to(40, 30)
            c.move_to(40, -34)
            c.line_to(-40, 30)
            c.set_source_rgb(0.8, 0.12, 0.08)
            c.set_line_width(8)
            c.stroke()
        c.restore()
        tb.outlined_text(c, lbl, x, y + 70, 44, (1, 1, 1) if latest else (0.85, 0.85, 0.85), INK, 9)
    if t > 4.0:
        q = back_out(seg(t, 4.0, 4.15), 2.5)
        c.save()
        c.translate(300, -150)
        c.scale(q, q)
        tb.outlined_text(c, "?", 0, 0, 120, rgb("#ffd23a"), INK, 14)
        c.restore()
    c.restore()


def spray(c, t, meta):
    p = scr(meta, "bow")
    if not p:
        return
    for i in range(40):
        ph = (t * 1.6 + rnd(i)) % 1.0
        ang = -math.pi / 2 + (rnd(i, 1) - 0.5) * 2.2
        sp = 260 + 380 * rnd(i, 2)
        x = p[0] + math.cos(ang) * sp * ph
        y = p[1] + math.sin(ang) * sp * ph + 900 * ph * ph
        r = (3 + 7 * rnd(i, 3)) * (1 - ph)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgba(1, 1, 1, 0.75 * (1 - ph))
        c.fill()


def motes(c, t, n=50, col=(1.0, 0.95, 0.75), a=0.5):
    for i in range(n):
        x = (rnd(i) * W + 25 * math.sin(t * 0.7 + i)) % W
        y = (rnd(i, 1) * H - t * (10 + 18 * rnd(i, 2))) % H
        r = 2 + 4 * rnd(i, 3)
        tw = 0.5 + 0.5 * math.sin(t * 2 + i)
        g = cairo.RadialGradient(x, y, 0, x, y, r * 3)
        g.add_color_stop_rgba(0, *col, a * tw)
        g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g)
        c.arc(x, y, r * 3, 0, 2 * math.pi)
        c.fill()


def sparks(c, t, p, col, n=24, spread=320, rise=260):
    if not p:
        return
    for i in range(n):
        ph = (t * 0.6 + rnd(i)) % 1.0
        x = p[0] + (rnd(i, 1) - 0.5) * spread + 30 * math.sin(t * 3 + i)
        y = p[1] + (rnd(i, 2) - 0.5) * spread * 0.4 - rise * ph
        c.arc(x, y, 3 + 3 * rnd(i, 3), 0, 2 * math.pi)
        c.set_source_rgba(*col, 0.85 * math.sin(ph * math.pi))
        c.fill()


def dust(c, t, p, t0, scale=1.0, col=(0.62, 0.55, 0.45)):
    if not p or t < t0:
        return
    for i in range(30):
        born = t0 + 0.08 * (i % 15)
        if t < born:
            continue
        u = (t - born) / 2.6
        if u > 1:
            continue
        ang = math.pi + rnd(i) * math.pi
        dx = math.cos(ang) * (220 + 380 * rnd(i, 1)) * ease(min(1, u * 1.5))
        dy = -abs(math.sin(ang)) * 180 * u - 140 * u
        r = (60 + 120 * rnd(i, 2)) * (0.5 + u) * scale
        g = cairo.RadialGradient(p[0] + dx * scale, p[1] + dy * scale, 0, p[0] + dx * scale, p[1] + dy * scale, r)
        g.add_color_stop_rgba(0, *col, 0.45 * (1 - u))
        g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g)
        c.arc(p[0] + dx * scale, p[1] + dy * scale, r, 0, 2 * math.pi)
        c.fill()


def pebbles(c, t, t0, t1):
    if not (t0 <= t < t1):
        return
    for i in range(22):
        ph = (t * 0.9 + rnd(i)) % 1.0
        x = rnd(i, 1) * W
        y = -40 + ph * ph * (H + 80)
        s = 5 + 9 * rnd(i, 2)
        c.save()
        c.translate(x, y)
        c.rotate(t * 5 + i)
        c.rectangle(-s, -s * 0.7, 2 * s, 1.4 * s)
        c.set_source_rgba(0.25, 0.22, 0.18, 0.9)
        c.fill()
        c.restore()


def pour(c, t, p, n=60, width=520, a=0.7):
    """Water streaming off the creature's head (screen-space streaks)."""
    if not p:
        return
    for i in range(n):
        ph = (t * 1.3 + rnd(i)) % 1.0
        x = p[0] + (rnd(i, 1) - 0.5) * width
        y0 = p[1] - 160 + 120 * rnd(i, 2)
        y = y0 + ph * ph * 700
        L = 40 + 70 * rnd(i, 3)
        c.move_to(x, y)
        c.line_to(x + 2, y + L)
        c.set_source_rgba(0.85, 0.92, 1.0, a * (1 - ph))
        c.set_line_width(3 + 3 * rnd(i, 4))
        c.stroke()


def red_flash(c, t, t0, d=0.35):
    if t0 <= t < t0 + d:
        c.set_source_rgba(1, 0.15, 0.05, 0.35 * (1 - (t - t0) / d))
        c.paint()


def overlays(c, t, meta):
    sh = S.shot_at(t)
    if sh == "H1":
        hook_map(c, t)
    if sh in ("B1", "B3"):
        spray(c, t, meta)
    if sh in ("J2", "J3", "M1"):
        motes(c, t, 40, (1.0, 0.95, 0.7), 0.35)
    if sh in ("M1", "M2") and t > S.T_GLYPH_ON[0]:
        sparks(c, t, scr(meta, "ring"), (0.5, 1.0, 0.9) if t < S.T_RED else (1.0, 0.35, 0.2), 30,
               700 if sh == "M2" else 420, 300)
    if sh == "M3":
        dust(c, t, scr(meta, "tower_base"), S.T_RISE[0], 1.2)
        pebbles(c, t, S.T_RISE[0], S.T_RISE[1] + 0.4)
    if sh == "T2":
        if t > S.T_SURFACE[0] + 0.3:
            pour(c, t, scr(meta, "eye"), 70, 900, 0.65 * (1 - 0.6 * seg(t, 34.5, 35.3)))
        if t > S.T_DROP:
            p = scr(meta, "eye")
            if p:
                g = cairo.RadialGradient(p[0], p[1], 0, p[0], p[1], 420)
                g.add_color_stop_rgba(0, 1.0, 0.55, 0.1, 0.35 * (1 - seg(t, S.T_DROP, S.T_DROP + 1.0)) + 0.12)
                g.add_color_stop_rgba(1, 1.0, 0.55, 0.1, 0)
                c.set_source(g)
                c.paint()
    if sh in ("T3", "R1"):
        pebbles(c, t, 35.3, 39.7)
    if sh == "R2":
        p = scr(meta, "head")
        if p:
            pour(c, t, (p[0], p[1] + 40), 50, 300, 0.5)


def bubbles(c, t, meta):
    for k, who in S.SPEAKER.items():
        t0, d = S.START[k], V.dur[k]
        if not (t0 - 0.05 <= t < t0 + d + 0.35):
            continue
        pts = meta["cards"][who]
        prog = (t - t0 + 0.05) / 0.22
        size = 72 if k in LOUD else 54
        if not visible(pts) or not onscreen(pts, -60):
            tb.speech_bubble(c, TEXT[k], W / 2, 640, 1, prog, size=size, maxw=660, above=90)
            continue
        sx, sy = card_point(pts, 0, -600)
        sx = max(250, min(W - 250, sx))
        sy = max(520, min(H - 380, sy))
        if k == "jax2":          # keep the watcher tree's eyes clear
            sx, sy = sx - 40, sy - 300
        tb.speech_bubble(c, TEXT[k], sx, sy, 1 if sx < W / 2 else -1, prog, size=size, maxw=660, above=90)


def big_word(c, t):
    """'It was alive.' slammed in, centred, while the eye opens."""
    t0, d = S.START["n6"], V.dur["n6"]
    if not (t0 - 0.05 <= t < 35.2):
        return
    words = ["IT", "WAS", "ALIVE."]
    ws = [t0, t0 + 0.28, t0 + 0.55]
    y = 330
    for i, (w, st) in enumerate(zip(words, ws)):
        if t < st:
            continue
        size = 150 if w == "ALIVE." else 96
        s = max(0.01, back_out(seg(t, st, st + 0.2), 2.8))
        a = 1 - seg(t, 34.9, 35.2)
        c.save()
        c.translate(W / 2, y + (0 if i < 2 else 150))
        c.scale(s, s)
        col = rgb("#ffb12a") if w == "ALIVE." else (1, 1, 1)
        if i < 2:
            off = -110 if i == 0 else 120
            c.translate(off, 0)
        c.push_group()
        tb.outlined_text(c, w, 0, 0, size, col, INK, 18)
        c.pop_group_to_source()
        c.paint_with_alpha(a)
        c.restore()


# ------------------------------------------------------------------ frame
SHAKES = [(S.T_RED, 3.6, 10), (S.T_RISE[0], 2.8, 16), (31.4, 1.2, 8), (S.T_DROP, 0.6, 26), (35.3, 4.4, 9),
          (39.7, 3.8, 6)]


def shake_at(t):
    amp = 0.0
    for t0, d, a in SHAKES:
        if t0 <= t < t0 + d:
            amp = max(amp, a * (1 - 0.6 * (t - t0) / d))
    return amp * math.sin(t * 83), amp * 0.7 * math.cos(t * 71)


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    if t >= S.T_BLACK:                                # cut to black, then the logo
        c.set_source_rgb(0, 0, 0)
        c.paint()
        if t >= S.T_LOGO:
            k = (t - S.T_LOGO) / 0.35
            tb.ribbon(c, "TaleBros", W / 2, 900, rgb("#d8322a"), 132, k)
            if t > S.T_LOGO + 0.3:
                tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 1065, 58, rgb("#ffd23a"), INK, 12)
        return surf
    idx = min(LAST, int(round(t * FPS)))
    ti = idx / FPS
    img, _keep, meta = composite(idx, ti)
    c.save()
    dx, dy = shake_at(t)
    if dx or dy:
        c.translate(W / 2, H / 2)
        c.scale(1.03, 1.03)
        c.translate(-W / 2 + dx, -H / 2 + dy)
    c.set_source_surface(img, 0, 0)
    c.paint()
    c.restore()
    overlays(c, t, meta)
    bubbles(c, t, meta)
    red_flash(c, t, S.T_RED)
    F.flash(c, t, S.T_DROP, 0.25, 0.7, (1.0, 0.85, 0.6))
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=200, size=66, until=UNTIL[k])
    big_word(c, t)
    F.vignette(c, 0.42 + 0.15 * seg(t, 28.6, 32.4))
    if t > S.T_BLACK - 0.12:                          # quick fade into the cut
        c.set_source_rgba(0, 0, 0, seg(t, S.T_BLACK - 0.12, S.T_BLACK))
        c.paint()
    return surf


# ------------------------------------------------------------------ sound
def mix():
    n = int((END + 0.3) * SR)
    t_ = np.arange(n) / SR
    voice = V.track(n)
    fx = F.Sfx(n, seed=11)

    def env(points):
        """piecewise-linear gain curve over time: [(t, g), ...]"""
        ts, gs = zip(*points)
        return np.interp(t_, ts, gs).astype(np.float32)

    def bandnoise(lo_k, hi_k):
        x = fx.noise(n / SR)
        return fx.lp(x, lo_k) - fx.lp(x, hi_k)

    # ocean: low surf with slow swells; louder at sea, soft in the jungle, roaring when the creature rises
    surf = fx.lp(fx.noise(n / SR), 60) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.13 * t_) ** 2)
    sea = env([(0, 0.25), (4.5, 0.32), (10.8, 0.3), (13.2, 0.06), (28.6, 0.1), (31.4, 0.3), (35.3, 0.22), (39.7, 0.4), (S.T_BLACK, 0.4), (S.T_BLACK + 0.05, 0)])
    fx.out += (surf * sea * 1.6).astype(np.float32)
    wind = fx.lp(fx.noise(n / SR), 300) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t_))
    fx.out += (wind * env([(0, 0.05), (10.8, 0.06), (13.2, 0.0), (28.6, 0.0), (29.0, 0.08), (S.T_BLACK, 0.08), (S.T_BLACK + 0.05, 0)])).astype(np.float32)
    # gulls (hook + boat)
    for tg in (0.9, 2.6, 5.8, 8.1):
        x = tt(0.45)
        fx.put(tg, np.sin(2 * np.pi * (1500 + 900 * np.sin(np.pi * x / 0.45)) * x) * np.sin(np.pi * x / 0.45) ** 2, 0.035)
    # boat motor + hull slaps
    d = 10.8 - 4.5
    xm = tt(d)
    motor = (np.sign(np.sin(2 * np.pi * 62 * xm)) * 0.5 + np.sin(2 * np.pi * 124 * xm)) * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * xm))
    fx.put(4.5, fx.lp(motor.astype(np.float32), 12) * np.clip(xm / 0.2, 0, 1) * np.clip((d - xm) / 0.6, 0, 1), 0.07)
    for k in range(8):
        fx.thud(4.9 + k * 0.78, 0.18)
        fx.put(4.95 + k * 0.78, fx.lp(fx.noise(0.3), 6) * np.exp(-tt(0.3) * 10), 0.12)
    for t0, _ in S.SHOTS[1:-1]:
        fx.whoosh(t0 - 0.18, 0.35, 0.12)
    # beach + jungle
    for k in range(7):
        x = tt(0.07)
        fx.put(11.3 + k * 0.28, (fx.noise(0.07) - fx.lp(fx.noise(0.07), 300)) * np.exp(-x * 50), 0.07)
    fx.put(11.0, fx.lp(fx.noise(0.5), 4) * np.exp(-tt(0.5) * 6), 0.2)              # splash: hop off the boat
    crick = np.sin(2 * np.pi * 4600 * t_) * (np.sin(2 * np.pi * 38 * t_) > 0.6) * (np.sin(2 * np.pi * 0.9 * t_) > 0)
    fx.out += (crick * env([(0, 0), (12.8, 0), (13.4, 0.012), (28.4, 0.012), (28.8, 0)])).astype(np.float32)
    for tb_ in (13.6, 15.0, 20.0, 23.0):
        for k in range(4):
            x = tt(0.09)
            fx.put(tb_ + k * 0.13, np.sin(2 * np.pi * (2600 + 900 * np.sin(x * 70)) * x) * np.sin(np.pi * x / 0.09), 0.03)
    for k in range(10):
        x = tt(0.06)
        fx.put(13.3 + k * 0.33, (fx.noise(0.06) - fx.lp(fx.noise(0.06), 200)) * np.exp(-x * 60), 0.05)

    def creak(t0, f0=95, d=1.1, a=0.18):
        x = tt(d)
        f = f0 + 30 * np.sin(2 * np.pi * 0.9 * x)
        sig = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (np.sin(2 * np.pi * 11 * x) > -0.2)
        fx.put(t0, fx.lp(sig.astype(np.float32), 8) * np.sin(np.pi * x / d), a)

    creak(S.T_TREES, 90, 1.4, 0.14)
    creak(S.T_TREES + 0.9, 70, 1.6, 0.14)
    creak(16.5, 110, 1.2, 0.1)
    creak(18.0, 80, 1.0, 0.12)
    # glyphs: soft chimes lighting up, then the ticking countdown
    for i in range(12):
        fx.bell(S.T_GLYPH_ON[0] + 0.11 * i, 880 * 2 ** (i / 24), 0.03, 0.6)
        tc = S.T_COUNT[0] + (S.T_COUNT[1] - S.T_COUNT[0]) * i / 12
        x = tt(0.05)
        fx.put(tc, np.sin(2 * np.pi * 1900 * x) * np.exp(-x * 80) + 0.4 * fx.noise(0.05) * np.exp(-x * 120), 0.14)
    hum = np.sin(2 * np.pi * 220 * tt(3.0)) * np.sin(np.pi * tt(3.0) / 3.0)
    fx.put(S.T_GLYPH_ON[0], hum * (0.7 + 0.3 * np.sin(2 * np.pi * 5 * tt(3.0))), 0.025)
    fx.boom(S.T_RED, 0.7, 55)
    # rumble + stone grinding while the tower rises
    rum = fx.lp(fx.noise(n / SR), 200) + 0.5 * np.sin(2 * np.pi * 34 * t_)
    fx.out += (rum * env([(0, 0), (S.T_RED, 0), (S.T_RED + 0.3, 0.25), (28.2, 0.2), (29.0, 0.06), (31.4, 0.08), (31.8, 0.0),
                          (S.T_DROP, 0.0), (S.T_DROP + 0.05, 0.3), (37.0, 0.2), (39.7, 0.16), (S.T_BLACK, 0.16), (S.T_BLACK + 0.05, 0)])).astype(np.float32)
    grind = bandnoise(6, 40) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t_))
    fx.out += (grind * env([(0, 0), (S.T_RISE[0], 0), (S.T_RISE[0] + 0.2, 0.18), (S.T_RISE[1], 0.14), (S.T_RISE[1] + 0.3, 0)])).astype(np.float32)
    fx.boom(S.T_RISE[1], 0.6, 48)
    # the pull-away: big whoosh, water rushing in the swirl
    fx.whoosh(28.55, 1.6, 0.3)
    rush = fx.lp(fx.noise(n / SR), 30)
    fx.out += (rush * env([(0, 0), (29.4, 0), (31.0, 0.18), (31.75, 0.2), (31.85, 0.0), (S.T_DROP, 0.0), (S.T_DROP + 0.05, 0.18), (S.T_BLACK, 0.16), (S.T_BLACK + 0.05, 0)])).astype(np.float32)
    # silence... heartbeat... the eye opens: roar + boom + water crash
    for k in range(3):
        b = 32.0 + k * 0.72
        fx.thud(b, 0.5)
        fx.thud(b + 0.2, 0.32)
    x = tt(2.6)
    f = 46 - 8 * x + 3 * np.sin(2 * np.pi * 3 * x)
    roar = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * x))
    roar = fx.lp(roar.astype(np.float32), 18) + 0.6 * fx.lp(fx.noise(2.6), 25)
    fx.put(S.T_DROP - 0.05, roar * np.clip(x / 0.25, 0, 1) * np.clip((2.6 - x) / 1.2, 0, 1), 0.4)
    fx.boom(S.T_DROP, 0.8, 50)
    fx.put(S.T_DROP + 0.05, fx.lp(fx.noise(1.4), 5) * np.exp(-tt(1.4) * 2.5), 0.3)
    # the sprint + the escape
    for k in range(14):
        x = tt(0.06)
        fx.put(37.25 + k * 0.17, (fx.noise(0.06) - fx.lp(fx.noise(0.06), 150)) * np.exp(-x * 55), 0.09)
    xm = tt(4.0)
    motor2 = np.sign(np.sin(2 * np.pi * (60 + 25 * np.clip(xm, 0, 1)) * xm)) * 0.5 + np.sin(2 * np.pi * 130 * xm)
    fx.put(39.75, fx.lp(motor2.astype(np.float32), 10) * np.clip(xm / 0.3, 0, 1) * np.clip((3.95 - xm) / 0.1, 0, 1), 0.08)
    x = tt(3.0)
    f = 40 - 6 * x
    roar2 = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    fx.put(40.6, fx.lp(roar2.astype(np.float32), 22) * np.sin(np.pi * x / 3.0), 0.22)
    fx.logo(S.T_LOGO)

    # music: "two faced", low under the voices; cut to silence before the reveal, drop on the eye
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = env([(0, 0.0), (6.5, 0.0), (8.0, 0.13), (S.T_SILENCE - 0.15, 0.15), (S.T_SILENCE, 0.0), (S.T_DROP - 0.01, 0.0),
                (S.T_DROP, 0.3), (S.T_BLACK - 0.05, 0.3), (S.T_BLACK, 0.0)])
    pad = (np.sin(2 * np.pi * 55 * t_) + 0.5 * np.sin(2 * np.pi * 82.4 * t_) + 0.3 * np.sin(2 * np.pi * 110 * t_)) \
        * (0.7 + 0.3 * np.sin(2 * np.pi * 0.25 * t_))
    pad_g = env([(0, 0.0), (0.3, 0.05), (6.5, 0.05), (8.5, 0.0)])
    fx.out += (pad * pad_g).astype(np.float32)
    fx.boom(0.05, 0.55, 45)
    out = voice * 1.05 + music * gain * F.duck_curve(voice, 0.55) + fx.out * F.duck_curve(voice, 0.3)
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
