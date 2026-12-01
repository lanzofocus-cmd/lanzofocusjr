"""TaleBros #4 (hybrid 2D characters / 3D world): composites the flat vector bros (chars2d.py) into the
Cycles frames of the 3D room (scene.py), then captions, the comedic freeze-frame ending and the sound mix.

python3 projects/tb04b_intro_hybrid/scene.py --pct 50 --samples 20   # ~1 h: 3D frames -> output/tb04h_frames/
python3 projects/tb04b_intro_hybrid/film.py                     # -> output/TaleBros_04_Intro_9x16.mp4

Each 3D frame has a holdout hole where a bro stands (so walls/props in front of him still cover him) plus a
json with his card's corners on screen; the bro is drawn as crisp vectors on that card and shown through the
hole. His shadow and floor reflection come from the 3D render itself.
"""
import json, math, os, sys

import cairo
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import talebros as tb  # noqa: E402
sys.path.insert(0, HERE)
import chars2d as C  # noqa: E402
import tbfilm as F  # noqa: E402
from talebros import rgb, back_out, INK  # noqa: E402
from tbfilm import W, H, SR, seg, tt  # noqa: E402

FRAMES = os.path.join(ROOT, "output", "tb04h_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_04_Intro_9x16.mp4")
FPS = 30
LAST = 358                 # last rendered 3D frame
T_FREEZE = (LAST + 1) / FPS
T_PRESS = 198 / FPS
T_ALARM = 201 / FPS
T_LOGO = T_FREEZE + 0.95
END = T_FREEZE + 1.75

V = F.Voices(HERE, {"n1": 0.3, "n2": 9.55}, {})
TEXT = {"n1": "These three should never be left alone.", "n2": "And that's why warnings exist."}
LABELS = {"rex": ("REX", "THE LEADER", "#d8322a"), "theo": ("THEO", "THE BRAIN", "#d9b98c"),
          "jax": ("JAX", "THE PROBLEM", "#f6bb22")}


def card_quad(pts):
    """Screen pixels of the card's bottom-left, bottom-right, top-right, top-left corners. The json holds three
    projected corners (u, v, depth); the fourth follows from the card being a rectangle in 3D."""
    (u0, v0, z0), (u1, v1, z1), (u2, v2, z2) = pts
    # card bottom edge is at CARD_B below the feet: corners in the json are at the feet line (y=0) and top (CARD_T)
    z3 = z1 + z2 - z0
    u3 = 0.5 + ((u1 - .5) * z1 + (u2 - .5) * z2 - (u0 - .5) * z0) / z3
    v3 = 0.5 + ((v1 - .5) * z1 + (v2 - .5) * z2 - (v0 - .5) * z0) / z3
    feet = [(u0, v0, z0), (u1, v1, z1)]
    top = [(u3, v3, z3), (u2, v2, z2)]
    # extend from the feet line down to the card bottom (CARD_B) along each vertical edge, in 3D
    k = C.CARD_B / -C.CARD_T
    out = []
    for (uf, vf, zf), (ut, vt, zt) in zip(feet, [top[1], top[0]]):
        zb = zf + (zf - zt) * k
        ub = 0.5 + ((uf - .5) * zf + ((uf - .5) * zf - (ut - .5) * zt) * k) / zb
        vb = 0.5 + ((vf - .5) * zf + ((vf - .5) * zf - (vt - .5) * zt) * k) / zb
        out.append((ub * W, vb * H))
    return [out[0], out[1], (u3 * W, v3 * H), (u2 * W, v2 * H)]


def persp_coeffs(dst, src):
    """PIL PERSPECTIVE coefficients mapping output (dst quad) pixels back to sprite (src) pixels."""
    A, bv = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); bv.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); bv.append(v)
    return np.linalg.solve(np.array(A, float), np.array(bv, float)).tolist()


def card_matrix(pts):
    """cairo matrix: card units (feet at 0,0) -> screen pixels (approximate, used for the label anchors)."""
    (x0, y0, _), (x1, y1, _), (x2, y2, _) = [(p[0] * W, p[1] * H, p[2]) for p in pts]
    wc = C.CARD_R - C.CARD_L
    xx, yx = (x1 - x0) / wc, (y1 - y0) / wc
    xy, yy = (x2 - x0) / C.CARD_T, (y2 - y0) / C.CARD_T
    return cairo.Matrix(xx, yx, xy, yy, x0 - xx * C.CARD_L, y0 - yx * C.CARD_L)


def anchors(proj):
    out = {}
    for who, pts in proj.items():
        x, y = card_matrix(pts).transform_point(0, -560)
        out[who] = (x / W, y / H)
    return out


