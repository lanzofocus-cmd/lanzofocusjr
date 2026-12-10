"""TaleBros #16 "The Ancient Computer Hidden Underwater" (Antikythera, 1901; hybrid 2D characters / 3D seabed, workshop, headland):
composites the flat vector bros (story.py) into the Cycles frames (scene.py), adds place tag, bubbles, flashes, captions
(narrator only), beat-synced zoom, shake, the cut to black and the logo. High-energy style (see talebros/PRODUCTION_QUEUE.md).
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

FRAMES = os.environ.get("FRAMES_DIR", os.path.join(ROOT, "output", "tb16_frames"))
OUT = os.path.join(ROOT, "output", "TaleBros_The_Ancient_Computer_Hidden_Underwater_9x16.mp4")
FPS = 30
LAST = S.F_END
END = S.END
FOG_K = 0.004

V = F.Voices(HERE, S.START, S.SPEAKER)
NARR = {
    "h": ("Divers discovered a machine from ancient Greece that looked like something from the future.", ("MACHINE", "FUTURE.")),
    "n1": ("In 1901, divers exploring an ancient shipwreck near a Greek island found something extraordinary.", ("1901,", "SHIPWRECK", "EXTRAORDINARY.")),
    "n2": ("Among the wreckage was a corroded object covered in strange gears.", ("CORRODED", "GEARS.")),
    "n3": ("Scientists eventually discovered that it was an ancient mechanism used to calculate astronomical cycles.", ("ANCIENT", "MECHANISM", "ASTRONOMICAL")),
    "n4": ("It could help predict celestial events, including eclipses.", ("PREDICT", "ECLIPSES.")),
    "n5": ("It became known as the Antikythera Mechanism, one of the most extraordinary machines ever discovered from the ancient world.", ("ANTIKYTHERA", "MECHANISM,", "EXTRAORDINARY")),
}
UNTIL = {k: 1e9 for k in NARR}
UNTIL["h"] = S.T["n1"] - 0.15
CAP_Y = {k: 200 for k in NARR}
BRO = {"j1": "Guys... why is it so dark down here?", "t1": "Because we're underwater, Jax.", "j2": "Right. Obviously.",
       "r1": "Keep moving. There's something down here.", "j3": "Is that... a clock?", "t2": "It's way too old to be a clock.",
       "r2": "Bag it. We're taking it up.", "t3": "These gears... they're all connected.", "j4": "Connected to what?",
       "r3": "Only one way to find out.", "j5": "Okay. That is actually insane.", "t4": "Whoever built this was a genius.",
       "r4": "Told you. Something was down there.", "j6": "So... can it predict lunch?", "t5": "No, Jax."}
BRO_COL = {"rex": "#ff6a5a", "theo": "#62b0ff", "jax": "#ffd23a"}


def bro_caption(c, t):
    for k, txt in BRO.items():
        t0, d = S.T[k], V.dur[k]
        if not (t0 - 0.1 <= t < t0 + d + 0.08):
            continue
        who = S.SPEAKER[k]
        col = rgb(BRO_COL[who])
        words = txt.upper().split()
        size = 66
        lines = tb.wrap(c, words, size, 900)
        total = sum(len(w) for w in words)
        acc, starts = 0, []
        for w in words:
            starts.append(t0 + d * 0.9 * acc / total)
            acc += len(w)
        tb.outlined_text(c, who.upper(), W / 2, 1290, 44, col, INK, 11)
        y = 1370
        n = 0
        for line in lines:
            widths = [tb.text_size(c, w + " ", size)[0] for w in line]
            x = W / 2 - (sum(widths) - tb.text_size(c, " ", size)[0]) / 2
            for w, ww in zip(line, widths):
                st = starts[n]
                n += 1
                if t >= st:
                    pop = max(0.01, back_out((t - st) / 0.16, 2.2))
                    c.save()
                    c.translate(x + ww / 2, y - 28)
                    c.scale(pop, pop)
                    tb.outlined_text(c, w, 0, 28, size, (1, 1, 1), INK, 15)
                    c.restore()
                x += ww
            y += size * 1.13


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
    mode = S.MODE[S.shot_at(t)]
    if mode == "sea":
        if S.shot_at(t) == "CU_j1":
            return (0.78, 0.9, 0.97)
        return (0.94, 0.98, 0.96)
    if mode == "lab":
        return (1.0, 0.82, 0.62)
    ec = S.eclipse(t)
    if S.shot_at(t).startswith("CU_"):
        return (1.0 - 0.15 * ec, 0.92 - 0.12 * ec, 0.8)
    return (1.0 - 0.5 * ec, 0.82 - 0.3 * ec, 0.7 - 0.05 * ec)


def fog_mix(t, depth, sky):
    mode = S.MODE[S.shot_at(t)]
    k = {"sea": 0.042, "lab": 0.004, "coast": 0.0016}[mode]
    return 1.0 - math.exp(-k * max(depth, 0.0))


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
        spr = S.sprite(who, t, scale, meta["back"][who], V.talk(who, t))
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
    out = np.clip(out, 0, 1)
    out = (out - 0.5) * 1.12 + 0.5                                           # punchier contrast
    gray = out.mean(axis=2, keepdims=True)
    out = np.clip(gray + (out - gray) * 1.16, 0, 1)                          # richer colour
    fl = S.world_state(t)["flash"]
    if fl > 0.05:                                                            # chromatic split on blasts
        sh_ = int(13 * fl)
        out[:, :, 0] = np.roll(out[:, :, 0], sh_, axis=1)
        out[:, :, 2] = np.roll(out[:, :, 2], -sh_, axis=1)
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


def place_tag(c, t):
    k = seg(t, S.T["n1"] + 0.2, S.T["n1"] + 0.5) * (1 - seg(t, S.T["n1"] + 3.6, S.T["n1"] + 3.95))
    if k <= 0:
        return
    c.push_group()
    tb.outlined_text(c, "ANTIKYTHERA, GREECE", W / 2, 1585, 56, (1, 1, 1), INK, 11)
    tb.outlined_text(c, "1901", W / 2, 1675, 84, rgb("#ffd23a"), INK, 14)
    c.pop_group_to_source()
    c.paint_with_alpha(k)


def bubbles2d(c, t):
    for i in range(22):
        x = (rnd(i) * W + 30 * math.sin(t * 1.3 + i)) % W
        y = H - ((t * (160 + 140 * rnd(i, 2)) + rnd(i, 1) * H) % (H + 100)) + 50
        r = 5 + 13 * rnd(i, 3)
        c.set_source_rgba(0.85, 0.97, 1.0, 0.18)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgba(1, 1, 1, 0.5)
        c.set_line_width(2)
        c.arc(x, y, r, 0, 2 * math.pi)
        c.stroke()


BEAT = 60.0 / 73.7
BLASTS = [(S.T["n2"] + 2.9, 7.0), (S.T_DROP, 24.0)]


def energy(t):
    """-> (zoom, dx, dy): slow push per shot, beat pulses on the music, build-up in the silence, a kick and shake on blasts."""
    sh = S.shot_at(t)
    t0, t1 = S.shot_span(sh)
    z = 1.05 + 0.06 * ease(seg(t, t0, t1))
    ph = ((t - S.T_DROP) % BEAT) / BEAT
    if 0.4 < t < S.T_SILENCE or t > S.T_DROP + 0.2:
        z += (0.032 if S.T_DROP <= t < S.T["n5"] else 0.014) * math.exp(-ph * 6.0)
    z += 0.09 * seg(t, S.T_SILENCE, S.T_DROP)
    if t >= S.T_DROP:
        z += 0.10 * math.exp(-(t - S.T_DROP) * 6.0)
    dx = dy = 0.0
    for te, amp in BLASTS:
        a = t - te
        if a >= 0:
            k = amp * math.exp(-a * 3.5)
            dx += k * math.sin(t * 71.0)
            dy += k * math.cos(t * 59.0 + 1.0)
    return z, dx, dy


def speed_lines(c, t):
    for te, _ in BLASTS:
        a = t - te
        if 0 <= a < 0.6:
            k = math.exp(-a * 5.0)
            c.save()
            c.translate(W / 2, H * 0.4)
            for i in range(46):
                ang = 2 * math.pi * i / 46 + 0.5 * rnd(i)
                r0 = 380 + 300 * rnd(i, 1)
                c.set_source_rgba(1, 0.95, 0.85, 0.38 * k)
                c.set_line_width(3 + 7 * rnd(i, 2))
                c.move_to(r0 * math.cos(ang), r0 * math.sin(ang))
                c.line_to(1700 * math.cos(ang), 1700 * math.sin(ang))
                c.stroke()
            c.restore()


def overlays(c, t, meta):
    speed_lines(c, t)
    place_tag(c, t)
    if S.MODE[S.shot_at(t)] == "sea":
        bubbles2d(c, t)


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
    z, dx, dy = energy(t)
    c.save()
    c.translate(W / 2 + dx, H / 2 + dy)
    c.scale(z, z)
    c.translate(-W / 2, -H / 2)
    c.set_source_surface(img, 0, 0)
    c.paint()
    c.restore()
    overlays(c, t, meta)
    F.flash(c, t, S.T_DROP, 0.22, 0.6, (1.0, 0.93, 0.8))
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=CAP_Y[k], size=64, until=UNTIL[k], pop_s=0.7)
    bro_caption(c, t)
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
    fx = F.Sfx(n, seed=16)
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

    def crack(t0, g=0.05):
        x = tt(0.12)
        fx.put(t0, fx.noise(0.12) * np.exp(-x * 40), g)

    def tick(t0, g=0.05, fr=2400):
        x = tt(0.03)
        fx.put(t0, np.sin(2 * np.pi * fr * x) * np.exp(-x * 160), g)

    def bubble(t0, g=0.05):
        x = tt(0.12)
        fx.put(t0, np.sin(2 * np.pi * (500 + 3500 * x) * x) * np.exp(-x * 28), g)

    T = S.T
    N3 = T["n3"] - 0.2
    # --- ambience: deep water hum under the sea shots, quiet room tone in the lab, a still evening on the headland
    hum = fx.lp(fx.noise(n / SR), 40) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.1 * t_ + 1.0))
    air = fx.lp(fx.noise(n / SR), 8) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.06 * t_))
    sea_bed = env([(0, 0), (2.4, 0), (2.6, 0.6), (N3 - 0.1, 0.6), (N3 + 0.1, 0.0)])
    other = env([(0, 0.3), (2.4, 0.3), (2.6, 0), (N3 - 0.1, 0), (N3 + 0.1, 0.3), (S.T_SILENCE - 0.1, 0.3), (S.T_SILENCE, 0.0),
                 (S.T_DROP, 0.0), (S.T_DROP + 0.1, 0.3), (B, 0.2), (B + 0.05, 0)])
    fx.out += ((hum * 0.5) * sea_bed + (air * 0.3 + hum * 0.15) * other).astype(np.float32)
    # --- H1: gears ticking, a whoosh into the water; the dive: bubbles, muffled steps
    for k in range(14):
        tick(0.2 + 0.18 * k, 0.05 + 0.02 * (k % 3 == 0), 2200 + 300 * (k % 3))
    fx.whoosh(2.4, 1.0, 0.25)
    for tk in np.arange(2.8, N3 - 0.3, 0.55):
        bubble(float(tk) + 0.17 * math.sin(tk * 5), 0.045)
    for tk in np.arange(T["n1"], T["n1"] + 4.3, 0.42):
        thump(float(tk), 0.05)
    # --- the lump is lifted: a low swell
    fx.whoosh(T["n2"] + 1.7, 1.6, 0.18)
    thump(T["n2"] + 3.0, 0.12)
    # --- the workshop: the gears tick and the mechanism turns
    for tk in np.arange(N3, T["n4"] - 0.3, 0.2):
        tick(float(tk), 0.045 + 0.02 * (int(tk * 5) % 4 == 0), 2000 + 400 * (int(tk * 5) % 3))
    fx.bell(T["n3"] + 1.6, 880, 0.05, 2.0)
    # --- the sun darkens: a rising chord/riser, then the silence with a heartbeat
    xr = tt(1.8)
    fr = 200 + 2600 * (xr / 1.8) ** 2
    rise = (np.sin(2 * np.pi * np.cumsum(fr) / SR) * 0.5 + fx.noise(1.8) * 0.5) * (xr / 1.8) ** 2
    fx.put(S.T_SILENCE - 1.8, rise, 0.22)
    for k in range(2):
        b_ = S.T_SILENCE + 0.05 + k * 0.35
        fx.thud(b_, 0.5)
        fx.thud(b_ + 0.2, 0.32)
    # --- the drop: totality
    fx.boom(S.T_DROP, 1.1, 46)
    fx.boom(S.T_DROP + 0.4, 0.5, 38)
    fx.bell(S.T_DROP + 0.1, 440, 0.12, 3.5)
    fx.bell(S.T_DROP + 0.1, 660, 0.08, 3.5)
    for k, tk in enumerate(np.arange(S.T_DROP + 0.5, S.T_DROP + 2.2, 0.2)):
        tick(float(tk), 0.05, 2600)
    fx.whoosh(T["n5"] - 0.25, 2.6, 0.22)
    fx.logo(S.T_LOGO)
    for t0, nm, _ in S.SHOTS[1:-1]:
        if t0 != S.T_DROP:
            fx.whoosh(t0 - 0.15, 0.3, 0.07 if nm.startswith("CU_") else 0.13)

    music = music_track(n)
    gain = env([(0, 0.0), (0.4, 0.0), (1.6, 0.15), (S.T_SILENCE - 0.15, 0.17), (S.T_SILENCE, 0.0), (S.T_DROP - 0.01, 0.0),
                (S.T_DROP, 0.42), (B - 0.05, 0.38), (B, 0.0)])
    out = voice * 1.05 + music * gain * F.duck_curve(voice, 0.55) + fx.out * F.duck_curve(voice, 0.3)
    return F.master(out)


def music_track(n):
    """'two faced' with its drop (27.67 s) on T_DROP. The pre-drop is longer than the song's own intro, so a beat-aligned
    6.5 s loop of the intro is tiled back in time and the song then runs on continuously from the end of the loop."""
    song = F.load(os.path.join(ROOT, "assets", "music_twofaced.m4a"))
    beat = 60.0 / 73.7
    drop_s = 27.67
    s0 = drop_s - 24 * beat                          # song second where the continuous run starts
    v0 = S.T_DROP - 24 * beat                        # ... and the video second it lands on
    out = np.zeros(n, np.float32)
    a = int(s0 * SR)
    seg_ = song[a:a + (n - int(v0 * SR))]
    out[int(v0 * SR):int(v0 * SR) + len(seg_)] = seg_
    L = int(8 * beat * SR)
    loop = song[a - L:a].copy()
    xf = int(0.02 * SR)
    ramp = np.linspace(0, 1, xf, dtype=np.float32)
    loop[:xf] *= ramp
    loop[-xf:] *= ramp[::-1]
    p = int(v0 * SR)
    while p > 0:
        lo = max(0, p - L)
        piece = loop[L - (p - lo):]
        out[lo:p] += piece[:p - lo]
        p -= L - xf // 1 * 0
    return out


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
