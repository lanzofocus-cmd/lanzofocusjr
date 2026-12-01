"""TaleBros #6 "The bridge that wasn't there" (hybrid 2D bros / 3D landscape): composites the flat vector bros
(story.py) into the Cycles frames (scene.py), adds speech bubbles, narrator captions, skid dust, the labels of the
perspective reveal, the freeze-frame ending and the sound mix ("two faced" low in the background).

python3 projects/tb06_bridge_illusion/voices.py                       # once: voice lines
python3 projects/tb06_bridge_illusion/scene.py --pct 50 --samples 12   # 3D frames -> output/tb06_frames/
python3 projects/tb06_bridge_illusion/film.py                          # -> output/TaleBros_06_The_Bridge_That_Wasnt_There_9x16.mp4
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

FRAMES = os.path.join(ROOT, "output", "tb06_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_06_The_Bridge_That_Wasnt_There_9x16.mp4")
FPS = 30
LAST = S.F_END
T_FREEZE = S.T_FREEZE
T_LOGO = T_FREEZE + 0.5
END = T_FREEZE + 1.7

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"rex1": "SHORTCUT!", "theo0": "Guys... wait up!", "jax1": "BRO. THAT WAS AN OPTICAL ILLUSION?!",
        "theo1": "From certain angles, objects at different distances can look connected.",
        "theo2": "Step to the side, and the bridge falls apart.", "rex2": "Another shortcut!",
        "jax2": "I'm not moving until Theo checks it.", "theo3": "Hmm. It's real."}
LOUD = ("rex1", "jax1", "rex2")
NARR = {"n1": ("Rex found a bridge that appeared to lead straight into the sky.", ("BRIDGE", "SKY.")),
        "n2": ("Finally, someone learned.", ("LEARNED.",))}


# ------------------------------------------------------------------ compositing the 2D bros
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
    """Screen pixel of card point (ux, uy) (feet at 0,0) via the perspective mapping."""
    q = card_quad(pts)
    src = [(S.CARD_L, S.CARD_B), (S.CARD_R, S.CARD_B), (S.CARD_R, S.CARD_T), (S.CARD_L, S.CARD_T)]
    c = persp_coeffs(src, q)   # card -> screen
    d = c[6] * ux + c[7] * uy + 1
    return (c[0] * ux + c[1] * uy + c[2]) / d, (c[3] * ux + c[4] * uy + c[5]) / d


def visible(pts):
    return min(p[2] for p in pts) > 0.05


def composite(i, t, freeze=0.0):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    meta = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    proj = meta["cards"]
    for who in sorted(proj, key=lambda w: -proj[w][0][2]):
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


# ------------------------------------------------------------------ overlays
def bubbles(c, t, meta):
    for k, who in S.SPEAKER.items():
        t0, d = S.START[k], V.dur[k]
        if not (t0 - 0.05 <= t < t0 + d + 0.25):
            continue
        pts = meta["cards"][who]
        if S.shot_at(t) == "C8":            # the reveal: keep the labels clear, bubble at the bottom
            tb.speech_bubble(c, TEXT[k], W / 2, H - 150, 1, (t - t0 + 0.05) / 0.22, size=50, maxw=640, above=90)
            continue
        if meta["back"][who] or not visible(pts):   # off-screen speaker: top of frame
            sx, sy = W / 2, 560
        else:
            sx, sy = card_point(pts, 0, -560)
        sx = max(250, min(W - 250, sx))
        sy = max(520, min(H - 380, sy))
        tb.speech_bubble(c, TEXT[k], sx, sy, 1 if sx < W / 2 else -1, (t - t0 + 0.05) / 0.22,
                         size=70 if k in LOUD else 50, maxw=640, above=90)


def dust(c, t, meta):
    """Skid dust puffs at the feet when the bros stop at the crest, and Jax's dash."""
    for who in S.WHO:
        pts = meta["cards"][who]
        if not visible(pts):
            continue
        arr = S.T_ARRIVE[who]
        for t0, dur, n in ((arr, 0.7, 7), (S.T_ZOOM if who == "jax" else -9, 0.9, 9)):
            if not (t0 <= t < t0 + dur):
                continue
            fx, fy = card_point(pts, 0, 0)
            sc = math.dist(card_point(pts, -100, 0), card_point(pts, 100, 0)) / 200
            u = (t - t0) / dur
            rng = np.random.default_rng(hash(who) % 1000)
            for i in range(n):
                ang = rng.uniform(math.pi * 0.9, math.pi * 2.1)
                r = (40 + 160 * u) * rng.uniform(0.6, 1.2) * sc
                x, y = fx + math.cos(ang) * r, fy - abs(math.sin(ang)) * r * 0.45 - 10 * sc
                rad = (26 + 50 * u) * rng.uniform(0.7, 1.2) * sc
                c.arc(x, y, rad, 0, 2 * math.pi)
                c.set_source_rgba(0.86, 0.80, 0.68, 0.55 * (1 - u))
                c.fill()


