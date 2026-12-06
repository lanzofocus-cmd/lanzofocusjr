"""Lyric edit renderer (ASTRÉ).

python3 render_lyrics.py projects/<name> [--preview t1,t2,...] [--jobs 4]

Look: two flat tones that flip on every word, italic serif lyrics typed word by word (each word
pops in), giant retro words, every piece of text wobbling with a wavy edge, a light sheen sweeping
across the big words, single-frame flashes on the beat, film grain + vignette + flicker, a star
intro that spins slowly out of the dark and fills the frame, and a "follow for more" card with
the logo. No blur and no glow on text (crisp).
"""
import sys, os, math, re, subprocess, importlib.util, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
F_SMALL = os.path.join(HERE, "fonts/PlayfairDisplay-Italic.ttf")   # weight axis -> 900 (Black Italic)
F_BIG = os.path.join(HERE, "fonts/Shrikhand.ttf")
F_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LOGO = os.path.join(HERE, "assets/astre_mask.png")


def hx(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def small_font(size):
    f = ImageFont.truetype(F_SMALL, size)
    f.set_variation_by_axes([900])
    return f


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def back_out(x):
    """Overshoot then settle: a quick pop."""
    x = min(max(x, 0.0), 1.0)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def syllables(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    return max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 3 else 0))


def is_big(tok):
    s = re.sub(r"[^A-Za-z]", "", tok)
    return bool(s) and s.isupper() and len(s) > 1


# ---------------------------------------------------------------- timeline
class Seg:
    def __init__(self, kind, t0, **kw):
        self.kind, self.t0 = kind, t0
        self.__dict__.update(kw)


def build_timeline(S, onsets):
    """LINES entries: (start, "text") or (start, "text", [time of each word]).
    CAPS word = big word, "~" = instrumental (♪ ♪ ♪), None = follow card."""
    segs = []
    lines = S.LINES
    for i, ln in enumerate(lines):
        s, text = ln[0], ln[1]
        if text is None:
            segs.append(Seg("follow", s))
            break
        e = lines[i + 1][0]
        if text == "~":
            segs.append(Seg("notes", s))
            continue
        toks = text.split()
        big = [is_big(t) for t in toks]
        if len(ln) > 2:
            starts = list(ln[2])
            assert len(starts) == len(toks), (text, starts)
        else:
            wts = [syllables(t) * (2.2 if b else 1.0) + 0.4 for t, b in zip(toks, big)]
            span = (e - s) * (0.92 if big[-1] else 0.80)
            cum, starts = 0.0, []
            for wgt in wts:
                starts.append(s + span * cum / sum(wts))
                cum += wgt
            for k in range(1, len(starts)):
                near = onsets[np.abs(onsets - starts[k]) < 0.07]
                if len(near):
                    starts[k] = float(near[np.argmin(np.abs(near - starts[k]))])
        group = []
        for tok, b, st in zip(toks, big, starts):
            if b:
                segs.append(Seg("big", st, word=re.sub(r"[^A-Za-z']", "", tok).upper()))
                group = []
            else:
                group.append(tok)
                segs.append(Seg("small", st, words=list(group)))
    for a, b in zip(segs, segs[1:]):
        a.t1 = b.t0
    segs[-1].t1 = segs[-1].t0 + S.FOLLOW_LEN
    for k, sg in enumerate(segs):
        sg.dark = (k % 2 == 0)
    segs[-1].dark = False
    return segs


