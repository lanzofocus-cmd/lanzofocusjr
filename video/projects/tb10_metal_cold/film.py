"""TaleBros #10 "Why metal feels colder than wood" (hybrid 2D bros / 3D winter park): composites the flat vector
bros (story.py) into the Cycles frames (scene.py), adds cold breath puffs, the "same temperature" thermometers,
the macro heat-flow overlay (two big 2D hands on wood and metal), bubbles, captions, freeze-frame ending and the
mix ("two faced" low in the background, drop on "Jax did.").

python3 projects/tb10_metal_cold/voices.py                       # once: voice lines
python3 projects/tb10_metal_cold/scene.py --pct 50 --samples 16   # 3D frames -> output/tb10_frames/
python3 projects/tb10_metal_cold/film.py                          # -> output/TaleBros_10_Why_Metal_Feels_Colder_Than_Wood_9x16.mp4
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

FRAMES = os.path.join(ROOT, "output", "tb10_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_10_Why_Metal_Feels_Colder_Than_Wood_9x16.mp4")
FPS = 30
LAST = S.F_END
T_FREEZE = S.T_FREEZE
T_LOGO = T_FREEZE + 0.5
END = T_FREEZE + 1.7

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"rex1": "Normal.", "rex2": "WHY IS THIS ONE SO COLD?!", "jax1": "THE METAL IS CURSED!",
        "theo1": "They're the same temperature. Metal just transfers heat away from your skin much faster.",
        "jax2": "There. Problem solved."}
LOUD = ("rex2", "jax1")
NARR = {"n1": ("Rex touched two objects... and accused one of being frozen.", ("TWO", "FROZEN.")),
        "n2": ("The railing didn't need it. Jax did.", ("JAX", "DID."))}
MACRO = ("C6",)
import park as K  # noqa: E402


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


def puff(c, p, t0, t, s=1.0):
    """A cold-breath puff from a mouth point (drifts up and fades)."""
    u = (t - t0) / 0.9
    if p is None or not 0 <= u < 1:
        return
    for k in range(3):
        r = (14 + 26 * u + 6 * k) * s
        x = p[0] + (10 + 40 * u + 14 * k) * s
        y = p[1] - (20 * u + 10 * k) * s
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgba(1, 1, 1, 0.55 * (1 - u) * (1 - 0.25 * k))
        c.fill()


def card_scale(meta, who):
    q = card_quad(meta["cards"][who])
    return math.dist(q[0], q[1]) / (S.CARD_R - S.CARD_L)


def breath(c, t, meta):
    for who in S.WHO:
        pts = meta["cards"][who]
        if not (visible(pts) and onscreen(pts)):
            continue
        s = card_scale(meta, who)
        p = card_point(pts, 30, -368)
        times = []
        for k, sp in S.SPEAKER.items():
            if sp == who:
                times += [S.START[k] + 0.15 + 0.7 * i for i in range(int(V.dur[k] / 0.7) + 1)]
        if who == "jax" and t > 20.3:
            times += [20.3 + 0.45 * i for i in range(14)]
        for t0 in times:
            if t0 <= t < t0 + 0.9:
                puff(c, p, t0, t, min(1.1, s * 1.6))


def thermo(c, p, a, label="10°C"):
    if p is None or a <= 0:
        return
    x, y = p
    k = back_out(min(1, a), 2.5)
    c.save()
    c.translate(x, y - 40)
    c.scale(k, k)
    c.move_to(0, 0)
    c.line_to(0, -90)
    c.set_source_rgba(1, 1, 1, 0.9)
    c.set_line_width(5)
    c.stroke()
    tb.rrect(c, -20, -330, 40, 200, 20)
    tb.fs(c, (0.97, 0.97, 0.97), 6)
    c.arc(0, -125, 30, 0, 2 * math.pi)
    tb.fs(c, rgb("#e2412e"), 6)
    tb.rrect(c, -9, -260, 18, 140, 9)
    c.set_source_rgb(*rgb("#e2412e"))
    c.fill()
    tb.outlined_text(c, label, 0, -360, 64, rgb("#8fe3ff"), INK, 10)
    c.restore()


def big_hand(c, p, s, a, t, side):
    """Rex's 2D arm reaching down from the top of the frame onto a 3D contact point."""
    if p is None or a <= 0:
        return
    L = tb.LOOKS["rex"]
    x, y = p
    drop = (1 - back_out(min(1, a), 1.6)) * 500
    y -= drop
    top = (x + side * 160 * s, -50)
    c.save()
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    tb.limb(c, [top, (x + side * 40 * s, y - 120 * s), (x, y - 30 * s)], 95 * s, L["top"], 14 * s)
    c.set_source_rgb(1, 1, 1)
    c.set_line_width(14 * s)
    c.move_to(top[0] - 30 * s, top[1])
    c.line_to(x + side * 10 * s, y - 120 * s)
    c.stroke()
    tb.limb(c, [(x + side * 8 * s, y - 70 * s), (x + side * 4 * s, y - 52 * s)], 100 * s, L["top_sh"], 12 * s)
    tb.ellipse(c, x, y - 8 * s, 62 * s, 46 * s)
    tb.fs(c, tb.SKIN, 10 * s)
    for k in range(4):                     # fingers draped over the edge
        fx = x + (-42 + 28 * k) * s
        tb.rrect(c, fx - 12 * s, y - 4 * s, 24 * s, 48 * s, 12 * s)
        tb.fs(c, tb.SKIN, 8 * s)
    c.restore()


