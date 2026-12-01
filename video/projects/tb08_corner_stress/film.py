"""TaleBros #8 "The corner that kept cracking" (hybrid 2D bros / 3D workshop): composites the flat vector bros
(story.py) into the Cycles frames (scene.py), adds the force arrows, crack hits, stress-hotspot rings, the
simulation labels + colour legend (sharp vs rounded corner), sandwich chomps, bubbles, captions, freeze-frame
ending and the mix ("two faced" low in the background, drop on Jax's first bite).

python3 projects/tb08_corner_stress/voices.py                       # once: voice lines
python3 projects/tb08_corner_stress/scene.py --pct 50 --samples 16   # 3D frames -> output/tb08_frames/
python3 projects/tb08_corner_stress/film.py                          # -> output/TaleBros_08_The_Corner_That_Kept_Cracking_9x16.mp4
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

FRAMES = os.path.join(ROOT, "output", "tb08_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_08_The_Corner_That_Kept_Cracking_9x16.mp4")
FPS = 30
LAST = S.F_END
T_FREEZE = S.T_FREEZE
T_LOGO = T_FREEZE + 0.5
END = T_FREEZE + 1.7

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"rex1": "WHY DOES IT KEEP BREAKING?!", "theo1": "The stress is concentrating right here.",
        "jax1": "So I need rounded corners?", "rex2": "That's not what he meant."}
LOUD = ("rex1",)
NARR = {"n1": ("The same force kept breaking this design... until Theo changed one tiny thing.",
               ("BREAKING", "TINY")),
        "n2": ("Sharp corners can concentrate stress.", ("SHARP", "STRESS.")),
        "n3": ("Rounded corners can help distribute it more evenly.", ("ROUNDED", "EVENLY."))}
MACRO = ("C1", "C5", "C6", "C7", "C8", "C9")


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
    ch[:, :, :3] *= 1 - 0.55 * S.shop_state(t)["dim"]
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


def legend(c, a):
    """Stress colour bar (LOW -> HIGH) on the right during the simulation."""
    if a <= 0:
        return
    c.push_group()
    x, y0, y1 = W - 110, 720, 1240
    g = cairo.LinearGradient(0, y1, 0, y0)
    for pos, col in ((0, "#0830ff"), (0.28, "#00d8e6"), (0.48, "#33ff40"), (0.66, "#ffeb1a"), (0.82, "#ff7305"),
                     (1, "#ff100a")):
        g.add_color_stop_rgb(pos, *rgb(col))
    tb.rrect(c, x - 22, y0, 44, y1 - y0, 20)
    c.set_source(g)
    c.fill_preserve()
    c.set_source_rgb(*INK)
    c.set_line_width(6)
    c.stroke()
    tb.outlined_text(c, "HIGH", x, y0 - 40, 40, rgb("#ff6a4a"), INK, 8)
    tb.outlined_text(c, "LOW", x, y1 + 46, 40, rgb("#6aa8ff"), INK, 8)
    tb.outlined_text(c, "STRESS", x, y1 + 100, 34, (1, 1, 1), INK, 8)
    c.pop_group_to_source()
    c.paint_with_alpha(min(1, a))


def science(c, t, meta):
    sh = S.shot_at(t)
    st = S.shop_state(t)
    if sh == "C1":            # the press comes down ... CRACK
        p = scr(meta, "pad")
        if p and t < S.T_RETRACT:
            force(c, p, seg(t, S.T_RAM0 + 0.15, S.T_RAM0 + 0.4) * (1 - seg(t, S.T_CRACK + 0.5, S.T_CRACK + 0.7)))
        k = scr(meta, "corner")
        if k and t >= S.T_CRACK:
            ring(c, k, t, a=1 - seg(t, 2.0, 2.4))
            tag(c, "CRACKED. AGAIN.", W / 2, H - 560, seg(t, S.T_CRACK + 0.15, S.T_CRACK + 0.3), "#ff5a3c", 72)
            tag(c, "TEST #7: FAIL", W / 2, H - 440, seg(t, S.T_CRACK + 0.45, S.T_CRACK + 0.6), "#ffffff", 46)
    elif sh == "C5":          # the hotspot at the sharp inner corner
        k = scr(meta, "corner")
        if k:
            ring(c, k, t, a=seg(t, 8.45, 8.7), r0=40)
            leader(c, (k[0] - 40, k[1] - 40), W / 2 - 60, 640, seg(t, 8.7, 8.95))
            tag(c, "SHARP CORNER", W / 2, 640, seg(t, 8.7, 8.95), "#ffffff", 60)
            tag(c, "STRESS HOTSPOT", W / 2, H - 520, seg(t, 9.1, 9.35), "#ff5a3c", 64)
    elif sh in ("C6", "C7", "C8"):
        legend(c, seg(t, 10.6, 11.0) * (sh != "C8"))
        if sh == "C6":
            force(c, scr(meta, "ht_sharp"), seg(t, S.T_LOAD_S - 0.1, S.T_LOAD_S + 0.2), "LOAD", 46, 220)
            h = scr(meta, "h_sharp")
            tag(c, "SHARP CORNER", W / 2, 520, seg(t, 10.4, 10.7), "#ffffff", 62)
            if h:
                a = seg(t, 11.7, 12.0)
                ring(c, h, t, a=a * 0.8, r0=26)
                leader(c, (h[0] - 30, h[1] + 30), 330, H - 560, a)
                tag(c, "STRESS PILES UP", 330, H - 560, a, "#ff5a3c", 52)
        elif sh == "C7":
            force(c, scr(meta, "ht_round"), seg(t, S.T_LOAD_R - 0.1, S.T_LOAD_R + 0.2), "SAME LOAD", 46, 220)
            h = scr(meta, "h_round")
            tag(c, "ROUNDED CORNER", W / 2, 520, seg(t, 12.95, 13.25), "#ffffff", 62)
            if h:
                a = seg(t, 14.6, 14.9)
                c.save()
                c.translate(*h)
                for k in range(5):           # spread-out arrows along the curve
                    ang = math.radians(160 + k * 22)
                    arrow(c, math.cos(ang) * 40, math.sin(ang) * 40, math.cos(ang) * 150, math.sin(ang) * 150,
                          rgb("#ffd23a"), 10, a, 26)
                c.restore()
                tag(c, "STRESS SPREADS OUT", W / 2, H - 520, seg(t, 14.9, 15.2), "#ffd23a", 56)
        else:                 # side by side, overloaded: the sharp one cracks, the rounded one holds
            hs, hr = scr(meta, "h_sharp"), scr(meta, "h_round")
            for kind, lab in (("sharp", "SHARP"), ("round", "ROUNDED")):
                force(c, scr(meta, "ht_" + kind), seg(t, S.T_OVER, S.T_OVER + 0.25), "", 38, 170)
                b = scr(meta, "hb_" + kind)
                if b:
                    done = t > S.T_HCRACK + (0.1 if kind == "sharp" else 0.35)
                    if not done:
                        tag(c, lab, b[0], b[1] + 110, seg(t, 16.05, 16.3), "#ffffff", 50)
                    elif kind == "sharp":
                        tag(c, "CRACKS", b[0], b[1] + 110, 1, "#ff5a3c", 56)
                    else:
                        tag(c, "HOLDS ✓", b[0], b[1] + 110, 1, "#5cff7a", 56)
            if hs and t > S.T_HCRACK:
                ring(c, hs, t, r0=24)
    elif sh == "C9":          # the rounded bracket in the real rig: same force, no crack
        p = scr(meta, "pad")
        if p:
            force(c, p, seg(t, S.T_TEST0 + 0.1, S.T_TEST0 + 0.3) * (1 - seg(t, 18.7, 18.85)), "SAME FORCE", 46, 200)
        tag(c, "ROUNDED CORNER", W / 2, 520, seg(t, 17.7, 17.95), "#ffffff", 58)
        tag(c, "NO CRACK ✓", W / 2, H - 520, seg(t, S.T_TEST_HOLD + 0.3, S.T_TEST_HOLD + 0.45), "#5cff7a", 76)
    elif sh == "C10":         # chomps
        for b in S.T_BITES:
            u = (t - b) / 0.45
            if 0 <= u < 1:
                m = hand(meta, "jax")
                if m is None:
                    continue
                rng = np.random.default_rng(int(b * 100))
                for i in range(14):
                    ang = rng.uniform(-0.3, math.pi + 0.3)
                    sp = rng.uniform(120, 320)
                    x = m[0] + math.cos(ang) * sp * u
                    y = m[1] - math.sin(ang) * sp * u * 0.6 + 900 * u * u
                    c.rectangle(x - 7, y - 7, 14, 14)
                    c.set_source_rgba(*rgb("#e2a95a"), 1 - u)
                    c.fill()
                k = S.T_BITES.index(b)
                x = m[0] + (-260, 260, -230, 240)[k]
                y = m[1] - (220, 160, 40, -40)[k]
                c.save()
                c.translate(x, y)
                c.rotate((-0.2, 0.2, -0.15, 0.15)[k])
                s = max(0.01, back_out(min(1, u * 4), 2.5))
                c.scale(s, s)
                tb.outlined_text(c, "CHOMP!", 0, 0, 74, rgb("#ffd23a"), INK, 12)
                c.restore()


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
    for t0, amp in ((S.T_CRACK, 26), (S.T_HCRACK, 14)) + tuple((b, 10) for b in S.T_BITES):
        if t0 <= t < t0 + 0.25:            # impact shake
            k = 1 - (t - t0) / 0.25
            c.translate(amp * k * math.sin(t * 95), amp * 0.6 * k * math.cos(t * 77))
    c.set_source_surface(img, 0, 0)
    c.paint()
    c.restore()
    if not frozen:
        science(c, t, meta)
        bubbles(c, t, meta)
    F.flash(c, t, S.T_CRACK, 0.18, 0.55)
    F.flash(c, t, S.T_HCRACK, 0.15, 0.35)
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=230,
                       until={"n1": 5.05, "n2": 12.75, "n3": 16.0}[k])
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
    fx = F.Sfx(n, seed=8)
    # workshop room tone: low ventilation rumble + fluorescent buzz
    fx.put(0, fx.lp(fx.noise(n / SR), 200), 0.14)
    buzz = np.sin(2 * np.pi * 120 * t_) * 0.6 + np.sin(2 * np.pi * 240 * t_) * 0.3
    fx.put(0, buzz, 0.012)
    for t0, _ in S.SHOTS[1:]:
        fx.whoosh(t0 - 0.15, 0.35, 0.1)

    def hydraulic(t0, d, up=False):
        x = tt(d)
        f = (180 + 140 * x / d) if not up else (320 - 140 * x / d)
        fx.put(t0, (np.sin(2 * np.pi * np.cumsum(np.full(len(x), 1.0)) * f / SR) * 0.6
                    + fx.lp(fx.noise(d), 20) * 0.6) * np.sin(np.pi * x / d) ** 0.5, 0.12)

    hydraulic(S.T_RAM0, S.T_CONTACT - S.T_RAM0)
    fx.thud(S.T_CONTACT, 0.35)
    d = S.T_CRACK - S.T_CONTACT                      # creak under load
    x = tt(d)
    fx.put(S.T_CONTACT, np.sin(2 * np.pi * (90 + 60 * x / d) * x) * fx.lp(np.abs(fx.noise(d)), 8) * 3, 0.25)
    fx.put(S.T_CRACK, (fx.noise(0.12) - fx.lp(fx.noise(0.12), 3)) * np.exp(-tt(0.12) * 35), 0.9)   # CRACK
    fx.boom(S.T_CRACK, 0.5, 55)
    for f in (2300, 3700, 5100):
        fx.bell(S.T_CRACK + 0.02, f, 0.08, 0.5)
    hydraulic(S.T_RETRACT, 0.4, True)
    for k in range(4):                               # Rex shaking the cracked bracket: rattles
        fx.bell(5.45 + k * 0.25, 2600 + 300 * (k % 2), 0.05, 0.12)
    for tl in (8.45, 8.7, 9.1):
        fx.bell(tl, 1320, 0.04, 0.5)
    # hologram: power-down of the room, rising power-up sweep, hum, power-down
    x = tt(0.6)
    fx.put(S.T_SIM0, np.sin(2 * np.pi * (120 * x + 900 * x * x)) * np.sin(np.pi * x / 0.6), 0.1)
    d = S.T_SIM1 - S.T_SIM0
    x = tt(d)
    hum = (np.sin(2 * np.pi * 220 * x) + 0.5 * np.sin(2 * np.pi * 331 * x)) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * x))
    fx.put(S.T_SIM0 + 0.3, hum[: int((d - 0.3) * SR)] * np.clip((d - 0.3 - x[: int((d - 0.3) * SR)]) / 0.3, 0, 1), 0.02)
    for tl in (10.4, 11.7, 12.95, 14.6, 14.9, 16.05):
        fx.bell(tl, 1760, 0.04, 0.5)
    for k, tl in enumerate((S.T_LOAD_S, S.T_LOAD_R, S.T_OVER)):   # load ramps: rising digital tone
        x = tt(1.0)
        fx.put(tl, np.sin(2 * np.pi * (400 + 500 * x) * x) * np.sin(np.pi * x), 0.03)
    x = tt(0.3)                                       # simulated crack: digital zap
    fx.put(S.T_HCRACK, np.sign(np.sin(2 * np.pi * (1800 - 1500 * x) * x)) * np.exp(-x * 9), 0.12)
    fx.bell(S.T_HCRACK + 0.4, 1568, 0.08, 0.6)        # "holds" chime
    fx.bell(S.T_HCRACK + 0.5, 2093, 0.08, 0.6)
    x = tt(0.5)
    fx.put(S.T_SIM1, np.sin(2 * np.pi * (900 * x - 700 * x * x)) * np.sin(np.pi * x / 0.5), 0.08)
    hydraulic(S.T_TEST0, S.T_TEST_HOLD - S.T_TEST0)
    fx.thud(S.T_TEST_HOLD, 0.35)
    fx.bell(S.T_TEST_HOLD + 0.35, 1568, 0.12, 0.8)
    fx.bell(S.T_TEST_HOLD + 0.47, 2093, 0.12, 0.9)
    hydraulic(18.75, 0.35, True)
    for b in S.T_BITES:                              # crunchy chomps
        cr = fx.noise(0.16) - fx.lp(fx.noise(0.16), 8)
        fx.put(b, cr * np.exp(-tt(0.16) * 18) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 38 * tt(0.16)))), 0.5)
        fx.thud(b, 0.15)
    for k in range(10):                              # chewing
        fx.put(21.75 + k * 0.28, fx.lp(fx.noise(0.08), 10) * np.exp(-tt(0.08) * 25), 0.18)
    xs = tt(0.35)
    fx.put(T_FREEZE, fx.lp(fx.noise(0.35), 2) * np.sin(2 * np.pi * (14 * xs ** 0.5)) * np.exp(-xs * 4), 0.5)
    fx.logo(T_LOGO)
    # music: "two faced", low in the background; drop on Jax's first bite
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = np.where(t_ < S.T_DROP, 0.13, 0.3)
    gain = np.where(t_ < 2.4, 0.2, gain)
    gain *= np.clip(t_ / 0.5, 0, 1) * np.clip((T_FREEZE + 0.05 - t_) / 0.08, 0, 1)
    out = voice + music * gain * F.duck_curve(voice) + fx.out
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
