#!/usr/bin/env python3
"""Animated 9:16 loop background for the TikTok accounts (profile video / backdrop): burgundy with drifting glows, flowing
cream waves, rising sparkles, a ring of dots turning around the account logo and the @handle. Seamless 8 s loop.
Usage: python3 tools_bg.py out_dir   -> BG_lanzowav_9x16.mp4 / BG_astre_9x16.mp4 (+ _poster.png)"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import typo

W, H, FPS, DUR = 1080, 1920, 30, 8.0
N = int(FPS * DUR)
BURG, CREAM = typo.BURG, typo.CREAM
TAU = 2 * math.pi


def radial(size, color, peak):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.hypot(x - size / 2, y - size / 2) / (size / 2)
    a = np.clip(1 - r, 0, 1) ** 2.2 * peak
    im = Image.new("RGBA", (size, size), color + (0,))
    im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return im


def sparkle(size, color):
    """4-point sparkle on transparent."""
    im = Image.new("L", (size * 2, size * 2), 0)
    d = ImageDraw.Draw(im)
    c = size
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        r = size if i % 2 == 0 else size * 0.16
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=255)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    out = Image.new("RGBA", im.size, color + (0,))
    out.putalpha(im)
    return out


def render(path, handle, logo_path, logo_w):
    typo.LOGO = logo_path
    rng = np.random.default_rng(7)
    glow = radial(1300, CREAM, 0.20)
    halo = radial(1100, CREAM, 0.30)
    sp_cache = {s: sparkle(s, CREAM) for s in (8, 12, 18, 26, 36)}
    sparks = [dict(x=rng.uniform(0, W), y0=rng.uniform(0, H + 200), k=int(rng.choice([1, 1, 2])),
                   s=int(rng.choice(list(sp_cache))), ph=rng.uniform(0, 1), m=int(rng.choice([1, 2, 3])),
                   drift=rng.uniform(15, 60) * rng.choice([-1, 1])) for _ in range(46)]
    waves = [dict(amp=rng.uniform(50, 150), wl=rng.uniform(700, 1500), y=H * (0.1 + 0.8 * i / 9), cyc=int(rng.choice([1, 2, -1, -2])),
                  ph=rng.uniform(0, TAU), a=rng.uniform(0.07, 0.17)) for i in range(10)]
    lg = typo.logo(CREAM, logo_w)
    hf = typo.font("serif", 62)
    hw = hf.getlength(handle)
    vign = np.hypot(*(np.mgrid[0:H, 0:W].astype(np.float32) - np.array([H / 2, W / 2], np.float32)[:, None, None]) / np.array([H / 2, W / 2], np.float32)[:, None, None])
    vign = (1 - 0.38 * np.clip(vign, 0, 1.3) ** 2)[..., None]
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                             "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
                            stdin=subprocess.PIPE)
    poster = None
    for fi in range(N):
        u = fi / N                                    # 0..1 over one loop
        base = Image.new("RGBA", (W, H), BURG + (255,))
        # drifting glows on closed loops
        for j, (rx, ry, ph, sc) in enumerate([(260, 380, 0.0, 1.0), (330, 300, 0.33, 0.8), (200, 450, 0.66, 0.9)]):
            cx = W / 2 + rx * math.cos(TAU * (u + ph)); cy = H / 2 + ry * math.sin(TAU * (u + ph) * (1 if j != 1 else -1))
            g = glow.resize((int(1300 * sc), int(1300 * sc)))
            base.alpha_composite(g, (int(cx - g.width / 2), int(cy - g.height / 2)))
        # flowing waves
        wl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(wl)
        xs = np.arange(-20, W + 40, 12)
        for w in waves:
            ys = w["y"] + w["amp"] * np.sin(TAU * xs / w["wl"] + w["ph"] + TAU * w["cyc"] * u) + 0.4 * w["amp"] * np.sin(TAU * xs / (w["wl"] * 0.43) - TAU * w["cyc"] * u * 2)
            d.line(list(zip(xs.tolist(), ys.tolist())), fill=CREAM + (int(255 * w["a"]),), width=4, joint="curve")
        base.alpha_composite(wl.filter(ImageFilter.GaussianBlur(1.2)))
        # centre halo pulse + logo
        pul = 0.5 + 0.5 * math.sin(TAU * u)
        hs = int(1100 * (0.92 + 0.12 * pul))
        hh = halo.resize((hs, hs))
        ha = hh.copy(); ha.putalpha(hh.getchannel("A").point(lambda v: int(v * (0.55 + 0.45 * pul))))
        base.alpha_composite(ha, (W // 2 - hs // 2, H // 2 - 60 - hs // 2))
        # ring of dots turning (one dot step per loop -> seamless)
        ring = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
        nd = 36
        for i in range(nd):
            a = TAU * (i + u) / nd
            rr = 500 + 14 * math.sin(TAU * (2 * i / nd + u))
            x, y = W / 2 + rr * math.cos(a), H / 2 - 60 + rr * 0.62 * math.sin(a) + 0 * rr
            s = 3 + 3.5 * (0.5 + 0.5 * math.sin(TAU * (3 * i / nd - u)))
            rd.ellipse([x - s, y - s, x + s, y + s], fill=CREAM + (int(230 * (0.4 + 0.6 * (0.5 + 0.5 * math.sin(TAU * (i / nd * 2 + u)))) ),))
        base.alpha_composite(ring)
        # sparkles rising with wrap
        for s in sparks:
            y = (s["y0"] - H * 1.1 * s["k"] * u) % (H + 200) - 100
            x = s["x"] + s["drift"] * math.sin(TAU * u)
            tw = 0.5 + 0.5 * math.sin(TAU * (s["m"] * u + s["ph"]))
            sp = sp_cache[s["s"]]
            sa = sp.copy(); sa.putalpha(sp.getchannel("A").point(lambda v, t=tw: int(v * (0.25 + 0.75 * t))))
            base.alpha_composite(sa, (int(x - sp.width / 2), int(y - sp.height / 2)))
        # logo + handle
        sc = 1 + 0.018 * math.sin(TAU * u)
        l2 = lg.resize((int(lg.width * sc), int(lg.height * sc)), Image.LANCZOS)
        base.alpha_composite(l2, (int(W / 2 - l2.width / 2), int(H / 2 - 60 - l2.height / 2)))
        hl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        typo.paste(hl, handle, "serif", 62, CREAM, W / 2 - hw / 2, H / 2 + 230, alpha=0.9)
        base.alpha_composite(hl)
        arr = np.asarray(base.convert("RGB"), dtype=np.float32) * vign
        frame = np.clip(arr, 0, 255).astype(np.uint8)
        if fi == N // 3:
            poster = Image.fromarray(frame)
        proc.stdin.write(frame.tobytes())
        if fi % 60 == 0:
            print(os.path.basename(path), fi, "/", N, flush=True)
    proc.stdin.close(); proc.wait()
    poster.save(path.replace(".mp4", "_poster.png"))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    render(os.path.join(out, "BG_lanzowav_9x16.mp4"), "@lanzowavvvvv_", os.path.join(typo.HERE, "assets", "logo_lanzowavvvv.png"), 760)
    render(os.path.join(out, "BG_astre_9x16.mp4"), "@lyriclooppp_", typo.ASTRE_MASK, 760)
