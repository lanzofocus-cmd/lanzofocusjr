"""TaleBros #4 - 3D intro: composite the Cycles frames (from scene.py) with captions, the comedic
freeze-frame ending and the sound mix.

python3 projects/tb04_intro3d/voices.py                  # once: narrator lines
python3 projects/tb04_intro3d/scene.py --pct 50 --samples 20   # ~1 h: 3D frames -> output/tb04_frames/
python3 projects/tb04_intro3d/film.py                     # -> output/TaleBros_04_Intro_3D_9x16.mp4
"""
import json, math, os, sys

import cairo
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import talebros as tb  # noqa: E402
import tbfilm as F  # noqa: E402
from talebros import rgb, back_out, INK  # noqa: E402
from tbfilm import W, H, SR, seg, tt  # noqa: E402

FRAMES = os.path.join(ROOT, "output", "tb04_frames")
OUT = os.path.join(ROOT, "output", "TaleBros_04_Intro_3D_9x16.mp4")
FPS = 30
LAST = 358                 # last rendered 3D frame
T_FREEZE = (LAST + 1) / FPS
T_PRESS = 198 / FPS
T_ALARM = 201 / FPS
T_LOGO = T_FREEZE + 0.95
END = T_FREEZE + 1.75

V = F.Voices(HERE, {"n1": 0.3, "n2": 9.55}, {})
TEXT = {"n1": "These three should never be left alone.", "n2": "And that's why warnings exist."}
ANCH = json.load(open(os.path.join(FRAMES, "anchors.json"))) if os.path.exists(os.path.join(FRAMES, "anchors.json")) else {}
LABELS = {"rex": ("REX", "THE LEADER", "#d8322a"), "theo": ("THEO", "THE BRAIN", "#d9b98c"),
          "jax": ("JAX", "THE PROBLEM", "#f6bb22")}


def load_frame(i, freeze=0.0):
    im = Image.open(os.path.join(FRAMES, f"f{i:04d}.png")).convert("RGB").resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    if freeze:
        im = ImageEnhance.Color(im).enhance(1 + 0.5 * freeze)
        im = ImageEnhance.Contrast(im).enhance(1 + 0.15 * freeze)
    a = np.asarray(im.convert("RGBA"), dtype=np.uint8)[:, :, [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(memoryview(a), cairo.FORMAT_ARGB32, W, H), a


def frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    frozen = t >= T_FREEZE
    idx = LAST if frozen else min(LAST, int(round(t * FPS)))
    img, _keep = load_frame(idx, 1.0 if frozen else 0.0)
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