def speed_lines(c, t, meta):
    if not (S.T_ZOOM <= t < S.T_FREEZE + 0.01):
        return
    pts = meta["cards"]["jax"]
    if not visible(pts):
        return
    x, y = card_point(pts, 0, -300)
    rng = np.random.default_rng(int(t * 30))
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(9):
        yy = y + rng.uniform(-260, 260)
        x0 = x + rng.uniform(60, 140)
        c.move_to(x0, yy)
        c.line_to(x0 + rng.uniform(160, 380), yy)
        c.set_source_rgba(1, 1, 1, 0.85)
        c.set_line_width(rng.uniform(5, 11))
        c.stroke()


def tag(c, txt, x, y, a, col="#ffd23a", size=46):
    c.push_group()
    w = tb.text_size(c, txt, size)[0] + 60
    tb.rrect(c, x - w / 2, y - 40, w, 80, 38)
    tb.fs(c, rgb("#1d1d24"), 5, rgb(col))
    tb.outlined_text(c, txt, x, y + 2, size, rgb(col), INK, 6)
    c.pop_group_to_source()
    c.paint_with_alpha(a)


def reveal_labels(c, t, meta):
    """Sideways reveal: name the near hill and the far mountain, with their real distances."""
    if S.shot_at(t) != "C8":
        return
    pts = meta["pts"]
    if t < S.T_SIDE0 + 0.1:   # the illusion again, from the original spot
        a = seg(t, 13.75, 14.0) * (1 - seg(t, S.T_SIDE0, S.T_SIDE0 + 0.2))
        if a > 0:
            tag(c, "FROM HERE: ONE ROAD", W / 2, 1440, a, "#ffffff", 50)
        return
    for key, txt, dy, t_on in (("crest", "THIS HILL: 25 m", 120, S.T_SIDE0 + 0.5), ("far", "THAT MOUNTAIN: 150 m", -150,
                                                                                  S.T_SIDE0 + 1.0)):
        p = pts[key]
        if p[2] <= 0:
            continue
        a = seg(t, t_on, t_on + 0.3)
        x = max(260, min(W - 260, p[0] * W))
        y = max(420, min(H - 420, p[1] * H + dy))
        tag(c, txt, x, y, a)
    gap = seg(t, 16.9, 17.2)
    v = pts["valley"]
    if gap > 0 and v[2] > 0:
        tag(c, "BIG GAP", max(260, min(W - 260, v[0] * W)), max(500, min(H - 500, v[1] * H)), gap, "#7ff0ff", 50)
    e = pts["eye"]
    if e[2] > 0 and t > S.T_SIDE0 + 0.4:
        x, y = e[0] * W, e[1] * H
        if -100 < x < W + 100:
            a = seg(t, S.T_SIDE0 + 0.4, S.T_SIDE0 + 0.7)
            c.push_group()
            c.save()
            c.translate(x, y)
            c.scale(1, 0.55)
            c.arc(0, 0, 46, 0, 2 * math.pi)
            c.restore()
            tb.fs(c, (1, 1, 1), 6)
            c.arc(x, y, 16, 0, 2 * math.pi)
            tb.fs(c, rgb("#2a6fd8"), 4)
            c.pop_group_to_source()
            c.paint_with_alpha(a)


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    frozen = t >= T_FREEZE
    idx = LAST if frozen else min(LAST, int(round(t * FPS)))
    img, _keep, meta = composite(idx, idx / FPS, 1.0 if frozen else 0.0)
    c.save()
    if frozen:
        z = 1 + 0.08 * back_out(seg(t, T_FREEZE, T_FREEZE + 0.25), 2)
        c.translate(W / 2, H * 0.45)
        c.scale(z, z)
        c.translate(-W / 2, -H * 0.45)
    c.set_source_surface(img, 0, 0)
    c.paint()
    dust(c, idx / FPS, meta)
    speed_lines(c, idx / FPS, meta)
    c.restore()
    if not frozen:
        reveal_labels(c, t, meta)
        bubbles(c, t, meta)
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, until=3.4 if k == "n1" else S.START["theo3"] - 0.1,
                       y=230)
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
    fx = F.Sfx(n, seed=6)
    # outdoor room tone: soft wind + birds
    wind = fx.lp(fx.noise(n / SR), 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.09 * t_))
    fx.put(0, wind, 0.35)
    rng = np.random.default_rng(4)
    for tb_ in np.cumsum(rng.uniform(0.9, 2.4, 30)):
        if tb_ < END - 1:
            for j in range(rng.integers(2, 4)):
                x = tt(0.09)
                f0 = rng.uniform(2800, 4200)
                chirp = np.sin(2 * np.pi * (f0 + 900 * np.sin(x * 60)) * x) * np.sin(np.pi * x / 0.09)
                fx.put(tb_ + j * 0.12, chirp, 0.035)
    for t0, _ in S.SHOTS[1:]:   # soft whooshes on the cuts
        fx.whoosh(t0 - 0.15, 0.35, 0.12)
    # running footsteps up the road
    for who, sp in (("rex", 2.5), ("jax", 2.7), ("theo", 1.9)):
        tt0 = S.T_RUN[who]
        while tt0 < S.T_ARRIVE[who]:
            fx.thud(tt0, 0.16 if who != "theo" else 0.11)
            tt0 += 0.5 / sp
    for who in S.WHO:   # skids
        a = S.T_ARRIVE[who]
        x = tt(0.4)
        fx.put(a, fx.lp(fx.noise(0.4), 4) * np.exp(-x * 5) * (0.6 + 0.4 * np.sin(2 * np.pi * 30 * x)), 0.3)
    fx.bell(8.75, 523, 0.05, 1.0)                    # uh-oh sting at the reveal of the gap
    fx.bell(8.95, 392, 0.05, 1.2)
    fx.whoosh(S.T_SIDE0, 3.6, 0.3)                    # the big sideways camera move
    fx.bell(S.T_SIDE0 + 0.6, 1320, 0.05, 0.6)
    fx.bell(S.T_SIDE0 + 1.1, 1760, 0.05, 0.6)
    fx.bell(17.0, 988, 0.05, 0.8)
    fx.boom(S.T_DROP, 0.35, 60)
    x = tt(0.6)                                       # Jax launches: zip
    fx.put(S.T_ZOOM, np.sin(2 * np.pi * (300 + 2200 * x) * x) * np.exp(-x * 3), 0.18)
    fx.whoosh(S.T_ZOOM, 0.5, 0.5)
    for k in range(8):
        fx.thud(S.T_ZOOM + 0.08 + k * 0.08, 0.12)
    xs = tt(0.35)                                      # record scratch on the freeze
    fx.put(T_FREEZE, fx.lp(fx.noise(0.35), 2) * np.sin(2 * np.pi * (14 * xs ** 0.5)) * np.exp(-xs * 4), 0.5)
    fx.logo(T_LOGO)
    # music: "two faced", low in the background; drop on Jax's refusal
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = np.where(t_ < S.T_DROP, 0.13, 0.3)
    gain = np.where(t_ < 3.4, 0.2, gain)
    gain *= np.clip(t_ / 0.5, 0, 1) * np.clip((T_FREEZE + 0.05 - t_) / 0.08, 0, 1)
    out = voice + music * gain * F.duck_curve(voice) + fx.out
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