def heat_dots(c, src, targets, t, t0, speed, n, a):
    """Little glowing heat dots leaving the hand along the projected paths."""
    if src is None or a <= 0 or t < t0:
        return
    for j, tg in enumerate(targets):
        if tg is None:
            continue
        for i in range(n):
            u = ((t - t0) * speed + i / n) % 1.0
            x = src[0] + (tg[0] - src[0]) * u
            y = src[1] + (tg[1] - src[1]) * u
            r = 13 * (1 - 0.6 * u)
            c.arc(x, y, r + 6, 0, 2 * math.pi)
            c.set_source_rgba(1, 0.4, 0.1, 0.35 * a * (1 - u))
            c.fill()
            c.arc(x, y, r, 0, 2 * math.pi)
            c.set_source_rgba(1, 0.85, 0.35, a * (1 - u * 0.8))
            c.fill()


def snow(c, t, a):
    rng = np.random.default_rng(10)
    for i in range(60):
        x0, sp, ph = rng.uniform(0, W), rng.uniform(120, 260), rng.uniform(0, 1)
        y = ((t * sp / H + ph) % 1.0) * (H + 80) - 40
        x = x0 + 30 * math.sin(t * 1.5 + i)
        r = rng.uniform(5, 11)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.set_source_rgba(1, 1, 1, 0.85 * a)
        c.fill()


def frost_vignette(c, a):
    if a <= 0:
        return
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.32, W / 2, H / 2, H * 0.75)
    g.add_color_stop_rgba(0, 0.7, 0.9, 1.0, 0.0)
    g.add_color_stop_rgba(1, 0.75, 0.92, 1.0, 0.75 * a)
    c.set_source(g)
    c.paint()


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


def pop_tag(c, txt, x, y, t, t0, col, size, t1=None):
    if t < t0 or (t1 is not None and t > t1 + 0.2):
        return
    k = seg(t, t0, t0 + 0.15)
    a = k * (1 - (seg(t, t1, t1 + 0.2) if t1 else 0))
    c.save()
    c.translate(x, y)
    sc = max(0.01, back_out(k, 2.5) if k < 1 else 1)
    c.scale(sc, sc)
    tag(c, txt, 0, 0, a, col, size)
    c.restore()


