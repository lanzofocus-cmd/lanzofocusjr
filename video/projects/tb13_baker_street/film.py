"""TaleBros #13 "The Bank Robbery Through a Tunnel" (hybrid 2D characters / 3D night London): composites the flat vector
characters (story.py) into the Cycles frames (scene.py), adds the cut-away labels, radio waves, police flashes, captions
(narrator only), the cut to black and the logo. Mix: night city hum, footsteps, the shop bell, 26 little box clicks, a
silence with a heartbeat, a radio crackle at the drop, rotary-dial clicks, a two-tone police horn, "two faced" under it all.

python3 projects/tb13_baker_street/voices.py                       # once: narrator lines
python3 projects/tb13_baker_street/scene.py --pct 50 --samples 16  # 3D frames -> output/tb13_frames/
python3 projects/tb13_baker_street/film.py                         # -> output/TaleBros_The_Bank_Robbery_Through_a_Tunnel_9x16.mp4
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
import bank as K  # noqa: E402
from talebros import rgb, back_out, ease, INK  # noqa: E402
from tbfilm import W, H, SR, seg, tt  # noqa: E402

FRAMES = os.environ.get("FRAMES_DIR", os.path.join(ROOT, "output", "tb13_frames"))
OUT = os.path.join(ROOT, "output", "TaleBros_The_Bank_Robbery_Through_a_Tunnel_9x16.mp4")
FPS = 30
LAST = S.F_END
END = S.END

V = F.Voices(HERE, S.START, S.SPEAKER)
NARR = {
    "h": ("These criminals robbed a bank without ever entering through its front door.", ("BANK", "FRONT", "DOOR.")),
    "n1": ("In London, a group of criminals had a plan that sounded straight out of a Sherlock Holmes story.", ("SHERLOCK", "HOLMES")),
    "n2": ("They rented a nearby shop. And underneath it, they created a secret tunnel leading into a bank vault.", ("RENTED", "TUNNEL", "VAULT.")),
    "n3": ("By the time anyone realized what was happening, the gang had emptied hundreds of safe-deposit boxes.", ("HUNDREDS", "SAFE-DEPOSIT", "BOXES.")),
    "n4": ("But someone had been listening to their conversations over a radio... and alerted the police.", ("LISTENING", "RADIO...", "POLICE.")),
    "n5": ("The robbery became one of Britain's most famous bank heists.", ("FAMOUS", "HEISTS.")),
}
UNTIL = {"h": 4.2, "n1": 9.4, "n2": 15.1, "n3": 20.85, "n4": 27.45, "n5": 31.0}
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
    """the flat characters pick up the light of the place they stand in (night street, lantern-lit tunnel, dim room)."""
    sh = S.shot_at(t)
    if who == "op":
        return (0.62, 0.6, 0.7)
    if sh in ("S2a", "S2b", "V1", "V2", "R5b", "H2"):
        return (1.0, 0.86, 0.68)
    if sh == "E1":
        return (0.95, 0.88, 0.8)
    if sh in ("R0", "R1"):
        return (0.78, 0.82, 0.95)
    if sh == "S1":
        return (0.98, 0.88, 0.75)
    return (0.9, 0.86, 0.86)


def composite(i, t):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    meta = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = np.zeros((H, W, 4), np.float32)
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
        sw, sh_ = spr.size
        src = [(0, sh_), (sw, sh_), (sw, 0), (0, 0)]
        warped = spr.transform((W, H), Image.PERSPECTIVE, persp_coeffs(quad, src), Image.BICUBIC)
        w_ = np.asarray(warped, dtype=np.float32) / 255.0
        tint = np.array(mood(t, who), np.float32)
        w_[:, :, :3] *= tint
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


def cutaway_labels(c, t, meta):
    """S2a: the three buildings above, the tunnel below that links the shop to the bank's vault."""
    ps = [scr(meta, f"tun{i}") for i in range(8)]
    for key, txt, t0 in (("lab_shop", "THE SHOP", 12.0), ("lab_rest", "RESTAURANT", 12.15), ("lab_bank", "THE BANK", 12.3)):
        p = scr(meta, key)
        if p:
            tag(c, txt, max(170, min(W - 170, p[0])), p[1], seg(t, t0, t0 + 0.25), 40, (1, 1, 1), box=(0.1, 0.1, 0.12))
    k = seg(t, 12.45, 13.35)
    if all(ps) and k > 0:
        pts = [p for p in ps]
        total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        want = total * ease(k)
        c.set_dash([30, 18])
        c.move_to(*pts[0])
        acc = 0.0
        for a, b in zip(pts, pts[1:]):
            d = math.dist(a, b)
            if acc + d <= want:
                c.line_to(*b)
                acc += d
            else:
                f = (want - acc) / d
                c.line_to(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                break
        c.set_source_rgba(*INK, 0.85)
        c.set_line_width(20)
        c.stroke_preserve()
        c.set_source_rgb(*rgb("#ffd23a"))
        c.set_line_width(12)
        c.stroke()
        c.set_dash([])
    p = scr(meta, "lab_tun")
    if p:
        tag(c, "SECRET TUNNEL", max(230, min(W - 230, p[0])), p[1] + 70, seg(t, 12.9, 13.15), 46, rgb("#ffd23a"), box=(0.1, 0.1, 0.12))


def radio_waves(c, t, meta):
    p = scr(meta, "radio")
    if not p:
        return
    for k in range(5):
        u = ((t - S.T_DROP) * 0.9 - k * 0.2)
        if u < 0:
            continue
        r = 40 + 900 * u
        a = max(0.0, 0.9 * (1 - u * 0.75))
        for w_, al in ((16, 0.25), (6, 0.95)):
            c.arc(p[0], p[1], r, 0, 2 * math.pi)
            c.set_source_rgba(1.0, 0.82, 0.35, a * al)
            c.set_line_width(w_)
            c.stroke()


def police_flash(c, t):
    on = (t * 22.0) % 2.0
    c.set_source_rgba(0.2, 0.4, 1.0, 0.13 if on < 1.0 else 0.0)
    c.paint()
    c.set_source_rgba(1.0, 0.15, 0.1, 0.0 if on < 1.0 else 0.06)
    c.paint()


def location_tag(c, t):
    k = seg(t, 7.1, 7.4) * (1 - seg(t, 9.05, 9.35))
    if k <= 0:
        return
    c.push_group()
    tb.outlined_text(c, "BAKER STREET, LONDON", W / 2, 1585, 56, (1, 1, 1), INK, 11)
    tb.outlined_text(c, "1971", W / 2, 1675, 84, rgb("#ffd23a"), INK, 14)
    c.pop_group_to_source()
    c.paint_with_alpha(k)


def overlays(c, t, meta):
    sh = S.shot_at(t)
    if sh == "S2a":
        cutaway_labels(c, t, meta)
    if sh == "R1":
        radio_waves(c, t, meta)
    if sh == "R4":
        police_flash(c, t)
    if sh in ("S2b", "V1", "V2", "R5b", "H2"):
        motes(c, t, 34, (1.0, 0.85, 0.6), 0.28)
    if sh in ("A2", "R5a", "H1"):
        motes(c, t, 14, (0.8, 0.85, 1.0), 0.2)
    location_tag(c, t)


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
    F.flash(c, t, S.T_DROP, 0.22, 0.55, (0.9, 0.95, 1.0))
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, y=CAP_Y[k], size=64, until=UNTIL[k], pop_s=0.7)
    F.vignette(c, 0.45 + (0.25 if S.T_SILENCE <= t < S.T_DROP else 0.0))
    if t > S.T_BLACK - 0.12:
        c.set_source_rgba(0, 0, 0, seg(t, S.T_BLACK - 0.12, S.T_BLACK))
        c.paint()
    return surf