# ---------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, S, segs):
        self.S, self.segs = S, segs
        th = S.THEME
        self.c_dark, self.c_light = hx(th["dark"]), hx(th["light"])
        self.c_acc = hx(th["accent"]) if th.get("accent") else None  # None: big words use the text colour
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        self.vig = np.clip(1.04 - 0.22 * r ** 2, 0.70, 1.04)[..., None]
        rng = np.random.default_rng(7)
        self.grain = [rng.integers(0, 255, (H, W, 1)).astype(np.float32) / 255 - 0.5 for _ in range(6)]
        self.small_size = 96
        self.f_small = small_font(self.small_size)
        self.big_cache = {}
        self.beat = 60.0 / S.BPM
        self.spin = getattr(S, "STAR_SPIN", 110)   # degrees the star turns during the intro
        lm = Image.open(LOGO)
        self.logo_wm = np.asarray(lm.resize((250, int(250 * lm.height / lm.width)), Image.LANCZOS),
                                  np.float32) / 255
        self.logo_big = np.asarray(lm.resize((560, int(560 * lm.height / lm.width)), Image.LANCZOS),
                                   np.float32) / 255

    def seg_at(self, t):
        cur = None
        for sg in self.segs:
            if sg.t0 <= t:
                cur = sg
        return cur

    def bg(self, dark, t, flash=0.0):
        base = self.c_dark if dark else self.c_light
        if flash:
            base = base + (255 - base) * flash  # brighter version of the same tone
        fr = int(t * FPS)
        flick = 1 + 0.012 * math.sin(fr * 12.9898) * math.sin(fr * 78.233)
        vig = self.vig if dark else 1 - (1 - self.vig) * 0.55
        return base[None, None, :] * vig * flick + self.grain[fr % 6] * (4 if dark else 5)

    @staticmethod
    def over(img, mask, color, x, y, alpha=1.0):
        h, w = mask.shape
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        m = mask[y0 - y:y1 - y, x0 - x:x1 - x, None] * alpha
        reg = img[y0:y1, x0:x1]
        col = color[y0 - y:y1 - y, x0 - x:x1 - x] if np.ndim(color) == 3 else color
        img[y0:y1, x0:x1] = reg * (1 - m) + col * m

    @staticmethod
    def text_mask(text, font, pad=40):
        l, tp, r, b = font.getbbox(text)
        im = Image.new("L", (r - l + 2 * pad, b - tp + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - l, pad - tp), text, font=font, fill=255)
        return im, (l - pad, tp - pad)

    # -- wavy edges: every piece of text wobbles (s scales size of the waves to the text size)
    @staticmethod
    def wave(m, t, s=1.0):
        h, w = m.shape
        yy = np.arange(h, dtype=np.float32)[:, None]
        xx = np.arange(w, dtype=np.float32)[None, :]
        rng = np.random.default_rng(int(t * FPS / 2))
        ph = rng.uniform(0, 6.28, 3)
        dx = s * (4.5 * np.sin(yy / (46.0 * s) + t * 2.3) + 1.2 * np.sin(yy / (14.0 * s) + ph[0])
                  + 0.5 * np.sin(yy / (4.0 * s) + ph[1]))
        dy = s * 2.0 * np.sin(xx / (70.0 * s) + t * 1.7 + ph[2])
        fx = np.clip(xx + dx, 0, w - 1.001)
        fy = np.clip(yy + dy, 0, h - 1.001)
        x0, y0 = fx.astype(np.int32), fy.astype(np.int32)
        ax, ay = fx - x0, fy - y0
        top = m[y0, x0] * (1 - ax) + m[y0, x0 + 1] * ax
        bot = m[y0 + 1, x0] * (1 - ax) + m[y0 + 1, x0 + 1] * ax
        return top * (1 - ay) + bot * ay

    # -- small lyric line, words typed one by one; the newest word pops in
    def draw_small(self, img, words, u, color, t):
        f, size = self.f_small, self.small_size
        text = " ".join(words)
        width = f.getlength(text)
        if width > W * 0.86:
            size = int(size * W * 0.86 / width)
            f = small_font(size)
            width = f.getlength(text)
        asc, desc = f.getmetrics()
        pad = 40
        canvas = Image.new("L", (int(width) + 2 * pad, asc + desc + 2 * pad), 0)
        x = pad
        for k, wd in enumerate(words):
            wl = f.getlength(wd)
            if k == len(words) - 1:
                p = back_out(u / 0.14)
                sc = 0.75 + 0.25 * p
                a = min(1.0, u / 0.05)
                wm, (ox, oy) = self.text_mask(wd, f, pad=10)
                wm = wm.resize((max(1, int(wm.width * sc)), max(1, int(wm.height * sc))), Image.BILINEAR)
                if a < 1:
                    wm = wm.point(lambda v: int(v * a))
                cx, cy = x + wl / 2, pad + (asc + desc) / 2
                ox0 = int(cx - wm.width / 2)
                oy0 = int(cy - wm.height / 2 + (oy + 10 + (wm.height / sc) / 2 - (asc + desc) / 2) * sc)
                canvas.paste(255, (ox0, oy0), wm)
            else:
                ImageDraw.Draw(canvas).text((x, pad), wd, font=f, fill=255)
            x += wl + f.getlength(" ")
        m = self.wave(np.asarray(canvas, np.float32) / 255, t, 0.42)
        self.over(img, m, color, W // 2 - canvas.width // 2, H // 2 - canvas.height // 2 - 10)

    # -- big word
    def big_base(self, word):
        if word not in self.big_cache:
            f = ImageFont.truetype(F_BIG, 400)
            l, tp, r, b = f.getbbox(word)
            s = min((W * 0.80) / (r - l), (H * 0.50) / (b - tp))
            f = ImageFont.truetype(F_BIG, int(400 * s))
            m, _ = self.text_mask(word, f, pad=60)
            self.big_cache[word] = np.asarray(m, np.float32) / 255
        return self.big_cache[word]

    def draw_big(self, img, word, u, dur, color, t, dark):
        m = self.wave(self.big_base(word), t, 1.0)
        p = back_out(u / 0.16)
        sc = 0.80 + 0.20 * p + 0.03 * min(u / max(dur, 0.01), 1.0)
        alpha = min(1.0, u / 0.05)
        mi = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
        if abs(sc - 1) > 0.002:
            mi = mi.resize((int(mi.width * sc), int(mi.height * sc)), Image.BICUBIC)
        arr = np.asarray(mi, np.float32) / 255
        x, y = W // 2 - mi.width // 2, H // 2 - mi.height // 2 - 20
        hh, ww = arr.shape
        grad = np.linspace(1.08, 0.90, hh, dtype=np.float32)[:, None, None]
        col = np.broadcast_to(np.clip(color[None, None, :] * grad, 0, 255), (hh, ww, 3)).copy()
        # sheen: a crisp diagonal light band sweeping across the letters
        cyc = (u % 1.25) / 1.25
        xs = np.arange(ww, dtype=np.float32)[None, :]
        ys = np.arange(hh, dtype=np.float32)[:, None]
        d = (xs + ys * 0.35) - (-0.2 * ww + cyc * 1.6 * ww)
        band = (np.clip(1 - np.abs(d) / 26.0, 0, 1) ** 0.5) * 0.55 + np.clip(1 - np.abs(d - 60) / 8.0, 0, 1) * 0.4
        col = col * (1 - band[..., None]) + 255 * band[..., None]
        self.over(img, arr, col, x, y, alpha)

    # -- intro: four-point star spins slowly out of the dark and fills the frame
    @staticmethod
    def star_mask(size, rot):
        if size < 1:
            return None
        th = np.linspace(0, 2 * np.pi, 400, endpoint=False)
        c, s = np.cos(th), np.sin(th)
        p = 0.66
        r = 1.0 / (np.abs(c) ** p + np.abs(s) ** p) ** (1 / p)
        xs, ys = r * c * size, r * s * size
        cr, sr = math.cos(rot), math.sin(rot)
        X = W / 2 + xs * cr - ys * sr
        Y = H / 2 + xs * sr + ys * cr
        im = Image.new("L", (W * 2, H * 2), 0)
        ImageDraw.Draw(im).polygon(list(zip(X * 2, Y * 2)), fill=255)
        return np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255

    def draw_intro(self, t):
        T = self.S.INTRO_END
        img = self.bg(True, t)
        k = min(t / (T * 0.9), 1.0)
        size = 6 * (2600 / 6) ** (k ** 1.6) if t > 0.04 else 0
        rot = math.radians(-self.spin + self.spin * (1 - (1 - k) ** 2))  # slow clockwise turn
        m = self.star_mask(size, rot)
        if m is not None:
            img = img * (1 - m[..., None]) + self.bg(False, t) * m[..., None]
        return img, k

    # -- follow card
    def draw_follow(self, img, u, color, t):
        f = small_font(132)
        m, _ = self.text_mask("follow for more", f, pad=40)
        p = back_out(u / 0.18)
        sc = 0.85 + 0.15 * p
        arr = self.wave(np.asarray(m, np.float32) / 255, t, 0.5)
        mi = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        mi = mi.resize((int(mi.width * sc), int(mi.height * sc)), Image.BICUBIC)
        arr = np.asarray(mi, np.float32) / 255
        self.over(img, arr, color, W // 2 - mi.width // 2, 400 - mi.height // 2, min(1.0, u / 0.06))
        q = back_out((u - 0.3) / 0.2)
        if u > 0.3:
            lg = self.logo_big
            li = Image.fromarray((lg * 255).astype(np.uint8))
            sc2 = 0.8 + 0.2 * q
            li = li.resize((int(li.width * sc2), int(li.height * sc2)), Image.BICUBIC)
            la = np.asarray(li, np.float32) / 255
            self.over(img, la, color, W // 2 - la.shape[1] // 2, 640 - la.shape[0] // 2,
                      min(1.0, (u - 0.3) / 0.06))

    def watermark(self, img, color, a=0.92):
        lg = self.logo_wm
        self.over(img, lg, color, W // 2 - lg.shape[1] // 2, H - lg.shape[0] - 26, a)

    def flash_amt(self, t):
        b = (t - self.S.BEAT0) / self.beat
        return 1.0 if abs((b - round(b)) * self.beat) < 0.5 / FPS else 0.0

    def render(self, t):
        S = self.S
        if t < S.INTRO_END:
            img, k = self.draw_intro(t)
            if k > 0.6:
                self.watermark(img, self.c_dark, 0.9 * ease_out((k - 0.6) / 0.15))
            return img
        sg = self.seg_at(t)
        u, dur = t - sg.t0, sg.t1 - sg.t0
        dark = sg.dark
        fg = self.c_light if dark else self.c_dark
        fl = 0.0
        if dark and sg.kind in ("big", "small", "notes") and u > 0.12:
            fl = self.flash_amt(t) * 0.14
        img = self.bg(dark, t, fl)
        if sg.kind == "small":
            self.draw_small(img, sg.words, u, fg, t)
        elif sg.kind == "big":
            self.draw_big(img, sg.word, u, dur, self.c_acc if self.c_acc is not None else fg, t, dark)
        elif sg.kind == "notes":
            f = ImageFont.truetype(F_SYM, 96)
            m, _ = self.text_mask("♪ ♪ ♪", f, pad=20)
            arr = self.wave(np.asarray(m, np.float32) / 255, t, 0.4)
            a = (0.85 + 0.15 * math.sin(u * 5)) * min(1.0, u / 0.1)
            self.over(img, arr, fg, W // 2 - m.width // 2, H // 2 - m.height // 2, a)
        elif sg.kind == "follow":
            self.draw_follow(img, u, fg, t)
            return img
        self.watermark(img, fg)
        return img

    def frame(self, n):
        t = n / FPS
        if t < self.S.INTRO_END:   # light motion blur on the spinning star only
            k, shutter = 5, 0.2
            ts = [min(max(t + (i - (k - 1) / 2) * shutter / (FPS * k), 0), self.S.INTRO_END - 1e-4)
                  for i in range(k)]
            img = sum(self.render(x) for x in ts) / k
        else:
            img = self.render(t)
        return np.clip(img, 0, 255).astype(np.uint8)


def load(proj):
    spec = importlib.util.spec_from_file_location("song", os.path.join(proj, "song.py"))
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)
    return S


def onsets_of(audio_wav):
    import wave
    w = wave.open(audio_wav)
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    hop, n = 256, 1024
    win = np.hanning(n)
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * win
    Sx = np.log1p(np.abs(np.fft.rfft(fr, axis=1)) * 10)
    fl = np.r_[0, np.maximum(0, np.diff(Sx, axis=0)).sum(1)]
    fl = np.convolve(fl, np.ones(3) / 3, "same")
    thr = np.percentile(fl, 70)
    pk = [i for i in range(2, len(fl) - 2) if fl[i] == fl[i - 2:i + 3].max() and fl[i] > thr]
    return np.array(pk) * hop / sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proj")
    ap.add_argument("--preview", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--part", default="")
    a = ap.parse_args()
    proj = os.path.abspath(a.proj)
    S = load(proj)
    src = os.path.join(proj, S.SOURCE)
    wav = os.path.join(proj, "song.wav")
    if not os.path.exists(wav):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "22050",
                        "-t", str(S.AUDIO_END), wav], check=True)
    segs = build_timeline(S, onsets_of(wav))
    R = Renderer(S, segs)
    total = int(round(segs[-1].t1 * FPS))

    if a.preview:
        ts = [float(v) for v in a.preview.split(",")]
        tiles = [Image.fromarray(R.frame(int(t * FPS))).resize((640, 360)) for t in ts]
        cols = 4
        sheet = Image.new("RGB", (640 * cols, 360 * ((len(tiles) + cols - 1) // cols)))
        for i, tl in enumerate(tiles):
            ImageDraw.Draw(tl).text((8, 6), f"{ts[i]:.2f}", fill=(0, 255, 0))
            sheet.paste(tl, ((i % cols) * 640, (i // cols) * 360))
        out = os.path.join(proj, "preview.jpg")
        sheet.save(out, quality=88)
        print(out)
        return

    if a.part:
        i, n = map(int, a.part.split("/"))
        lo, hi = total * i // n, total * (i + 1) // n
        out = os.path.join(proj, f"part{i}.mp4")
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                              "-preset", "slow", "-crf", "10", "-tune", "animation", "-profile:v", "high",
                              "-pix_fmt", "yuv420p", out],
                             stdin=subprocess.PIPE)
        for n_ in range(lo, hi):
            p.stdin.write(R.frame(n_).tobytes())
        p.stdin.close()
        p.wait()
        return

    # full render: parallel parts, then concat + audio
    procs = [subprocess.Popen([sys.executable, __file__, proj, "--part", f"{i}/{a.jobs}"])
             for i in range(a.jobs)]
    for p in procs:
        p.wait()
    lst = os.path.join(proj, "parts.txt")
    with open(lst, "w") as fh:
        for i in range(a.jobs):
            fh.write(f"file 'part{i}.mp4'\n")
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    out = os.path.join(HERE, "output", S.OUTPUT)
    end = S.AUDIO_END
    dur = total / FPS
    # song up to the end, with a short echo tail so it rings out under the follow card
    af = (f"[1:a]atrim=0:{end},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,"
          f"afade=t=out:st={end - 0.35}:d=0.35[a1];"
          f"[1:a]atrim={end - 0.7}:{end},asetpts=PTS-STARTPTS,aecho=0.8:0.6:420|840|1260:0.45|0.3|0.18,"
          f"afade=t=in:d=0.3,apad=pad_dur=4,afade=t=out:st=0.4:d=2.6,adelay={int((end - 0.35) * 1000)}:all=1[a2];"
          f"[a1][a2]amix=inputs=2:normalize=0,atrim=0:{dur}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", src,
                    "-filter_complex", af, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                    "-tune", "animation", "-maxrate", "7M", "-bufsize", "14M", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", out], check=True)
    for i in range(a.jobs):
        os.remove(os.path.join(proj, f"part{i}.mp4"))
    print(out)


if __name__ == "__main__":
    main()