def science(c, t, meta):
    sh = S.shot_at(t)
    breath(c, t, meta)
    if sh == "C3":
        pop_tag(c, "ICE COLD?!", W / 2, H - 430, t, S.T_COLD_REX + 0.05, "#8fe3ff", 70)
    elif sh == "C5":
        thermo(c, scr(meta, "bench_top"), seg(t, 10.75, 10.95))
        thermo(c, scr(meta, "rail_top"), seg(t, 11.0, 11.2))
        pop_tag(c, "SAME TEMPERATURE ✓", W / 2, H - 400, t, 11.45, "#5cff7a", 56)
    elif sh == "C6":
        pw, pm = scr(meta, "wood_c"), scr(meta, "metal_c")
        r0, r1 = scr(meta, "rail_0"), scr(meta, "rail_1")
        s = min(1.4, max(0.4, math.dist(r0, r1) / 0.45 / 900)) if (r0 and r1) else 0.8
        a = seg(t, 12.35, 12.6)
        big_hand(c, pw, s, a, t, -1)
        big_hand(c, pm, s, seg(t, 12.42, 12.67), t, 1)
        on = S.park_state(t)["hm_on"]
        heat_dots(c, pm, [scr(meta, f"rail_{k}") for k in (0, 2, 3, 4, 5)], t, S.T_HEAT + 0.1, 1.3, 4, on)
        heat_dots(c, pw, [scr(meta, f"wood_{k}") for k in (0, 3)], t, S.T_HEAT + 0.1, 0.18, 2, on)
        if pw and pm:
            pop_tag(c, "WOOD", pw[0], pw[1] - 330 * s, t, 12.75, "#ffb35c", 54)
            pop_tag(c, "METAL", pm[0] - 40, pm[1] + 170, t, 12.9, "#d8e6f0", 54)
            pop_tag(c, "HEAT LEAVES SLOWLY", W * 0.32, H - 470, t, 14.6, "#ffb35c", 40)
            pop_tag(c, "HEAT LEAVES FAST!", W * 0.68, H - 580, t, 13.25, "#ff5a3c", 44)
        pop_tag(c, "FAST HEAT LOSS = FEELS COLD", W / 2, H - 340, t, 15.3, "#ffd23a", 48)
    elif sh == "C7":
        sparkles(c, scr(meta, "scarf"), t, seg(t, 18.5, 18.7) * (1 - seg(t, 19.6, 19.9)), 110)
    elif sh == "C8":
        sparkles(c, scr(meta, "scarf"), t, 1.0, 120)
        pop_tag(c, "RAILING TEMP: STILL THE SAME", W / 2, H - 400, t, 20.65, "#8fe3ff", 44)
    elif sh == "C9":
        snow(c, t, seg(t, 21.75, 22.0))
        frost_vignette(c, seg(t, 21.75, 22.1))
        pop_tag(c, "BRRRRR!", W / 2 + 8 * math.sin(t * 50), H - 470, t, 21.9, "#8fe3ff", 90)
    elif sh == "C10":
        snow(c, t, 0.6)
        frost_vignette(c, 0.45)
        pop_tag(c, "METAL ISN'T COLDER — IT PULLS HEAT FASTER", W / 2, H - 330, t, 23.45, "#ffd23a", 34)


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
    for t0, amp in ((S.T_COLD_REX, 14), (S.T_COLD_JAX, 16), (S.T_DROP, 10)):
        if t0 <= t < t0 + 0.25:            # impact shake
            k = 1 - (t - t0) / 0.25
            c.translate(amp * k * math.sin(t * 95), amp * 0.6 * k * math.cos(t * 77))
    c.set_source_surface(img, 0, 0)
    c.paint()
    c.restore()
    if not frozen:
        science(c, t, meta)
        bubbles(c, t, meta)
    F.flash(c, t, S.T_DROP, 0.15, 0.4)
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=230,
                       until={"n1": 3.58, "n2": T_FREEZE}[k])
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
    # cold park morning: soft wind, distant city hum, a few birds
    wind = fx.lp(fx.noise(n / SR), 300) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t_))
    fx.put(0, wind, 0.07)
    fx.put(0, fx.lp(fx.noise(n / SR), 120), 0.05)
    for tb_ in (1.2, 6.4, 13.3, 19.1, 24.0):
        for k in range(3):
            x = tt(0.07)
            fx.put(tb_ + k * 0.11, np.sin(2 * np.pi * (3200 + 600 * np.sin(x * 90)) * x) * np.sin(np.pi * x / 0.07), 0.025)
    for t0, _ in S.SHOTS[1:]:
        fx.whoosh(t0 - 0.15, 0.35, 0.1)

    def step(t0, a=0.12):
        x = tt(0.06)
        fx.put(t0, (fx.noise(0.06) - fx.lp(fx.noise(0.06), 400)) * np.exp(-x * 60), a)

    for k in range(3):
        step(0.15 + k * 0.33)
    for k in range(3):
        step(7.3 + k * 0.3)

    def knock(t0, f=210, a=0.35):
        x = tt(0.12)
        fx.put(t0, np.sin(2 * np.pi * f * x) * np.exp(-x * 45) + 0.3 * fx.noise(0.12) * np.exp(-x * 80), a)

    def clang(t0, a=0.18):
        x = tt(1.0)
        fx.put(t0, sum(np.sin(2 * np.pi * f * x) * np.exp(-x * d) for f, d in ((1180, 3), (2650, 5), (3900, 8))), a)

    def ice(t0, a=0.3):
        d = 0.5
        x = tt(d)
        crack = (fx.noise(d) - fx.lp(fx.noise(d), 2000)) * np.exp(-x * 8) * (np.random.default_rng(int(t0 * 10)).random(len(x)) > 0.6)
        fx.put(t0, crack, a)
        fx.bell(t0 + 0.02, 2900, 0.07, 0.9)

    knock(S.T_BOTH, 200, 0.25)
    clang(S.T_BOTH + 0.03, 0.08)
    ice(S.T_FROST + 0.2, 0.25)
    for k in range(3):
        knock(S.T_PAT + 0.17 + k * 0.35, 190)
    clang(S.T_GRAB_REX + 0.1, 0.12)
    ice(S.T_COLD_REX, 0.35)
    clang(S.T_GRAB_JAX + 0.1, 0.12)
    ice(S.T_COLD_JAX, 0.4)
    for tl in (10.75, 11.0, 11.45, 12.75, 12.9, 13.25, 14.6, 15.3, 20.65, 23.45):
        fx.bell(tl, 1760, 0.04, 0.5)
    hum = np.sin(2 * np.pi * 110 * tt(3.9)) * np.sin(np.pi * tt(3.9) / 3.9) ** 2
    fx.put(S.T_HEAT, hum * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt(3.9))), 0.05)
    fx.whoosh(S.T_HEAT + 0.15, 0.6, 0.12)
    for k in range(5):                           # scarf swishes
        d = 0.25
        fx.put(S.T_WRAP[0] + k * 0.24, fx.lp(fx.noise(d), 2500) * np.sin(np.pi * tt(d) / d) ** 2, 0.12)
    fx.bell(18.55, 1568, 0.08, 0.7)
    fx.bell(18.62, 2093, 0.08, 0.7)
    for k in range(int((T_FREEZE - 21.85) / 0.06)):   # teeth chattering
        if (k // 6) % 2 == 0:
            knock(21.85 + k * 0.06, 1400, 0.07)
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