# ------------------------------------------------------------------ sound
def mix():
    n = int((END + 0.3) * SR)
    t_ = np.arange(n) / SR
    voice = V.track(n)
    fx = F.Sfx(n, seed=13)
    B = S.T_BLACK

    def env(points):
        ts, gs = zip(*points)
        return np.interp(t_, ts, gs).astype(np.float32)

    def steps(t0, t1, rate, a=0.08, hard=1.0):
        tk = t0
        while tk < t1:
            x = tt(0.06)
            fx.put(tk, (fx.noise(0.06) - fx.lp(fx.noise(0.06), 150)) * np.exp(-x * 55), a * hard)
            tk += rate

    def clank(t0, g=0.12):
        x = tt(0.35)
        fx.put(t0, (np.sin(2 * np.pi * 1850 * x) + 0.7 * np.sin(2 * np.pi * 2630 * x)) * np.exp(-x * 14), g)

    # --- night city bed (hum + far traffic), cut out in the silence before the drop
    hum = fx.lp(fx.noise(n / SR), 80) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t_))
    fx.out += (hum * env([(0, 0.35), (S.T_SILENCE - 0.1, 0.35), (S.T_SILENCE, 0.0), (S.T_DROP, 0.0), (S.T_DROP + 0.05, 0.12),
                          (25.9, 0.12), (27.2, 0.25), (B, 0.2), (B + 0.05, 0)]) * 0.55).astype(np.float32)
    # --- H1: constable's footsteps, the gate rattles
    steps(0.0, 0.8, 0.31, 0.08)
    steps(1.45, 2.15, 0.31, 0.07)
    for tk in (1.02, 1.12, 1.25, 1.33):
        clank(tk, 0.11)
    # --- H2: the whip-pan, the dive down the coal-hole, tunnel air
    fx.whoosh(2.1, 0.9, 0.3)
    fx.whoosh(3.35, 0.7, 0.35)
    fx.boom(3.95, 0.35, 70)
    # --- A1 / A2: aerial swoop + bus, the bros' footsteps on the pavement, the shop bell
    fx.whoosh(4.2, 1.6, 0.3)
    bus = fx.lp(fx.noise(2.5), 120) * np.sin(np.pi * tt(2.5) / 2.5) ** 2
    fx.put(5.0, bus, 0.22)
    steps(6.95, 9.4, 0.17, 0.07)
    fx.bell(9.55, 2100, 0.07, 0.9)
    fx.bell(9.62, 2600, 0.05, 0.7)
    for k in range(7):                                       # keys jingle
        fx.bell(10.7 + k * 0.045, 3000 + 380 * (k % 3), 0.035, 0.18)
    steps(9.5, 11.0, 0.3, 0.05)
    # --- tunnel: drone, drips, footsteps
    drone = np.sin(2 * np.pi * 46 * t_) + 0.5 * np.sin(2 * np.pi * 69 * t_)
    fx.out += (drone * env([(0, 0), (3.7, 0), (4.0, 0.05), (4.25, 0.0), (11.8, 0.0), (12.2, 0.045), (20.8, 0.05), (S.T_SILENCE, 0.0),
                            (28.4, 0.0), (28.6, 0.07), (29.3, 0.05), (30.2, 0.0)])).astype(np.float32)
    for k in range(10):
        x = tt(0.12)
        fx.put(12.3 + 0.83 * k + 0.07 * math.sin(k * 5), np.sin(2 * np.pi * (1800 - 900 * x / 0.12) * x) * np.exp(-x * 35), 0.03)
    steps(12.0, 15.1, 0.34, 0.06)
    # --- V1: the safe-deposit boxes click open one after another
    for i in range(K.NCOL):
        x = tt(0.07)
        fx.put(K.OPEN_T0 + i * K.OPEN_DT, (fx.noise(0.07) - fx.lp(fx.noise(0.07), 30)) * np.exp(-x * 60) + 0.6 * np.sin(2 * np.pi * 2400 * x) * np.exp(-x * 90), 0.1)
    for k in range(9):                                       # canvas rustle
        fx.put(15.4 + 0.3 * k, fx.lp(fx.noise(0.18), 14) * np.sin(np.pi * tt(0.18) / 0.18), 0.05)
    steps(18.3, 20.7, 0.22, 0.07)
    # --- the silence before the drop: only a heartbeat
    for k in range(2):
        b = S.T_SILENCE + 0.05 + k * 0.5
        fx.thud(b, 0.5)
        fx.thud(b + 0.2, 0.32)
    # --- the drop: a hit, then radio crackle under "someone had been listening"
    fx.boom(S.T_DROP, 0.75, 52)
    stat = fx.noise(n / SR)
    stat = stat - fx.lp(stat, 6)
    chat = np.sin(2 * np.pi * (3 + 2 * np.sin(t_ * 1.7)) * t_) ** 2
    fx.out += (stat * chat * env([(0, 0), (S.T_DROP, 0), (S.T_DROP + 0.05, 0.2), (25.2, 0.2), (25.4, 0.0)])).astype(np.float32)
    for k in range(7):                                       # morse-like blips from the walkie-talkie
        fx.bell(S.T_DROP + 0.2 + 0.31 * k, 1050 if k % 2 else 780, 0.06, 0.12)
    fx.out += (fx.lp(fx.noise(n / SR), 6) * env([(0, 0), (S.T_DROP + 1.4, 0), (23.45, 0.05), (25.2, 0.05), (25.4, 0)])).astype(np.float32)
    # --- R3: rotary dial clicks, R4: the police car (engine, two-tone horn, brakes), R5: the gate
    for k in range(9):
        x = tt(0.03)
        fx.put(25.32 + 0.1 * k, (fx.noise(0.03) - fx.lp(fx.noise(0.03), 20)) * np.exp(-x * 120), 0.1)
    horn_t = np.arange(int(1.9 * SR)) / SR
    two = np.where(np.sin(2 * np.pi * 1.35 * horn_t) > 0, 660.0, 495.0)
    ph = 2 * np.pi * np.cumsum(two) / SR
    fx.put(25.9, np.sin(ph) * np.sin(np.pi * np.minimum(horn_t / 0.1, 1)) * np.clip((1.9 - horn_t) / 0.35, 0, 1), 0.07)
    eng = fx.lp(fx.noise(1.6), 30) * np.sin(np.pi * tt(1.6) / 1.6)
    fx.put(25.7, eng, 0.35)
    fx.put(27.05, fx.lp(fx.noise(0.5), 5) * np.exp(-tt(0.5) * 5), 0.05)          # tyres
    steps(27.0, 27.5, 0.2, 0.08)
    for tk in (27.8, 27.95, 28.1, 28.2, 28.3):
        clank(tk, 0.1)
    for k in range(5):                                        # heartbeat while the gang freezes
        fx.thud(28.55 + 0.32 * k, 0.28)
    fx.whoosh(29.3, 1.7, 0.3)
    fx.logo(S.T_LOGO)
    for t0, _ in S.SHOTS[1:-1]:
        if t0 not in (S.T_DROP,):
            fx.whoosh(t0 - 0.15, 0.3, 0.07)

    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = env([(0, 0.0), (0.4, 0.0), (1.6, 0.1), (S.T_SILENCE - 0.15, 0.12), (S.T_SILENCE, 0.0), (S.T_DROP - 0.01, 0.0),
                (S.T_DROP, 0.3), (B - 0.05, 0.3), (B, 0.0)])
    out = voice * 1.05 + music * gain * F.duck_curve(voice, 0.55) + fx.out * F.duck_curve(voice, 0.3)
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
