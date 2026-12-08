#!/usr/bin/env python3
"""16:9 animated 'logo in space' loop for the TikTok accounts: parallax stars, drifting burgundy/cream nebula, a lit planet,
shooting stars, orbit rings and the account logo floating with a light sweep. Seamless 10 s loop, no text.
Usage: python3 tools_bg_space.py out_dir  -> SPACE_lanzowav_16x9.mp4 (burgundy nebula + planet) / WARP_astre_16x9.mp4 (indigo hyperspace) (+ _poster.png)"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import typo

W, H, FPS, DUR = 1920, 1080, 30, 10.0
N = int(FPS * DUR)
TAU = 2 * math.pi
BURG, CREAM = np.array(typo.BURG, np.float32), np.array(typo.CREAM, np.float32)


def periodic_noise(w, h, sigma, seed):
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    f *= np.exp(-(fx ** 2 + fy ** 2) * (sigma ** 2) * 2 * math.pi ** 2)
    n = np.real(np.fft.ifft2(f))
    n = (n - n.min()) / (n.max() - n.min() + 1e-9)
    return n.astype(np.float32)


def glow_sprite(size, peak, power=2.4):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    r = np.hypot(x - size / 2, y - size / 2) / (size / 2)
    return (np.clip(1 - r, 0, 1) ** power * peak)


def star_sprite(s):
    im = Image.new("L", (s * 2 + 2, s * 2 + 2), 0); d = ImageDraw.Draw(im); c = s + 1
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2; r = s if i % 2 == 0 else s * 0.14
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=255)
    return im.filter(ImageFilter.GaussianBlur(0.7))


def render(path, logo_path, logo_w):
    typo.LOGO = logo_path
    rng = np.random.default_rng(11)
    TW = W // 4
    nb = [(periodic_noise(W, H, sg, 10 + i), periodic_noise(W, H, sg, 20 + i)) for i, sg in enumerate((60, 34, 110))]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vign = (1 - 0.55 * np.clip(np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)), 0, 1.4) ** 2.2)[..., None]
    base0 = np.zeros((H, W, 3), np.float32) + np.array([14, 3, 5], np.float32)
    # star layers: (count, tile width, shift per loop, size range, brightness)
    layers = []
    for cnt, tile, k, smin, smax, br in [(190, W // 4, 1, 1, 2, 0.5), (110, W // 2, 1, 2, 3, 0.75), (46, W, 1, 3, 6, 1.0)]:
        layers.append(dict(tile=tile, shift=tile * k, st=[(rng.uniform(0, tile), rng.uniform(0, H), int(rng.integers(smin, smax + 1)), rng.uniform(0, 1), int(rng.choice([1, 2, 3]))) for _ in range(cnt)], br=br))
    sprites = {s: star_sprite(s) for s in range(1, 10)}
    lg = typo.logo(tuple(int(v) for v in CREAM), logo_w)
    lg_a = lg.getchannel("A")
    halo = glow_sprite(1500, 0.34, 2.0)
    pl_r = 250; plx, ply = 1640, 960
    py, px = np.mgrid[0:pl_r * 2, 0:pl_r * 2].astype(np.float32)
    dd = np.hypot(px - pl_r, py - pl_r) / pl_r
    inside = (dd < 1).astype(np.float32)
    lit = np.clip(((px - pl_r) * -0.62 + (py - pl_r) * -0.78) / pl_r + 0.2, 0, 1)      # light from upper-left
    pl_rgb = (BURG * 0.35 + (CREAM * 0.55) * (lit[..., None] ** 2.2)) * inside[..., None]
    rim = (np.clip(1 - np.abs(dd - 0.985) / 0.03, 0, 1) * lit * inside)[..., None] * CREAM * 0.9
    pl_rgb = pl_rgb + rim
    pl_img = Image.fromarray(np.clip(pl_rgb, 0, 255).astype(np.uint8)).convert("RGBA"); pl_img.putalpha(Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)))
    shoots = [(0.08, 0.30, 0.25, 140, 40), (0.43, 0.15, 0.20, 600, 120), (0.70, 0.22, 0.22, 300, 400)]   # (start u, duration u, ..)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    poster = None
    for fi in range(N):
        u = fi / N
        # nebula (colour clouds drifting in opposite directions, all periodic)
        th = TAU * u
        a, b_, c = [np.cos(th + 2.1 * i) * A + np.sin(th + 2.1 * i) * B for i, (A, B) in enumerate(nb)]
        n = 0.5 + 0.5 * (0.45 * a + 0.35 * b_ + 0.5 * c)
        n = np.clip((n - 0.5) * 2.4, 0, 1)
        arr = base0 + (BURG * 0.70) * (n[..., None] ** 1.3) + (CREAM * 0.07) * (np.clip(n - 0.5, 0, 1)[..., None] * 2.4)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        # halo behind logo
        pul = 0.5 + 0.5 * math.sin(TAU * u)
        h = (halo * (0.65 + 0.35 * pul))
        hl = Image.new("RGBA", (1500, 1500), tuple(int(v) for v in CREAM) + (0,)); hl.putalpha(Image.fromarray((h * 255).astype(np.uint8)))
        img.alpha_composite(hl, (W // 2 - 750, H // 2 - 750))
        # planet
        img.alpha_composite(pl_img, (plx - pl_r, ply - pl_r))
        # stars with parallax and twinkle
        sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for L in layers:
            for (x0, y0, s, ph, m) in L["st"]:
                x = (x0 - L["shift"] * u) % L["tile"]
                tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(TAU * (m * u + ph)))
                al = int(255 * min(1, L["br"] * tw))
                while x < W:
                    sp = sprites[s] if s >= 3 else None
                    if sp is not None:
                        m_ = sp.point(lambda v, q=al: int(v * q / 255))
                        sl.paste((255, 240, 215, 255), (int(x - sp.width / 2), int(y0 - sp.height / 2)), m_)
                    else:
                        ImageDraw.Draw(sl).ellipse([x - s * 0.6, y0 - s * 0.6, x + s * 0.6, y0 + s * 0.6], fill=(255, 238, 210, al))
                    x += L["tile"]
        img.alpha_composite(sl)
        # shooting stars
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for (s0, dur, _, sx, sy) in shoots:
            t = (u - s0) / dur
            if 0 <= t <= 1:
                hx = sx + 1500 * t; hy = sy + 520 * t
                for q in range(26):
                    f = q / 26; tx = hx - 330 * f * (1 - 0.0); ty = hy - 114 * f
                    al = int(255 * (1 - f) ** 1.6 * math.sin(math.pi * min(1, t * 1.05)) )
                    r = 3.2 * (1 - f) + 0.6
                    sd.ellipse([tx - r, ty - r, tx + r, ty + r], fill=(255, 238, 205, al))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(0.8)))
        # orbit rings around the logo (rotating ellipses with a travelling light)
        rg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rg)
        for (rx, ry, tilt, k, a0) in [(780, 190, -14, 1, 0.0), (900, 250, 17, -1, 0.5)]:
            pts = []
            for i in range(0, 361, 4):
                t = math.radians(i)
                ex, ey = rx * math.cos(t), ry * math.sin(t)
                tr = math.radians(tilt)
                pts.append((W / 2 + ex * math.cos(tr) - ey * math.sin(tr), H / 2 + ex * math.sin(tr) + ey * math.cos(tr)))
            rd.line(pts, fill=tuple(int(v) for v in CREAM) + (70,), width=2)
            t = TAU * (k * u + a0)
            ex, ey = rx * math.cos(t), ry * math.sin(t); tr = math.radians(tilt)
            bx, by = W / 2 + ex * math.cos(tr) - ey * math.sin(tr), H / 2 + ex * math.sin(tr) + ey * math.cos(tr)
            for r_, al in [(18, 40), (10, 90), (5, 255)]:
                rd.ellipse([bx - r_, by - r_, bx + r_, by + r_], fill=(255, 240, 215, al))
        img.alpha_composite(rg.filter(ImageFilter.GaussianBlur(0.6)))
        # floating logo: bob, tiny tilt, light sweep through the letters
        bob = 16 * math.sin(TAU * u); tilt = 1.8 * math.sin(TAU * u + 1.0); sc = 1 + 0.015 * math.sin(TAU * u * 2)
        l2 = lg.resize((int(lg.width * sc), int(lg.height * sc)), Image.LANCZOS).rotate(tilt, resample=Image.BICUBIC, expand=True)
        sw = np.zeros((l2.height, l2.width), np.float32)
        gx = np.arange(l2.width)[None, :] - (-0.3 + 1.6 * ((u * 2) % 1.0)) * l2.width
        sw = np.exp(-(gx / (0.06 * l2.width)) ** 2) * np.ones((l2.height, 1), np.float32)
        lt = np.asarray(l2, np.float32).copy()
        lt[..., :3] = np.clip(lt[..., :3] + sw[..., None] * 90, 0, 255)
        l2 = Image.fromarray(lt.astype(np.uint8), "RGBA")
        pad = 60
        al_pad = Image.new("L", (l2.width + 2 * pad, l2.height + 2 * pad), 0); al_pad.paste(l2.getchannel("A"), (pad, pad))
        gl = Image.new("RGBA", al_pad.size, (255, 226, 180, 0)); gl.putalpha(al_pad.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6)))
        pos = (int(W / 2 - l2.width / 2), int(H / 2 - l2.height / 2 + bob))
        img.alpha_composite(gl, (pos[0] - pad, pos[1] - pad)); img.alpha_composite(l2, pos)
        out = np.asarray(img.convert("RGB"), np.float32) * vign
        frame = np.clip(out, 0, 255).astype(np.uint8)
        if fi == int(N * 0.31): poster = Image.fromarray(frame)
        proc.stdin.write(frame.tobytes())
        if fi % 60 == 0: print(os.path.basename(path), fi, "/", N, flush=True)
    proc.stdin.close(); proc.wait()
    poster.save(path.replace(".mp4", "_poster.png"))


def render_warp(path, logo_path, logo_w):
    """ASTRE identity: midnight-indigo hyperspace - stars streak out of the centre, a constellation drifts, a starburst turns behind the logo."""
    typo.LOGO = logo_path
    rng = np.random.default_rng(5)
    IND = np.array([16, 20, 70], np.float32); VIO = np.array([70, 40, 130], np.float32); GOLD = np.array([255, 233, 180], np.float32)
    nb = [(periodic_noise(W, H, sg, 40 + i), periodic_noise(W, H, sg, 50 + i)) for i, sg in enumerate((70, 40, 120))]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2, H / 2 - 20
    rr_ = np.hypot((xx - cx) / (W / 2), (yy - cy) / (H / 2))
    vign = (1 - 0.6 * np.clip(rr_, 0, 1.5) ** 2.4)[..., None]
    base0 = np.zeros((H, W, 3), np.float32) + np.array([3, 4, 16], np.float32) + (np.array([14, 18, 60], np.float32) * np.clip(1 - rr_, 0, 1)[..., None] ** 1.6)
    streaks = [dict(a=rng.uniform(0, TAU), p=rng.uniform(0, 1), k=int(rng.choice([1, 1, 2])), w=rng.uniform(1.2, 3.2), tint=rng.uniform(0, 1)) for _ in range(300)]
    pts = [dict(x=rng.uniform(80, W - 80), y=rng.uniform(60, H - 60), rx=rng.uniform(20, 70), ry=rng.uniform(20, 70), ph=rng.uniform(0, TAU), m=int(rng.choice([1, 2, 3]))) for _ in range(30)]
    pts = [p for p in pts if math.hypot(p["x"] - cx, p["y"] - cy) > 330 or abs(p["y"] - cy) > 230]
    lg = typo.logo(tuple(int(v) for v in GOLD), logo_w)
    halo = glow_sprite(1500, 0.38, 1.8)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    poster = None
    for fi in range(N):
        u = fi / N; th = TAU * u
        a, b_, c = [np.cos(th + 2.1 * i) * A + np.sin(th + 2.1 * i) * B for i, (A, B) in enumerate(nb)]
        n = np.clip((0.5 + 0.5 * (0.45 * a + 0.35 * b_ + 0.5 * c) - 0.5) * 2.4, 0, 1)
        arr = base0 + (IND * 0.9) * (n[..., None] ** 1.3) + (VIO * 0.45) * (np.clip(n - 0.45, 0, 1)[..., None] ** 1.2)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        pul = 0.5 + 0.5 * math.sin(TAU * u * 2)
        hl = Image.new("RGBA", (1500, 1500), (170, 160, 255, 0)); hl.putalpha(Image.fromarray((halo * (0.6 + 0.4 * pul) * 255).astype(np.uint8)))
        img.alpha_composite(hl, (int(cx - 750), int(cy - 750)))
        # rotating 8-ray starburst (8-fold symmetric: one eighth turn per loop is seamless)
        sb = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sb)
        for i in range(8):
            ang = TAU * (i / 8 + u / 8)
            L = 1000 if i % 2 == 0 else 620
            wd = 0.020 if i % 2 == 0 else 0.030
            steps = 16
            for q in range(steps):
                r0, r1 = L * q / steps, L * (q + 1) / steps
                w0, w1 = wd * (1 - q / steps), wd * (1 - (q + 1) / steps)
                al = int(120 * (1 - q / steps) ** 1.7)
                sd.polygon([(cx + r0 * math.cos(ang - w0), cy + r0 * math.sin(ang - w0)), (cx + r1 * math.cos(ang - w1), cy + r1 * math.sin(ang - w1)),
                            (cx + r1 * math.cos(ang + w1), cy + r1 * math.sin(ang + w1)), (cx + r0 * math.cos(ang + w0), cy + r0 * math.sin(ang + w0))], fill=(255, 238, 195, al))
        img.alpha_composite(sb.filter(ImageFilter.GaussianBlur(2.5)))
        # warp streaks
        st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sdr = ImageDraw.Draw(st)
        for s_ in streaks:
            t = (u * s_["k"] + s_["p"]) % 1.0
            r1 = 60 + 1250 * t ** 2.1
            ln = 6 + 260 * t ** 2.6
            r0 = max(30, r1 - ln)
            ca, sa = math.cos(s_["a"]), math.sin(s_["a"])
            al = int(255 * min(1, t * 3) * (1 - max(0, (t - 0.9) * 10)))
            col = (255, 240, 205) if s_["tint"] > 0.35 else (190, 200, 255)
            sdr.line([(cx + ca * r0, cy + sa * r0 * 0.9), (cx + ca * r1, cy + sa * r1 * 0.9)], fill=col + (al,), width=max(1, int(s_["w"] * (0.5 + t))))
        img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.7)))
        # constellation: drifting points + lines
        cl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
        P = [(p["x"] + p["rx"] * math.cos(th + p["ph"]), p["y"] + p["ry"] * math.sin(th * 1 + p["ph"])) for p in pts]
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                dd = math.hypot(P[i][0] - P[j][0], P[i][1] - P[j][1])
                if dd < 360:
                    cd.line([P[i], P[j]], fill=(215, 220, 255, int(95 * (1 - dd / 360))), width=1)
        for p, (x, y) in zip(pts, P):
            tw = 0.5 + 0.5 * math.sin(TAU * (p["m"] * u) + p["ph"])
            r = 2.5 + 2.2 * tw
            cd.ellipse([x - r * 2.4, y - r * 2.4, x + r * 2.4, y + r * 2.4], fill=(200, 205, 255, int(40 + 40 * tw)))
            cd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 245, 220, 255))
        img.alpha_composite(cl)
        # expanding ring ripple from the centre
        rp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(rp)
        for off in (0.0, 0.5):
            t = (u + off) % 1.0
            r = 150 + 800 * t
            rd.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], outline=(255, 238, 200, int(150 * (1 - t) ** 1.8)), width=3)
        img.alpha_composite(rp.filter(ImageFilter.GaussianBlur(0.8)))
        # logo: gentle zoom pulse + light sweep
        sc = 1 + 0.03 * math.sin(TAU * u * 2)
        l2 = lg.resize((int(lg.width * sc), int(lg.height * sc)), Image.LANCZOS)
        gx = np.arange(l2.width)[None, :] - (-0.3 + 1.6 * ((u * 2) % 1.0)) * l2.width
        sw = np.exp(-(gx / (0.06 * l2.width)) ** 2) * np.ones((l2.height, 1), np.float32)
        lt = np.asarray(l2, np.float32).copy(); lt[..., :3] = np.clip(lt[..., :3] + sw[..., None] * 90, 0, 255)
        l2 = Image.fromarray(lt.astype(np.uint8), "RGBA")
        pad = 60
        al_pad = Image.new("L", (l2.width + 2 * pad, l2.height + 2 * pad), 0); al_pad.paste(l2.getchannel("A"), (pad, pad))
        gl = Image.new("RGBA", al_pad.size, (190, 190, 255, 0)); gl.putalpha(al_pad.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.7)))
        pos = (int(cx - l2.width / 2), int(cy - l2.height / 2))
        img.alpha_composite(gl, (pos[0] - pad, pos[1] - pad)); img.alpha_composite(l2, pos)
        out = np.asarray(img.convert("RGB"), np.float32) * vign
        frame = np.clip(out, 0, 255).astype(np.uint8)
        if fi == int(N * 0.31): poster = Image.fromarray(frame)
        proc.stdin.write(frame.tobytes())
        if fi % 60 == 0: print(os.path.basename(path), fi, "/", N, flush=True)
    proc.stdin.close(); proc.wait()
    poster.save(path.replace(".mp4", "_poster.png"))


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    render(os.path.join(out, "SPACE_lanzowav_16x9.mp4"), os.path.join(typo.HERE, "assets", "logo_lanzowavvvv.png"), 1000)
    render_warp(os.path.join(out, "WARP_astre_16x9.mp4"), typo.ASTRE_MASK, 900)
