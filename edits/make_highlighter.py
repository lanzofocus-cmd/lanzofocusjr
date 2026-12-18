#!/usr/bin/env python3
"""Edits in the user's style: 1:1 (square, the user's rule) by default, true 60 fps, beat-synced.

Card types: "paper" = textured paper with lime highlighter bars that are EMPTY at first (the user's favourite hook);
"photo" = a motivational photo (centre-cropped to the frame) with white italic text. On both, one word pops in on
every beat of the song, always centred in the middle of the frame. Cards cut on the half beat before their first word. Camera: slow eased push + drift + tilt,
a smooth kick on every beat, whip transitions with real (rendered) motion blur, lens-blurred edges.

usage: python3 edits/make_highlighter.py out.mp4 [song=twofaced] [paper_photo.jpg]   (LF_FORMAT=9:16 for vertical)
With a paper photo (e.g. a watermark-free Pinterest texture the user chose) it replaces the generated paper.
Edit CARDS below for new quotes (each line becomes one highlighter bar).
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
SONG = sys.argv[2] if len(sys.argv) > 2 else "twofaced"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONGS = {"twofaced": (os.path.join(ROOT, "video/assets/music_twofaced.m4a"), 27.67, 73.7),
         "vyzee": (os.path.join(ROOT, "video/assets/music.m4a"), 4.41, 102.6)}
MUSIC, DROP, BPM = SONGS[SONG]
B = 60.0 / BPM            # one beat in seconds
LEAD = 0.5 * B            # video starts half a beat before the drop: empty bars, then the first word ON the drop
FORMAT = os.environ.get("LF_FORMAT", "1:1")
W, H = (1080, 1920) if FORMAT == "9:16" else (1080, 1080)
FPS = 60
D = 1.35                  # doc pixels per output pixel (text stays crisp when the camera pushes in)
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
WATERMARK = "@lanzofocus"
FONT_PX = 86

IMG = os.path.join(ROOT, "edits/images")
CARDS = [  # first word lands on beat `beat`, one word per beat; card ends at `end` (beats)
    dict(lines=["You only fail", "when you stop trying."], beat=0, end=7.5, tilt=0.0,
         cam=dict(z=(1.02, 1.09), r=(-0.8, 0.4), c=((0, 0), (0, 0)))),
    dict(lines=["Your limits", "only exist", "in your mind."], beat=8, end=15.5, tilt=0.0, photo=f"{IMG}/chess_49.jpg",
         focus=0.40, cam=dict(z=(1.03, 1.10), r=(0.6, -0.3), c=((0, 0), (0, 0)))),
    dict(lines=["So keep", "going."], beat=16, end=21.0, tilt=0.0, photo=f"{IMG}/alone_92.jpg",
         focus=0.5, cam=dict(z=(1.03, 1.12), r=(-0.5, 0.3), c=((0, 0), (0, 0)))),
]
FADE_BEATS = 1.0          # fade to black over the last beat of the last card
TOTAL = LEAD + CARDS[-1]["end"] * B


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def back_out(x, s=2.2):
    x = min(1.0, max(0.0, x)) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


# ------------------------------------------------------------------ paper (static, big, generated once)
rng = np.random.default_rng(7)
DW, DH = int((W + 670) * D), int((H + 780) * D)     # doc extent in pixels (covers zoom-outs and tilts)


def blurred_noise(scale, sigma):
    n = rng.normal(0, 1, (DH // scale + 2, DW // scale + 2)).astype(np.float32)
    im = Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma))
    return (np.asarray(im.resize((DW, DH), Image.BICUBIC), np.float32) - 128) / 40


def make_paper():
    """Close-up paper: dense tangled fibres (height map) lit from the top-left, so every fibre has a light and a
    shadow side, plus fine grain and soft blotches. Light warm grey like the user's edits."""
    hmap = Image.new("L", (DW, DH), 128)
    hd = ImageDraw.Draw(hmap)
    n = int(DW * DH / (9 * D * D * 9) * 2.2)
    xs, ys = rng.uniform(0, DW, n), rng.uniform(0, DH, n)
    ang, ln = rng.uniform(0, 2 * math.pi, n), rng.uniform(3.5, 10, n) * D
    curl = rng.normal(0, 0.9, n)
    tone = rng.choice([70, 90, 165, 185, 200], n)
    for x, y, a, L, c, v in zip(xs, ys, ang, ln, curl, tone):
        pts = [(x + L * k / 5 * math.cos(a + c * k / 5), y + L * k / 5 * math.sin(a + c * k / 5)) for k in range(6)]
        hd.line(pts, fill=int(v), width=1)
    h = np.asarray(hmap.filter(ImageFilter.GaussianBlur(0.65 * D)), np.float32) / 255
    h += 0.25 * blurred_noise(2, 1) * 0.1
    gy, gx = np.gradient(h)
    shade = (-gx * 0.7 - gy * 0.7) * 7.0                  # light from the top-left
    lum = 1 + shade + 0.03 * blurred_noise(24, 4) + 0.025 * rng.normal(0, 1, (DH, DW)).astype(np.float32)
    lum += (h - 0.5) * 0.10
    base = np.array([184, 182, 178], np.float32)
    img = base[None, None, :] * lum[..., None]
    return img.clip(0, 255).astype(np.uint8)


