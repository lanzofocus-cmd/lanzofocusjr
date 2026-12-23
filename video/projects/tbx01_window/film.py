import os, sys, math, glob
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
import numpy as np, cairo
from PIL import Image
import talebros as tb, tbfilm as F
from talebros import rgb, INK, ease

D = F.json.load(open(os.path.join(HERE, "vo", "durations.json")))
order = ["j1", "j2", "t1", "n1", "n2", "n3", "r1", "j3"]
WHO = dict(j1="jax", j2="jax", t1="theo", n1="narr", n2="narr", n3="narr", r1="rex", j3="jax")
T, t = {}, 0.15
for k in order:
    T[k] = t; t += D[k] + (0.3 if k != "j2" else 0.15)
END = t + 1.6
V = F.Voices(HERE, T, {k: WHO[k] for k in order if WHO[k] != "narr"})
TEXT = dict(j1="Guys! My window has a HOLE in it!", j2="Don't worry. I'll plug it.", t1="Don't. It's supposed to be there.",
            r1="So the hole is keeping us safe?", j3="I was gonna put gum in it.",
            n1="Your airplane window is really three layers. The outer one holds back the cabin pressure.",
            n2="The tiny hole is in the middle one. It lets air slip into the gap, so the outer pane does the hard work.",
            n3="The middle pane waits as a backup. The hole also helps stop fog.")
OUT = os.path.join(ROOT, "output", "tbx01")

def surf(p):
    a = np.array(Image.open(p).convert("RGBA").resize((1080, 1920), Image.LANCZOS))[:, :, [2, 1, 0, 3]].copy()
    return cairo.ImageSurface.create_for_data(a, cairo.FORMAT_ARGB32, 1080, 1920, 4320), a

CACHE = {}
def img(n):
    if n not in CACHE:
        CACHE[n] = surf(os.path.join(OUT, n + ".png"))
    return CACHE[n][0]

def bg(c, n, z=1.0, cx=540, cy=960, dim=0.0):
    c.save(); c.translate(540, 960); c.scale(z, z); c.translate(-cx, -cy)
    c.set_source_surface(img(n), 0, 0); c.paint(); c.restore()
    if dim:
        c.set_source_rgba(0, 0, 0, dim); c.paint()

def bro(c, who, x, y, s, t, **kw):
    c.save(); c.translate(x, y + 4); c.scale(1, 0.18); c.arc(0, 0, 105 * s, 0, 6.3); c.set_source_rgba(0, 0, 0, 0.35); c.fill(); c.restore()
    p = dict(x=x, y=y, s=s, talk=V.talk(who, t), blink=(t + len(who) * 0.7) % 3.1 < 0.1, bob=3 * math.sin(t * 3 + len(who)))
    p.update(kw); tb.draw_bro(c, who, p)

def tag(c, text, x, y, k, col="#ffd23a"):
    if k > 0:
        tb.outlined_text(c, text, x, y, 58 * min(1, k), rgb(col), INK, 14)

def caption(c, k, t):
    t0, d = T[k], D[k]
    if not (t0 <= t < t0 + d + 0.28):
        return
    if WHO[k] == "narr":
        w = TEXT[k].upper().split(); acc = np.cumsum([0] + [len(x) for x in w])
        i = int(np.searchsorted(acc[1:] / acc[-1] * d * 0.96, t - t0)); i = min(i, len(w) - 1)
        a = i // 3 * 3
        lines = " ".join(w[a:i + 1])
        tb.outlined_text(c, lines, 540, 1600, 70 if len(lines) < 22 else 56, (1, 1, 1), INK, 16)
    else:
        tb.outlined_text(c, WHO[k].upper(), 540, 250, 40, rgb("#ffd23a"), INK, 10)
        size = 68; lines = tb.wrap(c, TEXT[k].upper().split(), size, 940)
        for j, ln in enumerate(lines):
            tb.outlined_text(c, " ".join(ln), 540, 340 + j * 80, size, (1, 1, 1), INK, 15)

