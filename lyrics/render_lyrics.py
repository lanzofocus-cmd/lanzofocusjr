"""Lyric edit renderer (ASTRÉ style, modelled on the lanzowavvvvv_ edits).

python3 render_lyrics.py projects/<name> [--preview t1,t2,...] [--jobs 4]

Look: two flat tones that flip on every word, small soft-serif lyrics typed word by word
(each word blurs in), giant wavy condensed words with glow and a light sheen sweeping
across, single-frame flashes on the beat, film grain + vignette + flicker, motion blur on
everything that moves, a star intro that grows out of the dark and fills the frame,
and a "follow for more" card with the logo.
"""
import sys, os, math, re, subprocess, importlib.util, argparse, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
F_SERIF = os.path.join(HERE, "fonts/Fraunces.ttf")
F_BIG = os.path.join(HERE, "fonts/Anton.ttf")
F_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LOGO = os.path.join(HERE, "assets/astre_mask.png")


def hx(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def serif(size, wght=720):
    f = ImageFont.truetype(F_SERIF, size)
    f.set_variation_by_axes([min(144, size), wght, 100, 1])  # opsz, wght, SOFT, WONK
    return f


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x


def blur(img, r):
    return img.filter(ImageFilter.GaussianBlur(r)) if r > 0.3 else img


def syllables(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    return max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 3 else 0))


# ---------------------------------------------------------------- timeline
class Seg:
    def __init__(self, kind, t0, **kw):
        self.kind, self.t0 = kind, t0
        self.__dict__.update(kw)


