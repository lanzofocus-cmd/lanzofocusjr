"""TaleBros #14 "The Ship Without Its Crew" (Mary Celeste, Atlantic, 1872; hybrid 2D characters / 3D foggy sea): composites the
flat vector bros (story.py) into the Cycles frames (scene.py), adds fog to far characters, the ship-name tag, captions
(narrator only), the cut to black and the logo. Mix: sea and wind bed, creaking timbers, oars, the swinging door, a long
silence with a heartbeat, a drop on the empty chocks, a distant bell, "two faced" under it all.

python3 projects/tb14_mary_celeste/voices.py                       # once: narrator lines
python3 projects/tb14_mary_celeste/scene.py --pct 50 --samples 14  # 3D frames -> output/tb14_frames/
python3 projects/tb14_mary_celeste/film.py                         # -> output/TaleBros_The_Ship_Without_Its_Crew_9x16.mp4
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

FRAMES = os.environ.get("FRAMES_DIR", os.path.join(ROOT, "output", "tb14_frames"))
OUT = os.path.join(ROOT, "output", "TaleBros_The_Ship_Without_Its_Crew_9x16.mp4")
FPS = 30
LAST = S.F_END
END = S.END
FOG_K = 0.034

V = F.Voices(HERE, S.START, S.SPEAKER)
NARR = {
    "h": ("A ship was discovered sailing across the ocean... but every single person aboard had vanished.", ("SHIP", "VANISHED.")),
    "n1": ("In 1872, another ship spotted a vessel drifting through the Atlantic. Its name was the Mary Celeste.", ("1872,", "MARY", "CELESTE.")),
    "n2": ("When sailors boarded it, they found something terrifying. There was nobody there.", ("TERRIFYING.", "NOBODY")),
    "n3": ("Food and belongings remained aboard. But the captain, his family, and the crew were gone.", ("FOOD", "BELONGINGS", "GONE.")),
    "n4": ("The ship was still afloat. The lifeboat was missing. And nobody ever discovered exactly what happened.", ("AFLOAT.", "LIFEBOAT", "MISSING.")),
    "n5": ("The Mary Celeste became one of the most famous ghost ships in history.", ("FAMOUS", "GHOST")),
}
UNTIL = {"h": 5.3, "n1": 12.7, "n2": 17.2, "n3": 22.1, "n4": 28.2, "n5": 32.6}
CAP_Y = {"h": 200, "n1": 200, "n2": 200, "n3": 200, "n4": 200, "n5": 200}


# ------------------------------------------------------------------ compositing the 2D characters (as in #6-#12)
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


def mood(t, who):
    """the flat characters pick up the light of the place they stand in (fog light outside, warm lamp inside)."""
    sh = S.shot_at(t)
    if sh in ("C1", "C2"):
        return (1.0, 0.86, 0.7)
    return (0.86, 0.92, 0.98)


def fog_mix(t, depth, sky):
    if S.shot_at(t) in ("C1", "C2"):
        return 0.0
    return 1.0 - math.exp(-FOG_K * max(depth, 0.0))


def composite(i, t):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    meta = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = np.zeros((H, W, 4), np.float32)
    proj = meta["cards"]
    fogc = a3[2:10, 2:10, :3].reshape(-1, 3).mean(0)                         # the sky/fog colour as rendered
    for who in sorted(proj, key=lambda w: -(proj[w][0][2] + proj[w][1][2])):
        if not visible(proj[who]) or not onscreen(proj[who], 200):
            continue
        quad = card_quad(proj[who])
        span = max(math.dist(quad[0], quad[1]) / (S.CARD_R - S.CARD_L), math.dist(quad[0], quad[3]) / (S.CARD_B - S.CARD_T))
        if span < 0.02:
            continue
        scale = min(4.0, max(0.05, span * 1.15))
        spr = S.sprite(who, t, scale, meta["back"][who])
        sw, sh_ = spr.size
        src = [(0, sh_), (sw, sh_), (sw, 0), (0, 0)]
        warped = spr.transform((W, H), Image.PERSPECTIVE, persp_coeffs(quad, src), Image.BICUBIC)
        w_ = np.asarray(warped, dtype=np.float32) / 255.0
        tint = np.array(mood(t, who), np.float32)
        w_[:, :, :3] *= tint
        fk = fog_mix(t, 0.5 * (proj[who][0][2] + proj[who][1][2]) * 1.0, None)
        w_[:, :, :3] = w_[:, :, :3] * (1 - fk) + fogc * fk
        a_ = w_[:, :, 3:4]
        layer[:, :, :3] = layer[:, :, :3] * (1 - a_) + w_[:, :, :3] * a_
        layer[:, :, 3:4] = layer[:, :, 3:4] + a_ * (1 - layer[:, :, 3:4])
    ch = layer
    rgb3 = a3[:, :, :3] * a3[:, :, 3:4]
    ca = ch[:, :, 3:4] * vis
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


def motes(c, t, n=50, col=(1.0, 0.9, 0.7), a=0.5):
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


def ghost_boat(c, t, meta):
    """D2: dashed outline of the missing boat over the empty chocks."""
    k = seg(t, S.T_DROP + 0.25, S.T_DROP + 0.9)
    ps = [scr(meta, f"ghost{i}") for i in range(16)]
    if k <= 0 or not all(ps):
        return
    c.save()
    c.move_to(*ps[0])
    for p in ps[1:]:
        c.line_to(*p)
    c.close_path()
    c.set_dash([34, 20])
    c.set_source_rgba(*INK, 0.85 * k)
    c.set_line_width(17)
    c.stroke_preserve()
    c.set_source_rgba(1.0, 0.82, 0.23, k)
    c.set_line_width(9)
    c.stroke()
    c.restore()


def ship_tag(c, t):
    k = seg(t, 7.2, 7.5) * (1 - seg(t, 9.6, 9.95))
    if k <= 0:
        return
    c.push_group()
    tb.outlined_text(c, "ATLANTIC OCEAN", W / 2, 1585, 56, (1, 1, 1), INK, 11)
    tb.outlined_text(c, "1872", W / 2, 1675, 84, rgb("#ffd23a"), INK, 14)
    c.pop_group_to_source()
    c.paint_with_alpha(k)


def overlays(c, t, meta):
    sh = S.shot_at(t)
    if sh in ("C1", "C2"):
        motes(c, t, 26, (1.0, 0.85, 0.6), 0.25)
    elif sh not in ("E1",):
        motes(c, t, 16, (0.85, 0.92, 1.0), 0.18)
    if sh == "D2":
        ghost_boat(c, t, meta)
    ship_tag(c, t)


# ------------------------------------------------------------------ frame
def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    if t >= S.T_BLACK:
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
    c.set_source_surface(img, 0, 0)
    c.paint()
    overlays(c, t, meta)
    F.flash(c, t, S.T_DROP, 0.22, 0.55, (0.95, 0.97, 1.0))
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=CAP_Y[k], size=64, until=UNTIL[k], pop_s=0.7)
    F.vignette(c, 0.5 + (0.25 if S.T_SILENCE <= t < S.T_DROP else 0.0))
    if t > S.T_BLACK - 0.4:
        c.set_source_rgba(0, 0, 0, seg(t, S.T_BLACK - 0.4, S.T_BLACK))
        c.paint()
    return surf


# ------------------------------------------------------------------ sound
def mix():
    n = int((END + 0.3) * SR)
    t_ = np.arange(n) / SR
    voice = V.track(n)
    fx = F.Sfx(n, seed=14)
    B = S.T_BLACK

    def env(points):
        ts, gs = zip(*points)
        return np.interp(t_, ts, gs).astype(np.float32)

    def creak(t0, d=0.9, f0=170, g=0.05):
        x = tt(d)
        f = f0 * (1 + 0.5 * np.sin(2 * np.pi * 2.3 * x) + 0.8 * x / d)
        ph = 2 * np.pi * np.cumsum(f) / SR
        sig = (np.sign(np.sin(ph)) * 0.4 + np.sin(ph)) * (0.6 + 0.4 * fx.noise(d)) * np.sin(np.pi * x / d) ** 1.5
        fx.put(t0, fx.lp(sig, 4), g)

    def splash(t0, g=0.08, d=0.4):
        x = tt(d)
        fx.put(t0, fx.lp(fx.noise(d), 6) * np.exp(-x * 7) * (0.6 + 0.4 * np.sin(x * 90)), g)

    def thump(t0, g=0.2):
        x = tt(0.25)
        fx.put(t0, np.sin(2 * np.pi * (90 - 40 * x / 0.25) * x) * np.exp(-x * 20), g)

    # --- sea + wind bed (cut for the silence before the drop)
    sea = fx.lp(fx.noise(n / SR), 40) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.09 * t_ + 1.0))
    wind = fx.lp(fx.noise(n / SR), 8) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t_))
    bed = env([(0, 0.55), (S.T_SILENCE - 0.1, 0.55), (S.T_SILENCE, 0.0), (S.T_DROP, 0.0), (S.T_DROP + 0.1, 0.3), (28.4, 0.3), (B, 0.2), (B + 0.05, 0)])
    fx.out += ((sea * 0.45 + wind * 0.25) * bed).astype(np.float32)
    # --- H1/H2: the stern emerges, the fly-over of the empty deck, the door groans
    fx.whoosh(0.0, 1.2, 0.18)
    creak(0.6, 1.2, 150, 0.07)
    fx.whoosh(2.3, 0.9, 0.3)
    creak(3.0, 1.4, 120, 0.09)
    for tk in (3.9, 4.6):
        thump(tk, 0.1)
    # --- A1/A2: oars and the lap of water
    for k in range(10):
        splash(5.8 + 0.72 * k, 0.07)
    thump(12.45, 0.2)
    # --- B1/B2: climbing the ladder, boots on the deck, then the deck is empty (still, creaking)
    for tk in (13.3, 13.55, 13.8, 14.1, 14.35, 14.55, 14.9, 15.2):
        thump(tk, 0.09)
    steps = [15.0, 15.4, 15.8, 16.4, 16.75, 17.1]
    for tk in steps:
        thump(tk, 0.07)
    creak(14.6, 1.6, 140, 0.07)
    creak(16.0, 1.4, 110, 0.06)
    # --- C1/C2: inside, the lamp swings, plates clink
    for tk in (18.2, 18.9, 19.3):
        fx.bell(tk, 3200 + 300 * (tk % 3), 0.04, 0.12)
    creak(17.6, 1.5, 100, 0.08)
    creak(20.3, 1.6, 130, 0.07)
    # --- D1: afloat, water lapping
    for k in range(5):
        splash(22.2 + 0.4 * k, 0.07)
    # --- the silence: a heartbeat
    for k in range(2):
        b = S.T_SILENCE + 0.05 + k * 0.5
        fx.thud(b, 0.5)
        fx.thud(b + 0.2, 0.32)
    # --- the drop on the empty chocks, a distant bell tolls across the water
    fx.boom(S.T_DROP, 0.75, 50)
    for k, tk in enumerate((S.T_DROP + 0.25, S.T_DROP + 2.3, S.T_DROP + 4.4)):
        fx.bell(tk, 520, 0.09 * (1 - 0.25 * k), 2.4)
    for tk in (S.T_DROP + 0.8, S.T_DROP + 1.9):
        creak(tk, 1.3, 100, 0.07)
    # --- D3 / E1: wind rising as the camera pulls away
    fx.whoosh(28.3, 3.0, 0.24)
    fx.out += (fx.lp(fx.noise(n / SR), 6) * env([(0, 0), (28.4, 0), (30.5, 0.1), (B, 0.14), (B + 0.05, 0)])).astype(np.float32)
    fx.logo(S.T_LOGO)
    for t0, _ in S.SHOTS[1:-1]:
        if t0 != S.T_DROP:
            fx.whoosh(t0 - 0.15, 0.3, 0.07)

    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = env([(0, 0.0), (0.4, 0.0), (1.6, 0.1), (S.T_SILENCE - 0.15, 0.12), (S.T_SILENCE, 0.0), (S.T_DROP - 0.01, 0.0),
                (S.T_DROP, 0.3), (B - 0.05, 0.3), (B, 0.0)])
    out = voice * 1.05 + music * gain * F.duck_curve(voice, 0.55) + fx.out * F.duck_curve(voice, 0.3)
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