def photo_paper(path):
    """A real paper photo as the background: cover-scaled to the doc, brightness matched to the edit's light grey."""
    im = Image.open(path).convert("RGB")
    sc = max(DW / im.width, DH / im.height)
    im = im.resize((int(im.width * sc + 1), int(im.height * sc + 1)), Image.LANCZOS)
    l, t = (im.width - DW) // 2, (im.height - DH) // 2
    a = np.asarray(im.crop((l, t, l + DW, t + DH)), np.float32)
    g = a.mean(2, keepdims=True)
    tex = (g - g.mean()) * 1.15                      # keep (slightly boost) the paper's own texture
    mean = a.reshape(-1, 3).mean(0)
    target = mean * (184.0 / mean.mean())             # keep the photo's own tint, brightness like the user's edits
    return (target[None, None, :] + tex).clip(0, 255).astype(np.uint8)


def photo_bg(path, focus=0.5):
    """A motivational photo: covers the visible frame (+15 % for camera moves), crop centred at `focus` (0 top, 1 bottom);
    the rest of the doc is a blurred, enlarged copy so tilts/whips never show an edge."""
    im = Image.open(path).convert("RGB")
    vw, vh = int(W * 1.15 * D), int(H * 1.15 * D)
    sc = max(vw / im.width, vh / im.height)
    big = im.resize((int(im.width * sc + 1), int(im.height * sc + 1)), Image.LANCZOS)
    t = int(max(0, min(big.height - vh, focus * big.height - vh / 2)))
    l = (big.width - vw) // 2
    view = big.crop((l, t, l + vw, t + vh))
    sc2 = max(DW / im.width, DH / im.height)
    back = im.resize((int(im.width * sc2 + 1), int(im.height * sc2 + 1)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(25 * D))
    back = back.crop(((back.width - DW) // 2, (back.height - DH) // 2, (back.width - DW) // 2 + DW, (back.height - DH) // 2 + DH))
    back.paste(view, ((DW - vw) // 2, (DH - vh) // 2))
    return back


PAPER_PHOTO = os.environ.get("LF_PAPER") or (sys.argv[3] if len(sys.argv) > 3 else "")
_paper = None


def paper():
    global _paper
    if _paper is None:
        _paper = Image.fromarray(photo_paper(PAPER_PHOTO) if PAPER_PHOTO else make_paper())
    return _paper

# ------------------------------------------------------------------ per-card layers (bars + word masks)
font_paper = ImageFont.truetype(SERIF, int(FONT_PX * D))
font_photo = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-SemiBoldItalic.otf", int(78 * D))  # like the user's photo edits
LINE_GAP = 112  # output px between line centres


def bar_mask(w, h):
    """Lime highlighter stroke: ragged top/bottom edges, streaky texture, uneven ends."""
    xs = np.arange(w)
    def edge(seed):
        r = np.random.default_rng(seed)
        e = np.interp(xs, np.linspace(0, w, max(3, w // 40)), r.normal(0, 1, max(3, w // 40)))
        return e * 0.9 * D + r.normal(0, 0.25, w)
    top, bot = edge(int(w) % 97) + 2 * D, h - 2 * D + edge(int(w) % 89 + 5)
    yy = np.arange(h)[:, None]
    a = np.clip(np.minimum(yy - top[None, :], bot[None, :] - yy) / (1.3 * D), 0, 1)
    streak = 0.9 + 0.1 * np.interp(np.arange(h), np.linspace(0, h, 12), np.random.default_rng(3).normal(0, 1, 12))[:, None]
    a *= streak.clip(0.75, 1)
    ends = np.clip(np.minimum(xs, w - 1 - xs) / (2 * D), 0, 1)
    a *= ends[None, :]
    return a.astype(np.float32)


class Card:
    def __init__(self, cfg):
        self.cfg = cfg
        self.photo = "photo" in cfg
        font = font_photo if self.photo else font_paper
        self.bg = photo_bg(cfg["photo"], cfg.get("focus", 0.5)) if self.photo else paper()
        widths = [font.getlength(l) / D for l in cfg["lines"]]
        n = len(cfg["lines"])
        ys = [(i - (n - 1) / 2) * LINE_GAP for i in range(n)]
        # layout like the user's edits: last line starts further left and its bar runs off the left edge
        xs = [-w / 2 for w in widths]  # every line centred, like the user's edits
        self.box = (-760, min(ys) - 90, 760, max(ys) + 90)  # overlay region in output px around doc centre
        bw, bh = int((self.box[2] - self.box[0]) * D), int((self.box[3] - self.box[1]) * D)
        self.bars = np.zeros((bh, bw), np.float32)
        self.words = []  # (beat, mask(L, doc px), x, y) in overlay px
        beat = cfg["beat"]
        for i, (line, w, x, y) in enumerate(zip(cfg["lines"], widths, xs, ys)):
            left = x - 26
            right = x + w + 26
            mh = int(100 * D)
            m = bar_mask(int((right - left) * D), mh)
            px, py = int((left - self.box[0]) * D), int((y - 50 - self.box[1]) * D)
            reg = self.bars[py:py + mh, px:px + m.shape[1]]
            if not self.photo:  # photo cards: just text, no highlighter
                np.maximum(reg, m[:reg.shape[0], :reg.shape[1]], out=reg)
            cx = x
            for word in line.split(" "):
                ww = font.getlength(word) / D
                bb = font.getbbox(word)
                im = Image.new("L", (int(bb[2] + 8 * D), int(bb[3] + 8 * D)), 0)
                ImageDraw.Draw(im).text((4 * D, 4 * D), word, font=font, fill=255)
                ox = (cx - self.box[0]) * D - 4 * D
                oy = (y - self.box[1]) * D - (font.getmetrics()[0] * 0.72) - 4 * D
                self.words.append((beat, im, ox, oy))
                beat += 1
                cx += ww + font.getlength(" ") / D
        # tilt the whole highlighted block slightly, like a real page
        self.bars_img = Image.fromarray((self.bars * 255).astype(np.uint8))

    def overlay(self, t):
        """(bar alpha L, ink alpha L) for local time t (seconds from the video start)."""
        ink = Image.new("L", self.bars_img.size, 0)
        for beat, im, ox, oy in self.words:
            tw = LEAD + beat * B
            if t < tw:
                continue
            p = (t - tw) / 0.16
            s = 1.0 + 0.28 * (1 - back_out(p))     # pop: overshoots slightly, settles
            a = ease_out((t - tw) / 0.05)
            w2, h2 = max(1, int(im.width * s)), max(1, int(im.height * s))
            imr = im.resize((w2, h2), Image.BICUBIC) if s != 1.0 else im
            if a < 1:
                imr = imr.point(lambda v, a=a: int(v * a))
            cx, cy = ox + im.width / 2, oy + im.height / 2
            ink.paste(imr, (int(round(cx - w2 / 2)), int(round(cy - h2 / 2))), imr)
        rot = self.cfg["tilt"]
        return self.bars_img.rotate(rot, Image.BICUBIC), ink.rotate(rot, Image.BICUBIC)


CARD_OBJS = [Card(c) for c in CARDS]

# ------------------------------------------------------------------ camera + compositing
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rad = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * (0.42 if H > W else 0.62))) ** 2)
LENS = np.clip((rad - 0.5) / 0.55, 0, 1)[..., None] ** 1.3   # blurry, darker edges (like a lens close-up)
WM = Image.new("L", (W, H), 0)
ImageDraw.Draw(WM).text((W * 0.5, H * 0.585 if H > W else H / 2 + 250), WATERMARK, font=ImageFont.truetype(SERIF, 30), fill=255, anchor="mm")
WM = np.asarray(WM, np.float32)[..., None] / 255
beats_t = [LEAD + c["beat"] * B + k * B for c in CARDS for k in range(sum(len(l.split()) for l in c["lines"]))]


def card_at(t):
    for i, c in enumerate(CARDS):
        st = 0.0 if i == 0 else LEAD + c["beat"] * B - 0.5 * B
        en = LEAD + c["end"] * B if i == len(CARDS) - 1 else LEAD + CARDS[i + 1]["beat"] * B - 0.5 * B
        if st <= t < en or (i == len(CARDS) - 1 and t >= st):
            return i, st, en
    return len(CARDS) - 1, 0, TOTAL


WHIP = 0.22  # seconds of whip at each card change (out of the old card, into the new one)


def camera(t):
    i, st, en = card_at(t)
    cam = CARDS[i]["cam"]
    p = ease_io((t - st) / max(0.1, en - st))
    z = cam["z"][0] + (cam["z"][1] - cam["z"][0]) * p
    r = cam["r"][0] + (cam["r"][1] - cam["r"][0]) * p
    cx = cam["c"][0][0] + (cam["c"][1][0] - cam["c"][0][0]) * p
    cy = cam["c"][0][1] + (cam["c"][1][1] - cam["c"][0][1]) * p
    if i < len(CARDS) - 1 and t > en - WHIP:        # whip out: fast push + spin
        q = ((t - (en - WHIP)) / WHIP) ** 2
        z *= 1 + 0.55 * q; r += 7 * q
    if i > 0 and t < st + WHIP:                     # whip in: arrive from a zoomed, spun view and settle
        q = 1 - ease_out((t - st) / WHIP)
        z *= 1 + 0.4 * q; r -= 7 * q
    kick = 0.0
    for bt in beats_t:
        dt = t - bt
        if 0 <= dt < 1.2:
            att = ease_io(dt / 0.045)
            kick = max(kick, att * math.exp(-max(0, dt - 0.045) / 0.18))
    z *= 1 + (0.035 if abs(t - LEAD) < 1.0 else 0.016) * kick
    return i, z, r, cx, cy


def affine(z, r, cx, cy, ox=0.0, oy=0.0):
    """PIL affine coefficients mapping output pixels -> doc pixels (layer origin ox, oy in doc px)."""
    a = math.radians(r)
    ca, sa = math.cos(a), math.sin(a)
    k = D / z
    # doc = R(r) * ((X - W/2, Y - H/2) * k) + centre
    dcx, dcy = DW / 2 + cx * D - ox, DH / 2 + cy * D - oy
    return (ca * k, -sa * k, dcx - ca * k * W / 2 + sa * k * H / 2,
            sa * k, ca * k, dcy - sa * k * W / 2 - ca * k * H / 2)


YELLOW = np.array([214, 222, 30], np.float32)
INK = np.array([22, 22, 24], np.float32)


def render_sub(t):
    i, z, r, cx, cy = camera(t)
    card = CARD_OBJS[i]
    img = np.asarray(card.bg.transform((W, H), Image.AFFINE, affine(z, r, cx, cy), Image.BICUBIC), np.float32)
    bars, ink = card.overlay(t)
    ox = DW / 2 + card.box[0] * D
    oy = DH / 2 + card.box[1] * D
    A = affine(z, r, cx, cy, ox, oy)
    ba = np.asarray(bars.transform((W, H), Image.AFFINE, A, Image.BICUBIC), np.float32)[..., None] / 255
    ia = np.asarray(ink.transform((W, H), Image.AFFINE, A, Image.BICUBIC), np.float32)[..., None] / 255
    if card.photo:  # white italic text with a soft dark shadow so it reads on any photo
        sh = ink.filter(ImageFilter.GaussianBlur(7 * D)).transform((W, H), Image.AFFINE, A, Image.BICUBIC)
        sa = np.asarray(sh, np.float32)[..., None] / 255
        img = img * (1 - 0.75 * np.clip(sa * 1.6, 0, 1))
        return img * (1 - ia) + 250.0 * ia
    tex = img.mean(2, keepdims=True) / 180.0
    img = img * (1 - ba * 0.92) + YELLOW * (0.70 + 0.30 * tex) * ba * 0.92
    img = img * (1 - ia) + INK * ia
    return img


def render_frame(fi):
    t = fi / FPS
    # motion blur: average sub-frames over a 180-degree shutter; more during whips
    i, st, en = card_at(t)
    fast = (i < len(CARDS) - 1 and t > en - WHIP - 0.02) or (i > 0 and t < st + WHIP + 0.02)
    n = 8 if fast else 3
    acc = None
    for k in range(n):
        s = render_sub(t + (k / n) * 0.5 / FPS)
        acc = s if acc is None else acc + s
    img = acc / n
    small = Image.fromarray(img.clip(0, 255).astype(np.uint8)).resize((W // 2, H // 2), Image.BILINEAR)
    acc = np.zeros((H // 2, W // 2, 3), np.float32)
    for k in range(7):  # radial (zoom) blur: average of slightly enlarged copies around the centre
        sc = 1 + 0.012 * k
        acc += np.asarray(small.transform(small.size, Image.AFFINE, (1 / sc, 0, W / 4 * (1 - 1 / sc), 0, 1 / sc, H / 4 * (1 - 1 / sc)), Image.BILINEAR), np.float32)
    blur = np.asarray(Image.fromarray((acc / 7).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    img = img * (1 - LENS) + blur * LENS
    if CARD_OBJS[i].photo:
        img *= 1 - 0.3 * LENS                # photos: soft dark vignette
    else:
        img += (225 - img) * 0.35 * LENS     # paper: lighter, swirly edges like the user's paper shots
    img = img * (1 - WM * 0.33) + 235 * WM * 0.33
    if t >= LEAD:   # white hit on the drop
        img += (255 - img) * 0.32 * math.exp(-(t - LEAD) / 0.11)
    fade = ease_io((t - (TOTAL - FADE_BEATS * B)) / (FADE_BEATS * B))
    img *= 1 - fade
    return img.clip(0, 255).astype(np.uint8).tobytes()


if __name__ == "__main__":
    import multiprocessing as mp
    nframes = int(round(TOTAL * FPS))
    tmp = OUT + ".silent.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high", "-pix_fmt", "yuv420p",
                            "-g", str(FPS * 2), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", tmp],
                           stdin=subprocess.PIPE)
    with mp.get_context("fork").Pool(os.cpu_count()) as pool:
        for k, fr in enumerate(pool.imap(render_frame, range(nframes), chunksize=4)):
            enc.stdin.write(fr)
            if k % 120 == 0:
                print(f"frame {k}/{nframes}", flush=True)
    enc.stdin.close(); enc.wait()
    start = DROP - LEAD
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-ss", f"{start:.3f}", "-t", f"{TOTAL:.3f}", "-i", MUSIC,
                    "-filter_complex", f"[1:a]afade=t=out:st={TOTAL - 1.2:.3f}:d=1.2,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "44100",
                    "-movflags", "+faststart", "-shortest", OUT], check=True)
    os.remove(tmp)
    print("done", OUT, f"{TOTAL:.2f}s")