def build_timeline(S, onsets):
    segs = []
    lines = S.LINES
    for i, (s, text) in enumerate(lines):
        if text is None:
            segs.append(Seg("follow", s))
            break
        e = lines[i + 1][0]
        if text == "~":
            segs.append(Seg("notes", s))
            continue
        toks = text.split()
        big = [bool(re.sub(r"[^A-Za-z]", "", t)) and re.sub(r"[^A-Za-z]", "", t).isupper()
               and len(re.sub(r"[^A-Za-z]", "", t)) > 1 for t in toks]
        wts = [syllables(t) * (2.2 if b else 1.0) + 0.4 for t, b in zip(toks, big)]
        span = (e - s) * (0.92 if big[-1] else 0.80)
        cum, starts = 0.0, []
        for wgt in wts:
            starts.append(s + span * cum / sum(wts))
            cum += wgt
        # snap to the nearest onset (vocal attacks), never before the line start
        for k in range(1, len(starts)):
            near = onsets[np.abs(onsets - starts[k]) < 0.07]
            if len(near):
                starts[k] = float(near[np.argmin(np.abs(near - starts[k]))])
        group = []
        for k, (tok, b, st) in enumerate(zip(toks, big, starts)):
            if b:
                segs.append(Seg("big", st, word=re.sub(r"[^A-Za-z']", "", tok).upper(),
                                ghost=list(group)))
                group = []
            else:
                group.append(tok)
                segs.append(Seg("small", st, words=list(group)))
    for a, b in zip(segs, segs[1:]):
        a.t1 = b.t0
    segs[-1].t1 = segs[-1].t0 + S.FOLLOW_LEN
    # alternate the two tones on every segment; first segment is dark (intro is dark -> light star)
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
        self.grain = [np.asarray(Image.fromarray(rng.integers(0, 255, (H, W), dtype=np.uint8))
                                 .resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255 - 0.5
                      for _ in range(6)]
        self.f_small = serif(92)
        self.f_big = ImageFont.truetype(F_BIG, 600)
        self.big_cache = {}
        self.beat = 60.0 / S.BPM
        lm = Image.open(LOGO)
        self.logo_wm = np.asarray(lm.resize((250, int(250 * lm.height / lm.width)), Image.LANCZOS),
                                  np.float32) / 255
        self.logo_big = np.asarray(lm.resize((560, int(560 * lm.height / lm.width)), Image.LANCZOS),
                                   np.float32) / 255

    # -- helpers
    def seg_at(self, t):
        cur = None
        for sg in self.segs:
            if sg.t0 <= t:
                cur = sg
        return cur

    def bg(self, dark, t, flash=0.0):
        base = self.c_dark if dark else self.c_light
        if flash:
            base = base * (1 - flash) + self.c_light * flash * 0.55 + base * flash * 0.45
        fr = int(t * FPS)
        flick = 1 + 0.012 * math.sin(fr * 12.9898) * math.sin(fr * 78.233)
        vig = self.vig if dark else 1 - (1 - self.vig) * 0.55
        img = base[None, None, :] * vig * flick
        img = img + self.grain[fr % 6] * (4 if dark else 5)
        return img

    @staticmethod
    def over(img, mask, color, x, y, alpha=1.0):
        """Composite a float mask (h,w in 0..1) of `color` onto img at top-left x,y."""
        h, w = mask.shape
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + w), min(H, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        m = mask[y0 - y:y1 - y, x0 - x:x1 - x, None] * alpha
        reg = img[y0:y1, x0:x1]
        if np.ndim(color) == 3:
            col = color[y0 - y:y1 - y, x0 - x:x1 - x]
        else:
            col = color
        img[y0:y1, x0:x1] = reg * (1 - m) + col * m

    def text_mask(self, text, font, pad=40):
        l, tp, r, b = font.getbbox(text)
        im = Image.new("L", (r - l + 2 * pad, b - tp + 2 * pad), 0)
        ImageDraw.Draw(im).text((pad - l, pad - tp), text, font=font, fill=255)
        return im, (l - pad, tp - pad)

    # -- small lyric line, words typed one by one
    def draw_small(self, img, words, t_word, color, cy=H // 2 - 10, enter=True, alpha=1.0, blur_all=0.0):
        f = self.f_small
        text = " ".join(words)
        width = f.getlength(text)
        size = 92
        if width > W * 0.86:
            size = int(92 * W * 0.86 / width)
            f = serif(size)
            width = f.getlength(text)
        x = W / 2 - width / 2
        asc = f.getmetrics()[0]
        for k, wd in enumerate(words):
            wl = f.getlength(wd)
            last = (k == len(words) - 1) and enter
            u = t_word if last else 9
            p = ease_out(u / 0.16)
            m, (ox, oy) = self.text_mask(wd, f, pad=30)
            sc = 1.0 + 0.10 * (1 - p)
            if sc != 1.0:
                m = m.resize((int(m.width * sc), int(m.height * sc)), Image.BILINEAR)
            rad = 9 * (1 - p) + blur_all
            m = blur(m, rad)
            arr = np.asarray(m, np.float32) / 255
            px = int(x + wl / 2 - m.width / 2)
            py = int(cy - asc / 2 - 8 + (oy + 30) - (m.height - (m.height / sc)) / 2) - 30 + int(6 * (1 - p))
            self.over(img, arr, color, px, py, alpha * (0.25 + 0.75 * p))
            x += wl + f.getlength(" ")

    # -- big wavy word
    def big_base(self, word):
        if word not in self.big_cache:
            f = self.f_big
            l, tp, r, b = f.getbbox(word)
            capw, caph = r - l, b - tp
            s = min(1.0, (W * 0.78) / capw, (H * 0.56) / caph)
            f = ImageFont.truetype(F_BIG, int(600 * s))
            m, _ = self.text_mask(word, f, pad=70)
            self.big_cache[word] = np.asarray(m, np.float32) / 255
        return self.big_cache[word]

    def wave(self, m, t):
        h, w = m.shape
        yy = np.arange(h, dtype=np.float32)[:, None]
        xx = np.arange(w, dtype=np.float32)[None, :]
        boil = int(t * FPS / 2)
        rng = np.random.default_rng(boil)
        ph = rng.uniform(0, 6.28, 3)
        dx = (4.5 * np.sin(yy / 46.0 + t * 2.3) + 1.1 * np.sin(yy / 14.0 + ph[0])
              + 0.5 * np.sin(yy / 4.0 + ph[1]))
        dy = 2.0 * np.sin(xx / 70.0 + t * 1.7 + ph[2])
        # bilinear sampling keeps the wavy edges clean and sharp
        fx = np.clip(xx + dx, 0, w - 1.001)
        fy = np.clip(yy + dy, 0, h - 1.001)
        x0, y0 = fx.astype(np.int32), fy.astype(np.int32)
        ax, ay = fx - x0, fy - y0
        top = m[y0, x0] * (1 - ax) + m[y0, x0 + 1] * ax
        bot = m[y0 + 1, x0] * (1 - ax) + m[y0 + 1, x0 + 1] * ax
        return top * (1 - ay) + bot * ay

    def draw_big(self, img, word, u, dur, color, t, dark):
        base = self.big_base(word)
        m = self.wave(base, t)
        p = ease_out(u / 0.18)
        sc = 1.32 - 0.32 * p + 0.035 * min(u / max(dur, 0.01), 1.0)
        out = max(0.0, (u - (dur - 0.10)) / 0.10)  # exit
        rad = 16 * (1 - p) + 10 * out
        alpha = p * (1 - 0.6 * out)
        mi = Image.fromarray((m * 255).astype(np.uint8))
        if abs(sc - 1) > 0.002:
            mi = mi.resize((int(mi.width * sc), int(mi.height * sc)), Image.BILINEAR)
        mi = blur(mi, rad)
        arr = np.asarray(mi, np.float32) / 255
        x, y = W // 2 - mi.width // 2, H // 2 - mi.height // 2 - 20
        # glow
        g = mi.resize((mi.width // 4, mi.height // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9))
        g = np.asarray(g.resize(mi.size, Image.BILINEAR), np.float32) / 255
        self.over(img, np.clip(g * 1.3, 0, 1), color, x, y, alpha * (0.55 if dark else 0.16))
        # gradient fill: lighter at the top, a touch darker at the bottom
        hh = arr.shape[0]
        grad = np.linspace(1.12, 0.86, hh, dtype=np.float32)[:, None, None]
        col = np.clip(color[None, None, :] * grad + (14 if dark else 0) * (grad - 0.86) / 0.26, 0, 255)
        col = np.broadcast_to(col, arr.shape + (3,)).copy()
        # sheen: a diagonal light band sweeping across the letters
        cyc = (u % 1.25) / 1.25
        xs = np.arange(arr.shape[1], dtype=np.float32)[None, :]
        ys = np.arange(hh, dtype=np.float32)[:, None]
        pos = -0.2 * arr.shape[1] + cyc * 1.6 * arr.shape[1]
        d = (xs + ys * 0.35) - pos
        band = np.exp(-(d / 38.0) ** 2) * 0.75 + np.exp(-((d - 70) / 12.0) ** 2) * 0.5
        col = col * (1 - band[..., None]) + 255 * band[..., None]
        self.over(img, arr, col, x, y, alpha)

    # -- intro: four-point star grows out of the dark and fills the frame
    def star_mask(self, size, rot):
        if size < 1:
            return None
        n = 400
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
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
        k = min(t / (T * 0.86), 1.0)
        size = 6 * (2600 / 6) ** (k ** 1.35) if t > 0.04 else 0
        rot = math.radians(-300 + 345 * (1 - (1 - k) ** 2))  # spins clockwise the whole way, slowing as it fills
        m = self.star_mask(size, rot)
        if m is not None:
            light = self.bg(False, t)
            img = img * (1 - m[..., None]) + light * m[..., None]
        return img, (k > 0.55)

    # -- follow card
    def draw_follow(self, img, u, color):
        f = serif(128, 760)
        txt = "follow for more"
        m, (ox, oy) = self.text_mask(txt, f, pad=40)
        p = ease_out(u / 0.3)
        mm = blur(m, 12 * (1 - p))
        arr = np.asarray(mm, np.float32) / 255
        x, y = W // 2 - m.width // 2, 360 - 40 + int(10 * (1 - p))
        col = np.broadcast_to(color, arr.shape + (3,)).copy()
        cyc = ((u - 0.4) % 1.6) / 1.6
        xs = np.arange(arr.shape[1], dtype=np.float32)[None, :]
        ys = np.arange(arr.shape[0], dtype=np.float32)[:, None]
        d = xs + ys * 0.4 - (-200 + cyc * (arr.shape[1] + 400))
        band = np.exp(-(d / 30.0) ** 2) * 0.6 * (u > 0.4)
        col = col * (1 - band[..., None]) + 255 * band[..., None]
        self.over(img, arr, col, x, y, p)
        q = ease_out((u - 0.25) / 0.35)
        if q > 0:
            lg = self.logo_big
            li = Image.fromarray((lg * 255).astype(np.uint8))
            li = blur(li, 10 * (1 - q))
            la = np.asarray(li, np.float32) / 255
            self.over(img, la, color, W // 2 - la.shape[1] // 2, 520, q)
        r = ease_out((u - 0.55) / 0.35)
        if r > 0:
            f2 = serif(34, 650)
            m2, _ = self.text_mask(self.S.SONG_CREDIT, f2, pad=10)
            a2 = np.asarray(m2, np.float32) / 255
            self.over(img, a2, color, W // 2 - m2.width // 2, 930, r * 0.85)

    def watermark(self, img, color, a=0.92):
        lg = self.logo_wm
        self.over(img, lg, color, W // 2 - lg.shape[1] // 2, H - lg.shape[0] - 26, a)

    def flash_amt(self, t):
        b = (t - self.S.BEAT0) / self.beat
        frac = b - round(b)
        return 1.0 if abs(frac * self.beat) < 0.5 / FPS else 0.0

    # -- one moment in time
    def render(self, t):
        S = self.S
        if t < S.INTRO_END:
            img, wm = self.draw_intro(t)
            if wm:
                self.watermark(img, self.c_dark, 0.9 * ease_out((t - 0.5) / 0.2))
            return img
        sg = self.seg_at(t)
        u, dur = t - sg.t0, sg.t1 - sg.t0
        dark = sg.dark
        fg = self.c_light if dark else self.c_dark
        fl = 0.0
        if dark and sg.kind in ("big", "small", "notes") and u > 0.12:
            fl = self.flash_amt(t) * 0.35
        img = self.bg(dark, t, fl)
        if sg.kind == "small":
            self.draw_small(img, sg.words, u, fg)
        elif sg.kind == "big":
            if sg.ghost and u < 0.14:
                self.draw_small(img, sg.ghost, 9, fg, enter=False, alpha=0.55 * (1 - u / 0.14),
                                blur_all=6 + 40 * u)
            col = self.c_acc if self.c_acc is not None else fg
            self.draw_big(img, sg.word, u, dur, col, t, dark)
        elif sg.kind == "notes":
            f = ImageFont.truetype(F_SYM, 64)
            m, _ = self.text_mask("♪ ♪ ♪", f, pad=20)
            a = 0.55 + 0.35 * math.sin(u * 5)
            arr = np.asarray(m, np.float32) / 255
            self.over(img, arr, fg, W // 2 - m.width // 2, H // 2 - m.height // 2, a * ease_out(u / 0.2))
        elif sg.kind == "follow":
            self.draw_follow(img, u, fg)
            return img
        self.watermark(img, fg)
        return img

    def moving(self, t):
        S = self.S
        if t < S.INTRO_END + 0.02:
            return 9
        sg = self.seg_at(t)
        u = t - sg.t0
        if sg.kind == "big" and (u < 0.2 or u > sg.t1 - sg.t0 - 0.11):
            return 4
        if sg.kind == "small" and u < 0.16:
            return 3
        return 1

    def frame(self, n):
        t = n / FPS
        k = self.moving(t)
        if k == 1:
            img = self.render(t)
        else:
            shutter = 0.3 if t < self.S.INTRO_END else 0.7
            if t < self.S.INTRO_END:
                lo, hi = 0.0, self.S.INTRO_END - 1e-4
            else:
                sg = self.seg_at(t)
                lo, hi = sg.t0, sg.t1 - 1e-4
            ts = [min(max(t + (i - (k - 1) / 2) * shutter / (FPS * k), lo), hi) for i in range(k)]
            img = sum(self.render(x) for x in ts) / k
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
