"""TaleBros "The Ocean That Disappeared" (hybrid 2D bros / 3D coast): composites the flat vector bros (story.py)
into the Cycles frames (scene.py) and adds the shoreline diagram, the glint on the horizon, spray and wind when the
wave comes, shakes/flash, captions + bubbles, the cut to black, a short safety card and the logo. Mix: deep
narrator, surf that drains away, gulls, flopping fish, footsteps, a rumble that grows, heartbeat in the silence,
the wave's roar, "two faced" low underneath with its drop on "It was coming back."

python3 projects/tb12_ocean_gone/voices.py                       # once: voice lines
python3 projects/tb12_ocean_gone/scene.py --pct 50 --samples 14   # 3D frames -> output/tb12_frames/
python3 projects/tb12_ocean_gone/film.py                          # -> output/TaleBros_The_Ocean_That_Disappeared_9x16.mp4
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

FRAMES = os.environ.get("FRAMES_DIR", os.path.join(ROOT, "output", "tb12_frames"))
OUT = os.path.join(ROOT, "output", "TaleBros_The_Ocean_That_Disappeared_9x16.mp4")
FPS = 30
LAST = S.F_END
END = S.END

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"rex1": "LOOK! WE CAN WALK ON THE OCEAN!", "theo1": "Wait. This isn't normal.",
        "theo2": "GUYS! WE NEED TO GET TO HIGH GROUND!", "jax1": "I'm never going to the beach again.",
        "rex2": "You said that last time."}
LOUD = ("rex1", "theo2")
NARR = {"n1": ("One morning, the ocean disappeared... and everyone thought it was a miracle.", ("DISAPPEARED...", "MIRACLE.")),
        "n2": ("Theo remembered something he'd learned: when the sea suddenly pulls far away from shore, it can be a natural warning sign.",
               ("PULLS", "AWAY", "WARNING", "SIGN.")),
        "n3": ("Because the ocean hadn't disappeared.", ("HADN'T",))}
UNTIL = {"n1": 4.95, "n2": 19.5, "n3": 34.95}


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
    # flat bros pick up a little of the scene's mood (the light drops as the wave comes)
    dusk = 0.75 * seg(t, 26.0, 33.5)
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


def pt(meta, key):
    return scr(meta, key)


def dashed_line(c, a, b, col=(1, 1, 1), w=7, dash=(26, 18)):
    c.set_dash(list(dash))
    c.move_to(*a)
    c.line_to(*b)
    c.set_source_rgba(*INK, 0.8)
    c.set_line_width(w + 6)
    c.stroke_preserve()
    c.set_source_rgb(*col)
    c.set_line_width(w)
    c.stroke()
    c.set_dash([])


def tag(c, txt, x, y, k, size=44, fill=(1, 1, 1), box=None):
    if k <= 0:
        return
    s = max(0.01, back_out(min(1.0, k), 2.4))
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    if box:
        ext = tb.text_size(c, txt, size)
        tb.rrect(c, -ext[0] / 2 - 26, -size * 0.85, ext[0] + 52, size * 1.5, 18)
        tb.fs(c, box, 7)
    tb.outlined_text(c, txt, 0, 0, size, fill, INK, 11)
    c.restore()


def shoreline_diagram(c, t, meta):
    """W2: where the shore normally is vs where the water is now (it pulled back ~100 m)."""
    a, b = pt(meta, "shore_l"), pt(meta, "shore_r")
    wl, wr = pt(meta, "water_l"), pt(meta, "water_r")
    m0, m1 = pt(meta, "mid_shore"), pt(meta, "mid_water")
    k1 = seg(t, 16.0, 16.5)
    if a and b and k1 > 0:
        e = (a[0] + (b[0] - a[0]) * ease(k1), a[1] + (b[1] - a[1]) * ease(k1))
        dashed_line(c, a, e, (1, 1, 1))
        if k1 >= 1 and m0:
            tag(c, "NORMAL SHORELINE", max(260, min(W - 260, m0[0] + 230)), min(H - 330, m0[1] - 50), seg(t, 16.4, 16.65), 42)
    k2 = seg(t, 17.0, 17.6)
    if m0 and m1 and k2 > 0:
        e = (m0[0] + (m1[0] - m0[0]) * ease(k2), m0[1] + (m1[1] - m0[1]) * ease(k2))
        c.move_to(*m0)
        c.line_to(*e)
        c.set_source_rgba(*INK, 0.85)
        c.set_line_width(16)
        c.stroke()
        c.move_to(*m0)
        c.line_to(*e)
        c.set_source_rgb(*rgb("#ffd23a"))
        c.set_line_width(9)
        c.stroke()
        ang = math.atan2(e[1] - m0[1], e[0] - m0[0])
        c.save()
        c.translate(*e)
        c.rotate(ang)
        c.move_to(8, 0)
        c.line_to(-30, -22)
        c.line_to(-30, 22)
        c.close_path()
        tb.fs(c, rgb("#ffd23a"), 6)
        c.restore()
        if wl and wr and k2 >= 1:
            dashed_line(c, wl, wr, rgb("#7fd6ff"), 6, (14, 12))
    if m1:
        tag(c, "SEA PULLED BACK", W / 2, max(585, m1[1] - 70), seg(t, 17.5, 17.75), 46, rgb("#ffd23a"))
    ty = max(585, m1[1] - 70) + 120 if m1 else 700
    tag(c, "! NATURAL WARNING SIGN", W / 2, ty, seg(t, 18.1, 18.35), 52, (1, 1, 1), rgb("#d8322a"))


def horizon_glint(c, t, meta, a=1.0):
    """A thin bright line shimmering along the far wave crest (it is still tiny)."""
    ps = [pt(meta, f"crest{i}") for i in range(17)]
    ps = [p for p in ps if p]
    if len(ps) < 2:
        return
    ps.sort()
    for w_, al in ((22, 0.18), (9, 0.45), (3.5, 0.95)):
        c.move_to(*ps[0])
        for p in ps[1:]:
            c.line_to(*p)
        c.set_source_rgba(1, 1, 1, al * a * (0.75 + 0.25 * math.sin(t * 23)))
        c.set_line_width(w_)
        c.stroke()


def spray(c, t, meta, n=90, a=0.6, up=420):
    """Mist puffs streaming off the crest."""
    ps = [pt(meta, f"crest{i}") for i in range(17)]
    ps = [p for p in ps if p and -400 < p[0] < W + 400]
    if not ps:
        return
    for i in range(n):
        p = ps[i % len(ps)]
        ph = (t * 0.7 + rnd(i)) % 1.0
        x = p[0] + (rnd(i, 1) - 0.5) * 260 + 160 * ph
        y = p[1] - up * ph * (0.4 + 0.6 * rnd(i, 2))
        r = (40 + 90 * rnd(i, 3)) * (0.4 + ph)
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, 0.93, 0.96, 0.98, a * math.sin(math.pi * ph))
        g.add_color_stop_rgba(1, 0.93, 0.96, 0.98, 0)
        c.set_source(g)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.fill()


def wind(c, t, n=40, a=0.35):
    for i in range(n):
        ph = (t * (1.2 + rnd(i)) + rnd(i, 1)) % 1.0
        y = rnd(i, 2) * H
        x = W * (1.2 - 1.6 * ph)
        L = 120 + 200 * rnd(i, 3)
        c.move_to(x, y)
        c.line_to(x + L, y - 20)
        c.set_source_rgba(1, 1, 1, a * math.sin(math.pi * ph))
        c.set_line_width(2 + 2 * rnd(i, 4))
        c.stroke()


def droplets(c, t, n=60, a=0.6):
    for i in range(n):
        ph = (t * 1.4 + rnd(i)) % 1.0
        x = rnd(i, 1) * W
        y = -60 + ph * (H + 120)
        c.move_to(x, y)
        c.line_to(x - 6, y + 40 + 40 * rnd(i, 2))
        c.set_source_rgba(0.85, 0.92, 1.0, a * (1 - ph))
        c.set_line_width(2.5)
        c.stroke()


def alarm(c, t, t0, t1):
    if t0 <= t < t1:
        k = 0.5 + 0.5 * math.sin((t - t0) * 9)
        g = cairo.RadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.75)
        g.add_color_stop_rgba(0, 1, 0.1, 0.05, 0)
        g.add_color_stop_rgba(1, 1, 0.1, 0.05, 0.22 * k * min(1, (t - t0) * 3, (t1 - t) * 3))
        c.set_source(g)
        c.paint()


def overlays(c, t, meta):
    sh = S.shot_at(t)
    if sh == "W2":
        shoreline_diagram(c, t, meta)
    if sh in ("W3a",):
        horizon_glint(c, t, meta, seg(t, 19.8, 20.3))
    if sh in ("R1", "R2"):
        horizon_glint(c, t, meta, 0.8)
    if sh in ("R3", "P1"):
        spray(c, t, meta, 40 if sh == "R3" else 80, 0.45, 160 if sh == "R3" else 380)
    if sh == "P2":
        spray(c, t, meta, 120, 0.7, 700)
        wind(c, t, 50, 0.4)
        droplets(c, t, int(40 + 80 * seg(t, 35.5, S.T_HIT)), 0.55)
    if sh == "P3":
        spray(c, t, meta, 90, 0.55 * (1 - 0.6 * seg(t, 37.6, 38.7)), 500)
        wind(c, t, 30, 0.25)
    if sh in ("D1", "D2", "D3", "W1"):
        motes(c, t, 25, (1.0, 0.97, 0.85), 0.25)
    alarm(c, t, 22.25, 27.8)


def bubbles(c, t, meta):
    for k, who in S.SPEAKER.items():
        t0, d = S.START[k], V.dur[k]
        if not (t0 - 0.05 <= t < t0 + d + 0.35):
            continue
        pts = meta["cards"][who]
        prog = (t - t0 + 0.05) / 0.22
        size = 66 if k in LOUD else 54
        if not visible(pts) or not onscreen(pts, -60):
            tb.speech_bubble(c, TEXT[k], W / 2, 640, 1, prog, size=size, maxw=660, above=90)
            continue
        sx, sy = card_point(pts, 0, -600)
        sx = max(250, min(W - 250, sx))
        sy = max(560, min(H - 380, sy))
        tb.speech_bubble(c, TEXT[k], sx, sy, 1 if sx < W / 2 else -1, prog, size=size, maxw=660, above=90)


def big_line(c, t):
    """'It was coming back.' slammed in over the wave (the drop)."""
    t0 = S.START["n4"]
    if not (t0 - 0.05 <= t < 36.85):
        return
    words = [("IT WAS", t0, 96, (1, 1, 1), 300), ("COMING BACK.", t0 + 0.4, 136, rgb("#ffd23a"), 440)]
    for w, st, size, col, y in words:
        if t < st:
            continue
        s = max(0.01, back_out(seg(t, st, st + 0.2), 2.8))
        a = 1 - seg(t, 36.55, 36.85)
        c.save()
        c.translate(W / 2, y)
        c.scale(s, s)
        c.push_group()
        tb.outlined_text(c, w, 0, 0, size, col, INK, 18)
        c.pop_group_to_source()
        c.paint_with_alpha(a)
        c.restore()


def safety_card(c, t):
    k = ease(seg(t, S.T_CARD, S.T_CARD + 0.35))
    out = 1 - seg(t, S.T_LOGO - 0.3, S.T_LOGO)
    c.push_group()
    tb.outlined_text(c, "IF THE SEA SUDDENLY", W / 2, 700, 70, (1, 1, 1), INK, 12)
    tb.outlined_text(c, "PULLS BACK:", W / 2, 790, 70, (1, 1, 1), INK, 12)
    if t > S.T_CARD + 0.5:
        s = max(0.01, back_out(seg(t, S.T_CARD + 0.5, S.T_CARD + 0.75), 2.5))
        c.save()
        c.translate(W / 2, 950)
        c.scale(s, s)
        tb.outlined_text(c, "GET TO HIGH GROUND.", 0, 0, 92, rgb("#ffd23a"), INK, 15)
        tb.outlined_text(c, "NOW.", 0, 115, 92, rgb("#ffd23a"), INK, 15)
        c.restore()
    if t > S.T_CARD + 1.1:
        tb.outlined_text(c, "Follow official tsunami warnings.", W / 2, 1230, 50, (0.85, 0.88, 0.92), INK, 9)
    c.pop_group_to_source()
    c.paint_with_alpha(k * out)


# ------------------------------------------------------------------ frame
SHAKES = [(S.T_DROP, 1.85, 14), (S.T_HIT - 0.4, 0.6, 30), (S.T_HIT, 1.6, 12)]


def shake_at(t):
    amp = 0.0
    for t0, d, a in SHAKES:
        if t0 <= t < t0 + d:
            amp = max(amp, a * (1 - 0.6 * (t - t0) / d))
    return amp * math.sin(t * 83), amp * 0.7 * math.cos(t * 71)


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    if t >= S.T_BLACK:                                # cut to black, the safety card, then the logo
        c.set_source_rgb(0, 0, 0)
        c.paint()
        if S.T_CARD <= t < S.T_LOGO:
            safety_card(c, t)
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
    F.flash(c, t, S.T_DROP, 0.25, 0.65, (0.85, 0.95, 1.0))
    F.flash(c, t, S.T_HIT, 0.3, 0.8, (1.0, 1.0, 1.0))
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=200, size=66, until=UNTIL[k])
    big_line(c, t)
    F.vignette(c, 0.4 + 0.18 * seg(t, 26.0, 33.5))
    if t > S.T_BLACK - 0.12:
        c.set_source_rgba(0, 0, 0, seg(t, S.T_BLACK - 0.12, S.T_BLACK))
        c.paint()
    return surf


# ------------------------------------------------------------------ sound
def mix():
    n = int((END + 0.3) * SR)
    t_ = np.arange(n) / SR
    voice = V.track(n)
    fx = F.Sfx(n, seed=12)

    def env(points):
        ts, gs = zip(*points)
        return np.interp(t_, ts, gs).astype(np.float32)

    B = S.T_BLACK
    # surf: full waves at first, drains away with a long sucking hiss, then only a faint far sea
    surf = fx.lp(fx.noise(n / SR), 60) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.16 * t_) ** 2)
    fx.out += (surf * env([(0, 0.45), (0.6, 0.5), (4.4, 0.08), (19.0, 0.06), (B, 0.06), (B + 0.05, 0)]) * 1.5).astype(np.float32)
    drain = fx.lp(fx.noise(n / SR), 18) - fx.lp(fx.noise(n / SR), 260)
    fx.out += (drain * env([(0, 0), (0.6, 0), (1.2, 0.35), (3.8, 0.3), (4.8, 0.0)])).astype(np.float32)
    for k in range(9):                                   # gurgles as the water runs off
        x = tt(0.18)
        f = 300 + 500 * x / 0.18 + 120 * k
        fx.put(1.0 + 0.38 * k, np.sin(2 * np.pi * f * x) * np.exp(-x * 18), 0.05)
    for tg in (0.5, 2.2, 5.4, 7.9, 13.0, 15.0):
        x = tt(0.45)
        fx.put(tg, np.sin(2 * np.pi * (1500 + 900 * np.sin(np.pi * x / 0.45)) * x) * np.sin(np.pi * x / 0.45) ** 2, 0.035)
    wind = fx.lp(fx.noise(n / SR), 300) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t_))
    fx.out += (wind * env([(0, 0.04), (26.0, 0.05), (33.5, 0.14), (S.T_SILENCE, 0.14), (S.T_SILENCE + 0.1, 0.0),
                           (S.T_DROP, 0.0), (S.T_DROP + 0.05, 0.2), (B, 0.1), (B + 0.05, 0)])).astype(np.float32)
    # fish flops, wet steps on the seabed
    for k in range(14):
        tf = 5.5 + 0.61 * k + 0.2 * math.sin(k * 3)
        if tf < 16:
            x = tt(0.08)
            fx.put(tf, fx.lp(fx.noise(0.08), 8) * np.exp(-x * 40), 0.06)

    def steps(t0, t1, rate, a=0.08):
        tk = t0
        while tk < t1:
            x = tt(0.06)
            fx.put(tk, (fx.noise(0.06) - fx.lp(fx.noise(0.06), 150)) * np.exp(-x * 55), a)
            tk += rate
    steps(6.8, 10.1, 0.15, 0.06)
    steps(12.4, 13.6, 0.32, 0.05)
    steps(24.8, 27.8, 0.14, 0.09)
    steps(27.8, 32.0, 0.15, 0.08)
    for t0, _ in S.SHOTS[1:-1]:
        fx.whoosh(t0 - 0.18, 0.35, 0.1)
    fx.bell(19.9, 1320, 0.035, 1.2)                        # the glint on the horizon
    # the rumble that grows from the horizon
    rum = fx.lp(fx.noise(n / SR), 200) + 0.5 * np.sin(2 * np.pi * 31 * t_)
    fx.out += (rum * env([(0, 0), (19.0, 0), (22.0, 0.06), (27.8, 0.12), (32.0, 0.22), (S.T_SILENCE, 0.3), (S.T_SILENCE + 0.1, 0.0),
                          (S.T_DROP, 0.0), (S.T_DROP + 0.05, 0.4), (38.7, 0.3), (B, 0.15), (B + 0.05, 0)])).astype(np.float32)
    roar = fx.lp(fx.noise(n / SR), 40) - fx.lp(fx.noise(n / SR), 600)
    fx.out += (roar * env([(0, 0), (31.0, 0), (33.0, 0.25), (S.T_SILENCE, 0.3), (S.T_SILENCE + 0.1, 0.0), (S.T_DROP, 0.0),
                           (S.T_DROP + 0.05, 0.45), (S.T_HIT, 0.6), (38.7, 0.35), (B, 0.18), (B + 0.05, 0)])).astype(np.float32)
    for k in range(2):                                     # heartbeat in the silence
        b = S.T_SILENCE + 0.1 + k * 0.5
        fx.thud(b, 0.5)
        fx.thud(b + 0.2, 0.32)
    fx.boom(S.T_DROP, 0.8, 46)
    fx.boom(S.T_HIT, 0.9, 40)
    fx.put(S.T_HIT, fx.lp(fx.noise(2.0), 6) * np.exp(-tt(2.0) * 1.8), 0.5)          # the crash
    for k in range(6):                                     # debris cracks
        fx.put(S.T_HIT + 0.15 + 0.23 * k, (fx.noise(0.05) - fx.lp(fx.noise(0.05), 100)) * np.exp(-tt(0.05) * 70), 0.12)
    fx.logo(S.T_LOGO)

    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = env([(0, 0.0), (4.6, 0.0), (6.0, 0.12), (S.T_SILENCE - 0.15, 0.15), (S.T_SILENCE, 0.0), (S.T_DROP - 0.01, 0.0),
                (S.T_DROP, 0.3), (B - 0.05, 0.3), (B, 0.0)])
    pad = (np.sin(2 * np.pi * 55 * t_) + 0.5 * np.sin(2 * np.pi * 82.4 * t_)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.25 * t_))
    fx.out += (pad * env([(0, 0.0), (0.3, 0.04), (4.6, 0.04), (6.5, 0.0), (19.0, 0.0), (20.0, 0.03), (S.T_SILENCE, 0.05), (S.T_SILENCE + 0.1, 0)])).astype(np.float32)
    fx.boom(0.05, 0.5, 45)
    out = voice * 1.05 + music * gain * F.duck_curve(voice, 0.55) + fx.out * F.duck_curve(voice, 0.3)
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