NCUT = len(glob.glob(os.path.join(OUT, "cut*.png")))

def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1080, 1920); c = cairo.Context(s)
    k = [x for x in order if T[x] <= t + 0.15] or ["j1"]; k = k[-1]; u = max(0, t - T[k]) / D[k]
    if k == "j1":
        bg(c, "close", 1.0 + 0.12 * ease(min(1, u)))
        bro(c, "jax", 235, 1830, 1.9, t, expr="shock", la=20, ra=115, re=-10, look=12)
    elif k == "j2":
        bg(c, "close", 1.15)
        bro(c, "jax", 250, 1830, 1.9, t, expr="grin", la=20, ra=60 + 40 * ease(min(1, u)), re=0, look=12)
    elif k == "t1":
        bg(c, "wide", 1.25, 560, 1000)
        bro(c, "theo", 540, 1800, 2.1, t, expr="skeptical", arms="cross")
    elif k in ("n1", "n2", "n3"):
        st = T["n1"]; f = min(NCUT - 1, int(max(0, t - st) * 30 * 0.7))
        z = 1.0 if k != "n2" else 1.0 + 0.3 * ease(min(1, u * 2))
        bg(c, f"cut{f:03d}", z * (1 + 0.04 * u), 540, 960 + (170 if k == "n2" else 0) * ease(min(1, u * 2)))
        q = (t - st - 2.6) * 4
        if k == "n1":
            tag(c, "3 LAYERS", 540, 300, q)
            tag(c, "OUTER = THE STRONG ONE", 540, 390, (u - 0.55) * 8, "#c9b8ff")
        elif k == "n2":
            tag(c, "BREATHER HOLE", 540, 300, u * 8)
            for i in range(6):
                a = (t * 0.8 + i / 6) % 1
                c.arc(360 + 360 * a, 1330 - 150 * a + 14 * math.sin(a * 9), 9, 0, 6.3)
                c.set_source_rgba(1, 0.85, 0.3, math.sin(a * math.pi)); c.fill()
        else:
            tag(c, "BACKUP PANE", 540, 300, u * 8, "#7fd0ff"); tag(c, "LESS FOG", 540, 390, (u - 0.6) * 8, "#ffffff")
    elif k == "r1":
        bg(c, "wide", 1.2 + 0.1 * u, 520, 1000)
        bro(c, "rex", 540, 1800, 2.1, t, expr="shock", la=20, ra=20)
    else:
        bg(c, "wide", 1.0 + 0.05 * u)
        bro(c, "theo", 215, 1720, 1.25, t, expr="skeptical", arms="cross", look=12)
        bro(c, "rex", 865, 1720, 1.25, t, expr="angry", arms="cross", look=-12)
        bro(c, "jax", 540, 1790, 1.4, t, expr="grin" if u < 1 else "smile", la=20, ra=130, re=-30)
    F.vignette(c, 0.4); caption(c, k, t); F.flash(c, t, T["n1"], 0.25, 0.8)
    F.end_card(c, t, END - 1.2)
    return s

def mix():
    n = int(END * F.SR); v = V.track(n); x = F.Sfx(n)
    for k in ("j1", "t1", "n1", "r1", "j3"):
        x.whoosh(T[k] - 0.15, 0.35, 0.18)
    x.pop(0.1, 0.5); x.boom(T["n1"], 0.5); x.bell(T["n2"], 1100, 0.12); x.logo(END - 1.2)
    m = F.song_at(os.path.join(ROOT, "assets", "music_twofaced.m4a"), n, 27.67, T["j3"])
    return F.master(v * 1.1 + x.out + m * 0.16 * F.duck_curve(v, 0.55))

if __name__ == "__main__":
    F.main(frame, mix, END, os.path.join(ROOT, "output", "TaleBros_Window_Hole_9x16.mp4"))