def composite(i, t, freeze=0.0):
    """3D frame i with the 2D bros (posed at time t) shown through their holdout holes."""
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    proj = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for who in sorted(proj, key=lambda w: -proj[w][0][2]):  # far to near
        if min(p[2] for p in proj[who]) <= 0.05:
            continue
        quad = card_quad(proj[who])
        span = max(math.dist(quad[0], quad[1]) / (C.CARD_R - C.CARD_L), math.dist(quad[0], quad[3]) / (C.CARD_B - C.CARD_T))
        scale = min(4.0, max(0.3, span * 1.15))
        spr = C.sprite(who, t, scale)
        sw, sh = spr.size
        # sprite corners: bottom-left, bottom-right, top-right, top-left (card bottom = CARD_B)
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
        img = ImageEnhance.Color(img).enhance(1 + 0.5 * freeze)
        img = ImageEnhance.Contrast(img).enhance(1 + 0.15 * freeze)
    a = np.asarray(img.convert("RGBA"), dtype=np.uint8)[:, :, [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_ARGB32, W, H), a, proj


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    frozen = t >= T_FREEZE
    idx = LAST if frozen else min(LAST, int(round(t * FPS)))
    img, _keep, proj = composite(idx, idx / FPS, 1.0 if frozen else 0.0)
    ANCH = anchors(proj)
    c.save()
    if frozen:  # freeze-frame punch-in
        z = 1 + 0.07 * back_out(seg(t, T_FREEZE, T_FREEZE + 0.25), 2)
        c.translate(W / 2, H * 0.45)
        c.scale(z, z)
        c.translate(-W / 2, -H * 0.45)
    c.set_source_surface(img, 0, 0)
    c.paint()
    c.restore()
    F.narr_caption(c, TEXT["n1"], V.start["n1"], V.dur["n1"], t, hot=("NEVER", "ALONE"), until=3.0, y=230)
    F.narr_caption(c, TEXT["n2"], V.start["n2"], V.dur["n2"], t, hot=("WARNINGS",), until=T_FREEZE, y=230)
    if frozen:
        F.flash(c, t, T_FREEZE, 0.22, 0.9)
        # name tags pop in one by one
        for i, who in enumerate(("theo", "rex", "jax")):
            if who not in ANCH:
                continue
            t0 = T_FREEZE + 0.12 + i * 0.16
            if t < t0:
                continue
            ax, ay = ANCH[who]
            x = (ax - 0.5) * W * 1.07 + W / 2
            y = (ay - 0.45) * H * 1.07 + H * 0.45
            x = max(180, min(W - 180, x))
            if who == "rex":  # middle tag sits higher so it clears Theo's
                y -= 170
            k = seg(t, t0, t0 + 0.22)
            name, tag, col = LABELS[who]
            tb.ribbon(c, name, x, y - 70, rgb(col), 58, k)
            if t > t0 + 0.12:
                c.save()
                c.translate(x, y + 2)
                s = max(0.01, back_out(seg(t, t0 + 0.12, t0 + 0.32), 2.5))
                c.scale(s, s)
                tb.outlined_text(c, tag, 0, 0, 40, (1, 1, 1), INK, 10)
                c.restore()
        if t >= T_LOGO:
            k = (t - T_LOGO) / 0.3
            tb.ribbon(c, "TaleBros", W / 2, 1600, rgb("#d8322a"), 120, k)
            if t > T_LOGO + 0.2:
                tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 1745, 54, rgb("#ffd23a"), INK, 12)
    F.vignette(c, 0.35)
    return surf


def mix():
    n = int((END + 0.2) * SR)
    voice = V.track(n)
    fx = F.Sfx(n)
    t_ = np.arange(n) / SR
    # eerie room hum until the press
    x = tt(T_PRESS)
    hum = (np.sin(2 * np.pi * 55 * x) + 0.5 * np.sin(2 * np.pi * 110.5 * x)) * np.clip(x / 0.8, 0, 1)
    fx.put(0, hum, 0.06)
    fx.whoosh(0.0, 0.8, 0.3)
    # footsteps (Rex strides, Theo shuffles, Jax trots)
    for t0, t1, step, g in ((3.1, 5.4, 0.25, 0.5), (3.5, 5.6, 0.3, 0.3), (4.9, 6.2, 0.22, 0.4), (8.25, 9.0, 0.2, 0.35)):
        tk = t0
        while tk < t1:
            fx.put(tk, fx.lp(fx.noise(0.07), 30) * np.exp(-tt(0.07) * 60), g)
            tk += step
    fx.put(3.15, fx.lp(fx.noise(0.3), 3) * np.exp(-tt(0.3) * 8), 0.15)   # map unfolds
    fx.bell(4.15, 2637, 0.12, 0.7)                                        # *ting* - Jax spots the button
    fx.bell(4.23, 3136, 0.08, 0.6)
    for k_, t0 in enumerate((3.0, 4.6, 6.0, T_ALARM + 0.1, 9.0)):          # soft whooshes on the cuts
        fx.whoosh(t0 - 0.15, 0.35, 0.2)
    x = tt(0.06)
    fx.put(T_PRESS, np.sin(2 * np.pi * 1700 * x) * np.exp(-x * 100), 0.7)  # click
    fx.boom(T_ALARM, 0.9, 50)
    d = 9.2 - T_ALARM
    xs = tt(d)
    siren = np.sin(2 * np.pi * np.cumsum(700 + 260 * np.sign(np.sin(2 * np.pi * 1.4 * xs))) / SR)
    fx.put(T_ALARM + 0.1, siren * np.clip((d - xs) / 0.6, 0, 1), 0.06)
    rumble = fx.lp(fx.noise(d), 70) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * xs)) * np.clip((d - xs) / 0.6, 0, 1)
    fx.put(T_ALARM, rumble, 1.2)
    fx.put(9.6, fx.lp(fx.noise(0.25), 3) * np.exp(-tt(0.25) * 10), 0.2)  # map snaps shut
    # freeze: record scratch + pop for each tag + logo
    x = tt(0.35)
    scratch = fx.lp(fx.noise(0.35), 2) * np.sin(2 * np.pi * (14 * x ** 0.5)) * np.exp(-x * 4)
    fx.put(T_FREEZE, scratch, 0.6)
    for i in range(3):
        fx.pop(T_FREEZE + 0.12 + i * 0.16, 0.3)
    fx.logo(T_LOGO)
    # music: VYZEE (even episode) kicks in on its first beat at the press, cut by the record scratch
    music = F.song_at(os.path.join(ROOT, "assets", "music.m4a"), n, 4.41, T_PRESS)
    gain = np.where(t_ < T_PRESS, 0.12, 0.55)
    gain = gain * np.clip((T_FREEZE + 0.05 - t_) / 0.05, 0, 1)
    out = voice + music * gain * F.duck_curve(voice) + fx.out
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
