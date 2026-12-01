"""TaleBros #5 "Why the cave answers back" (hybrid 2D bros / 3D cave): composites the flat vector bros
(story.py) into the Cycles frames of the cave (scene.py), adds speech bubbles, narrator captions, the echo words,
the freeze-frame ending, and the sound mix (voices with cave reverb, echoes, sfx, "two faced" with its drop on
the cave's "SMART... BRO...").

python3 projects/tb05_cave_echo/voices.py                       # once: voice lines
python3 projects/tb05_cave_echo/scene.py --pct 50 --samples 14   # ~2.5 h: 3D frames -> output/tb05_frames/
python3 projects/tb05_cave_echo/film.py                          # -> output/TaleBros_05_Why_The_Cave_Answers_Back_9x16.mp4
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

FRAMES = os.path.join(ROOT, "output", "tb05_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_05_Why_The_Cave_Answers_Back_9x16.mp4")
FPS = 30
LAST = S.F_END
T_FREEZE = S.T_FREEZE
T_LOGO = T_FREEZE + 0.5
END = T_FREEZE + 1.7

V = F.Voices(HERE, S.START, S.SPEAKER)
TEXT = {"jax1": "HELLO!", "jax2": "Uh... who's copying me?", "rex1": "WHO'S THERE?!", "rex2": "Stop copying me!",
        "rex3": "I said STOP!", "theo1": "It's not another person.",
        "theo2": "Sound waves bounce off the walls and come back to us.", "theo3": "That's called an echo.",
        "jax3": "So... it copies everything?", "jax4": "I am the smartest bro!"}
NARR = {"n1": ("Jax shouted into a cave... and the cave shouted back.", ("SHOUTED", "BACK")),
        "n2": ("The cave wasn't judging him. We were.", ("WE", "WERE"))}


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


_CACHE = {}


def composite(i, t, freeze=0.0):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    meta = json.load(open(os.path.join(FRAMES, f"f{i:04d}.json")))
    a3 = np.asarray(im, dtype=np.float32) / 255.0
    hole = Image.fromarray(((1 - a3[:, :, 3]) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))
    vis = np.asarray(hole, dtype=np.float32)[:, :, None] / 255.0
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    proj = meta["cards"]
    for who in sorted(proj, key=lambda w: -proj[w][0][2]):
        if min(p[2] for p in proj[who]) <= 0.05:
            continue
        quad = card_quad(proj[who])
        span = max(math.dist(quad[0], quad[1]) / (S.CARD_R - S.CARD_L), math.dist(quad[0], quad[3]) / (S.CARD_B - S.CARD_T))
        scale = min(4.0, max(0.3, span * 1.15))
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
        if meta["back"][who]:           # seen from behind (demo shot): bubble at the top
            sx, sy = W / 2, 560
        elif min(p[2] for p in pts) > 0.05:
            sx, sy = card_point(pts, 0, -560)
        else:
            sx, sy = W / 2, 700
        sx = max(250, min(W - 250, sx))
        sy = max(520, min(H - 300, sy))
        loud = k in ("jax1", "rex1", "rex3")
        tb.speech_bubble(c, TEXT[k], sx, sy, 1 if sx < W / 2 else -1, (t - t0 + 0.05) / 0.22,
                         size=74 if loud else 52, maxw=620, above=90)


def echo_words(c, t, meta):
    pts = meta["pts"]
    for clip, t0, g, txt in S.ECHOES:
        d = V_ECHO_DUR[clip] + (0.6 if clip in ("e_smart", "e_bro") else 0.35)
        if not (t0 - 0.05 <= t < t0 + d):
            continue
        u = (t - t0) / d
        big = clip in ("e_smart", "e_bro")
        tun = pts["tunnel"]
        if S.shot_at(t) == "C2b" and tun[2] > 0:       # rolls away down the tunnel
            far = pts["tunnel_far"]
            x = (tun[0] + (far[0] - tun[0]) * u) * W
            y = (tun[1] + (far[1] - tun[1]) * u) * H
            size = 150 * g * (1 - 0.5 * u) + 44
        else:
            x = W / 2 + (-170 if (t0 * 10) % 2 < 1 else 170) * (0 if big else 1)
            y = (520 if not big else 430) - 40 * u + (0 if clip != "e_bro" else 160)
            size = (150 if big else 110 * g + 40) * (1 + 0.15 * u)
        alpha = min(1.0, (t - t0 + 0.05) / 0.12) * min(1.0, 2.2 * (1 - u)) * min(1.0, 0.55 + g)
        if alpha <= 0.01:
            continue
        c.push_group()
        c.save()
        c.translate(x, y)
        c.rotate(math.sin(t * 3 + t0) * 0.04)
        tb.outlined_text(c, txt, 0, 0, size, rgb("#bff6ff") if not big else rgb("#ffd23a"), INK, 12)
        c.restore()
        c.pop_group_to_source()
        c.paint_with_alpha(alpha)


def wave_label(c, t, meta):
    if not (S.T_CLAP + 0.15 <= t < S.T_BACK + 0.8):
        return
    m, w = meta["pts"]["mouth"], meta["pts"]["wall"]
    if m[2] <= 0 or w[2] <= 0:
        return
    a = min(1, (t - S.T_CLAP - 0.15) / 0.25) * min(1, (S.T_BACK + 0.8 - t) / 0.3)
    x, y = (m[0] * 0.45 + w[0] * 0.55) * W + 150, (m[1] * 0.45 + w[1] * 0.55) * H
    c.push_group()
    tb.rrect(c, x - 175, y - 42, 350, 84, 40)
    tb.fs(c, rgb("#0d2830"), 5, rgb("#7ff0ff"))
    tb.outlined_text(c, "SOUND: 343 m/s", x, y + 2, 44, rgb("#bff6ff"), INK, 6)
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
    c.restore()
    if not frozen:
        echo_words(c, t, meta)
        wave_label(c, t, meta)
        bubbles(c, t, meta)
    for k, (txt, hot) in NARR.items():
        F.narr_caption(c, txt, S.START[k], V.dur[k], t, hot=hot, until=3.2 if k == "n1" else T_FREEZE, y=230)
    F.flash(c, t, S.T_DROP, 0.25, 0.35, (1, 0.9, 0.6))
    if frozen:
        F.flash(c, t, T_FREEZE, 0.22, 0.85)
        if t >= T_LOGO:
            k = (t - T_LOGO) / 0.3
            tb.ribbon(c, "TaleBros", W / 2, 1560, rgb("#d8322a"), 120, k)
            if t > T_LOGO + 0.2:
                tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 1705, 54, rgb("#ffd23a"), INK, 12)
    F.vignette(c, 0.45)
    return surf


# ------------------------------------------------------------------ sound
V_ECHO_DUR = {}
for _clip, *_ in S.ECHOES:
    V_ECHO_DUR[_clip] = V.dur.get(_clip) or json.load(open(os.path.join(HERE, "vo", "durations.json")))[_clip]


def fft_conv(x, ir):
    n = len(x) + len(ir) - 1
    nf = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[:n].astype(np.float32)


def cave_ir(decay=1.6, seed=3):
    rng = np.random.default_rng(seed)
    x = tt(decay * 1.5)
    ir = rng.standard_normal(len(x)).astype(np.float32) * np.exp(-x * 6.9 / decay)
    ir = np.convolve(ir, np.ones(6) / 6, "same")          # darker tail
    ir[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    return ir / np.sqrt(np.sum(ir ** 2)) * 0.35


def mix():
    n = int((END + 0.3) * SR)
    t_ = np.arange(n) / SR
    voice = V.track(n)
    ir = cave_ir()
    wet = fft_conv(voice, ir)[:n]
    fx = F.Sfx(n, seed=5)
    # echoes: darker, softer copies with a long cave tail
    ech = np.zeros(n, np.float32)
    for clip, t0, g, _ in S.ECHOES:
        a = F.load(os.path.join(HERE, "vo", clip + ".wav"))
        a = np.convolve(a, np.ones(5 if g > 0.4 else 9) / (5 if g > 0.4 else 9), "same")
        s = ech[int(t0 * SR):int(t0 * SR) + len(a)]
        s += a[:len(s)] * g * (1.15 if clip in ("e_smart", "e_bro") else 1.0)
    ech = ech + fft_conv(ech, cave_ir(2.4, 9))[:n] * 1.6
    # room tone: low cave wind + distant drips
    wind = fx.lp(fx.noise(n / SR), 400) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.13 * t_))
    fx.put(0, wind, 0.6)
    rng = np.random.default_rng(11)
    for td in np.cumsum(rng.uniform(1.2, 2.6, 30)):
        if td < END:
            x = tt(0.12)
            f = rng.uniform(900, 1500)
            drip = np.sin(2 * np.pi * (f + 1400 * np.exp(-x * 40)) * x) * np.exp(-x * 35)
            fx.put(td, drip, 0.05)
            fx.put(td + 0.31, drip * 0.4, 0.04)
    for t0 in (3.2, 4.5, 6.1, 8.1, 10.3, 14.2, 16.0, 19.8, 21.5, 23.3, 25.3, 27.3):   # soft whooshes on the cuts
        fx.whoosh(t0 - 0.15, 0.35, 0.12)
    for k in range(4):  # Rex stomps
        fx.thud(12.55 + k * 0.31, 0.5)
    for t0 in (8.2, 12.7):  # dust trickles off the ceiling
        fx.put(t0 + 0.2, fx.lp(fx.noise(0.8), 3) * np.exp(-tt(0.8) * 4), 0.06)
    # the clap and its echo
    clap = fx.lp(fx.noise(0.09), 2) * np.exp(-tt(0.09) * 60)
    fx.put(S.T_CLAP, clap, 0.8)
    clap_e = np.convolve(clap, np.ones(6) / 6, "same")
    fx.put(S.T_BACK, clap_e, 0.45)
    fx.put(S.T_BACK + 0.5, clap_e, 0.18)
    fx.bell(S.T_HIT, 1760, 0.06, 0.5)                      # little ping where the wave hits the wall
    x = tt(0.5)
    fx.put(S.T_CLAP + 0.1, np.sin(2 * np.pi * (300 + 600 * x) * x) * np.exp(-x * 3) * np.sin(np.pi * x / 0.5), 0.05)
    fx.boom(S.T_DROP, 0.5, 55)
    fx.whoosh(28.85, 0.3, 0.45)                             # whip pan
    xs = tt(0.35)                                            # record scratch on the freeze
    fx.put(T_FREEZE, fx.lp(fx.noise(0.35), 2) * np.sin(2 * np.pi * (14 * xs ** 0.5)) * np.exp(-xs * 4), 0.55)
    fx.logo(T_LOGO)
    # music: "two faced" (odd episode), drop on the cave's SMART... ; stays low under the echoes
    music = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, S.T_DROP)
    gain = np.where(t_ < S.T_DROP, 0.2, 0.5)
    gain = np.where((t_ > 3.2) & (t_ < 14.6), 0.11, gain)
    gain *= np.clip(t_ / 0.5, 0, 1) * np.clip((T_FREEZE + 0.05 - t_) / 0.08, 0, 1)
    out = voice + wet * 0.5 + ech + music * gain * F.duck_curve(voice + ech) + fx.out
    return F.master(out)


if __name__ == "__main__":
    F.main(frame, mix, END, OUT)
