"""Lyric edit renderer (ASTRÉ watermark, style rules in lyrics/STYLE.md).

python3 render_lyrics.py projects/<name> [--preview t1,t2,...] [--jobs 4]

Burgundy/cream backgrounds that flip (at most every 0.42 s) with the text in the opposite colour,
Fraunces lyric lines that glide up word by word (motion-blur trail + soft focus), the line sliding
as it re-centres, long words built up syllable by syllable, full-screen Anton words zooming in
with a blur trail, a slow wave on all text, a gold glint, faint flicker, near-invisible beat
flashes and a small beat pulse, snow behind the lyrics, a star or skull intro, the ASTRÉ
watermark and a "follow for more" card with the song name. No grain.
All times in song.py are SOURCE times (when the word is sung in the source clip).
"""
import sys, os, math, re, subprocess, importlib.util, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
F_SERIF = os.path.join(HERE, "fonts/Fraunces.ttf")
F_BIG = os.path.join(HERE, "fonts/Anton.ttf")
F_SYM = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
LOGO = os.path.join(HERE, "assets/astre_mask.png")
SKULL = os.path.join(HERE, "assets/skull")
DARK, LIGHT = "#4B0D0D", "#F5DCAB"
GOLD = np.array([255, 214, 120], np.float32)
HOLD_STEP = 0.3      # held note: one more last letter every 0.3 s ...
HOLD_MAX = 3         # ... up to 3, then a "~"
LEAD = 0.07          # words land this much before the sung sound (readable on the sung frame)
MIN_FLIP = 0.42      # background flips at most this often
GLIDE = 0.12         # word glide-up time
ZOOM = 0.14          # big word zoom-in time


def hx(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def serif(size, wght=720):
    f = ImageFont.truetype(F_SERIF, size)
    f.set_variation_by_axes([min(144, size), wght, 100, 1])  # opsz, wght, SOFT, WONK
    return f


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def syllable_prefixes(word):
    """'ambulance' -> ['am', 'ambu', 'ambulance'] (empty list if the word is short)."""
    w = word.lower()
    groups = [(m.start(), m.end()) for m in re.finditer(r"[aeiouy]+", w)]
    if len(groups) > 1 and w.endswith(("e", "es", "ed")) and groups[-1][1] >= len(w) - 1:
        groups = groups[:-1]   # silent final e / -es / -ed
    cuts = []
    for (s0, e0), (s1, _) in zip(groups, groups[1:]):
        cuts.append(e0 + (s1 - e0) // 2)
    pre = [word[:c] for c in cuts] + [word]
    return pre if len(pre) >= 3 else []


def is_big(tok):
    s = re.sub(r"[^A-Za-z]", "", tok)
    return bool(s) and s.isupper() and len(s) > 1


# ---------------------------------------------------------------- timeline
class Seg:
    def __init__(self, kind, t0, **kw):
        self.kind, self.t0 = kind, t0
        self.__dict__.update(kw)


def build_timeline(S):
    """LINES: (sung time, "text", [sung time of each word]) in source time; CAPS = big word;
    "~" = instrumental gap (♪♪♪); None = end of lyrics -> follow card."""
    off = S.OFFSET
    segs = []
    if S.INTRO_LEN < S.LINES[0][0] + off - LEAD:
        segs.append(Seg("blank", S.INTRO_LEN))
    for i, ln in enumerate(S.LINES):
        s, text = ln[0] + off, ln[1]
        if text is None:
            segs.append(Seg("follow", s))
            break
        if text == "~":
            segs.append(Seg("notes", s))
            continue
        toks = text.split()
        assert len(ln[2]) == len(toks), text
        # word entry: sung time, or (time of full word, hold end, [(time, "partial"), ...])
        info = []
        for w in ln[2]:
            full, hold, parts = (w, None, ()) if not isinstance(w, tuple) else (tuple(w) + (None, ()))[:3]
            parts = [(pt + off, pp) for pt, pp in (parts or ())]
            info.append((parts[0][0] if parts else full + off, full + off,
                         None if hold is None else hold + off, parts))
        nxt = [x[0] for x in info[1:]] + [S.LINES[i + 1][0] + off]
        group = []
        for tok, (st, fu, hold, parts), en in zip(toks, info, nxt):
            kw = dict(sung=st, wdur=en - st, full_t=fu, hold=hold, parts=parts)
            if is_big(tok):
                segs.append(Seg("big", st - LEAD, word=re.sub(r"[^A-Za-z'*]", "", tok).upper(), **kw))
                group = []
            else:
                group.append(tok)
                segs.append(Seg("small", st - LEAD, words=list(group), **kw))
    for a, b in zip(segs, segs[1:]):
        a.t1 = b.t0
    segs[-1].t1 = segs[-1].t0 + S.FOLLOW_LEN
    # background flips on every segment, but never faster than MIN_FLIP
    dark = (S.INTRO == "skull")          # skull ends dark, star ends cream
    last = -9.0
    for sg in segs:
        if sg.kind == "follow" or sg.t0 - last >= MIN_FLIP:
            dark = not dark
            last = sg.t0
        sg.dark = dark
    return segs


# ---------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, S, segs):
        self.S, self.segs = S, segs
        self.c_dark, self.c_light = hx(DARK), hx(LIGHT)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
        self.vig = np.clip(1.05 - 0.20 * r ** 2, 0.72, 1.05)[..., None]
        self.small_size = 92
        self.f_small = serif(self.small_size)
        self.big_cache = {}
        self.beat = 60.0 / S.BPM
        lm = Image.open(LOGO)
        self.logo_wm = np.asarray(lm.resize((250, int(250 * lm.height / lm.width)), Image.LANCZOS),
                                  np.float32) / 255
        self.logo_big = np.asarray(lm.resize((520, int(520 * lm.height / lm.width)), Image.LANCZOS),
                                   np.float32) / 255
        rng = np.random.default_rng(3)
        n = 70
        self.snow = dict(x=rng.uniform(0, W, n), y=rng.uniform(0, H, n), v=rng.uniform(40, 110, n),
                         r=rng.uniform(1.6, 4.2, n), a=rng.uniform(0.18, 0.42, n),
                         sw=rng.uniform(10, 40, n), ph=rng.uniform(0, 6.28, n))
        self.skull = None
        if S.INTRO == "skull":
            self.skull = [os.path.join(SKULL, f) for f in sorted(os.listdir(SKULL))]

    def seg_at(self, t):
        cur = None
        for sg in self.segs:
            if sg.t0 <= t:
                cur = sg
        return cur

    # -- background: flat tone, vignette, faint flicker, small beat pulse, near-invisible beat flash
    def bg(self, dark, t):
        base = self.c_dark if dark else self.c_light
        fr = int(round(t * FPS))
        flick = 1 + 0.010 * math.sin(fr * 12.9898) * math.sin(fr * 78.233)
        b = (t - self.S.BEAT0_OUT) / self.beat
        since = (b - math.floor(b)) * self.beat
        live = t > self.S.INTRO_LEN
        pulse = 0.035 * math.exp(-since / 0.16) if live else 0
        flash = 0.035 if since < 1.0 / FPS and live else 0
        k = flick + pulse + flash
        if dark:
            return base[None, None, :] * self.vig * k
        vig = 1 - (1 - self.vig) * 0.6
        return np.minimum(255, base[None, None, :] * vig * (1 + (k - 1) * 0.5))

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

    # -- slow wave along the text (s scales the waves to the text size)
    @staticmethod
    def wave(m, t, s=1.0):
        h, w = m.shape
        yy = np.arange(h, dtype=np.float32)[:, None]
        xx = np.arange(w, dtype=np.float32)[None, :]
        dx = s * (4.2 * np.sin(yy / (48.0 * s) + t * 1.1) + 1.3 * np.sin(yy / (16.0 * s) - t * 0.8 + 1.3))
        dy = s * 2.0 * np.sin(xx / (75.0 * s) + t * 0.9)
        fx = np.clip(xx + dx, 0, w - 1.001)
        fy = np.clip(yy + dy, 0, h - 1.001)
        x0, y0 = fx.astype(np.int32), fy.astype(np.int32)
        ax, ay = fx - x0, fy - y0
        top = m[y0, x0] * (1 - ax) + m[y0, x0 + 1] * ax
        bot = m[y0 + 1, x0] * (1 - ax) + m[y0 + 1, x0 + 1] * ax
        return top * (1 - ay) + bot * ay

    @staticmethod
    def glint(shape, color, t, period=1.8, width=30.0):
        """Text colour with a gold glint sweeping across it."""
        hh, ww = shape
        col = np.broadcast_to(color, (hh, ww, 3)).astype(np.float32).copy()
        cyc = (t % period) / period
        xs = np.arange(ww, dtype=np.float32)[None, :]
        ys = np.arange(hh, dtype=np.float32)[:, None]
        d = (xs + ys * 0.4) - (-0.25 * ww + cyc * 1.7 * ww)
        band = np.clip(1 - np.abs(d) / width, 0, 1) ** 0.6 * 0.8
        return col * (1 - band[..., None]) + GOLD * band[..., None]

    def draw_snow(self, img, t, color):
        sn = self.snow
        y = (sn["y"] + sn["v"] * t) % (H + 20) - 10
        x = (sn["x"] + sn["sw"] * np.sin(t * 0.8 + sn["ph"])) % W
        lay = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(lay)
        for xi, yi, ri, ai in zip(x, y, sn["r"], sn["a"]):
            d.ellipse((xi - ri, yi - ri, xi + ri, yi + ri), fill=int(255 * ai))
        lay = lay.filter(ImageFilter.GaussianBlur(0.8))
        self.over(img, np.asarray(lay, np.float32) / 255, color, 0, 0, 1.0 if color.mean() < 250 else 1.6)

    def reveal(self, sg, t, word):
        """Long words build up syllable by syllable while they are sung."""
        tt = t + LEAD                                   # the text leads the voice by LEAD
        if sg.parts:                                    # explicit partials: "Am~", "Ambu~", ...
            if tt < sg.full_t:
                cur = [pp for pt, pp in sg.parts if pt <= tt]
                return (cur[-1] if cur else sg.parts[0][1]) + "~", True
            ft = sg.full_t
        elif not sg.hold:
            pre = syllable_prefixes(word)
            if not pre:
                return word, None
            span = min(sg.wdur, 0.5) * 0.85
            k = min(len(pre) - 1, int(max(0.0, tt - sg.sung) / max(span, 1e-3) * len(pre)))
            return pre[k] + ("~" if k < len(pre) - 1 else ""), True
        else:
            ft = sg.full_t
        return word + self.held(sg, tt - ft, word), True

    def held(self, sg, since, word):
        """Held note: one more last letter every HOLD_STEP s, then '~' once it gets too long."""
        if not sg.hold:
            return ""
        since = min(since, sg.hold - sg.full_t)
        n = int(since / HOLD_STEP) if since > 0 else 0
        last = re.sub(r"[^A-Za-z]", "", word)[-1:]
        return last * min(n, HOLD_MAX) + ("~" if n > HOLD_MAX else "")

    def longest(self, sg, word):
        return word + self.held(sg, 1e9, word) if sg.hold else word

    # -- small lyric line: words glide up one by one, the line slides as it re-centres
    def line_layout(self, words):
        f, size = self.f_small, self.small_size
        width = f.getlength(" ".join(words))
        if width > W * 0.86:
            size = int(size * W * 0.86 / width)
            f = serif(size)
            width = f.getlength(" ".join(words))
        return f, width

    def draw_small(self, img, sg, t, color):
        u = t - sg.t0
        shown, _ = self.reveal(sg, t, sg.words[-1])
        lw = sg.words[:-1] + [self.longest(sg, sg.words[-1])]
        f, width = self.line_layout(lw)        # layout uses the full (held) word so nothing jumps
        e = ease_out(u / GLIDE)
        left_new = W / 2 - width / 2
        if len(sg.words) > 1:
            prev_w = self.line_layout(sg.words[:-1])[1]
            left = left_new + ((W / 2 - prev_w / 2) - left_new) * (1 - e)
        else:
            left = left_new
        asc, desc = f.getmetrics()
        pad = 50
        canvas = Image.new("L", (W, asc + desc + 2 * pad), 0)
        d = ImageDraw.Draw(canvas)
        x = left
        sp = f.getlength(" ")
        for k, full in enumerate(lw):
            if k < len(lw) - 1:
                d.text((x, pad), full, font=f, fill=255)
            else:
                wm = Image.new("L", (int(f.getlength(full)) + 60, asc + desc + 60), 0)
                ImageDraw.Draw(wm).text((30, 30), shown, font=f, fill=255)
                rad = 4.0 * (1 - e)
                if rad > 0.3:
                    wm = wm.filter(ImageFilter.GaussianBlur(rad))      # soft focus as it lands
                if e < 1:
                    wm = wm.point(lambda v: int(v * min(1.0, 0.15 + e)))
                canvas.paste(255, (int(x) - 30, pad - 30 + int(46 * (1 - e))), wm)
            x += f.getlength(full) + sp
        arr = self.wave(np.asarray(canvas, np.float32) / 255, t, 0.45)
        self.over(img, arr, self.glint(arr.shape, color, t), 0, H // 2 - canvas.height // 2 - 10)

    # -- big full-screen word, zooms in
    def big_font(self, word):
        f = ImageFont.truetype(F_BIG, 600)
        l, tp, r, b = f.getbbox(word)
        s = min((W * 0.84) / (r - l), (H * 0.60) / (b - tp))
        return ImageFont.truetype(F_BIG, int(600 * s))

    def big_base(self, word, shown):
        key = (word, shown)
        shown = shown.upper()
        if key not in self.big_cache:
            f = self.big_font(word)
            full, _ = self.text_mask(word, f, pad=70)
            l, tp, r, b = f.getbbox(word)
            im = Image.new("L", full.size, 0)
            sl, _, sr, _ = f.getbbox(shown)
            ImageDraw.Draw(im).text((70 - sl + ((r - l) - (sr - sl)) // 2, 70 - tp), shown, font=f, fill=255)
            self.big_cache[key] = np.asarray(im, np.float32) / 255
        return self.big_cache[key]

    def draw_big(self, img, sg, t, color):
        u = t - sg.t0
        shown, _ = self.reveal(sg, t, sg.word)
        lg = self.longest(sg, sg.word)
        m = self.big_base(lg, shown)
        if m.shape != self.big_base(lg, lg).shape:
            m = m[:self.big_base(lg, lg).shape[0], :self.big_base(lg, lg).shape[1]]
        m = self.wave(m, t, 1.0)
        e = ease_out(u / ZOOM)
        sc = 1.45 - 0.45 * e + 0.03 * min(u / max(sg.t1 - sg.t0, 0.01), 1.0)
        mi = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
        if abs(sc - 1) > 0.002:
            mi = mi.resize((int(mi.width * sc), int(mi.height * sc)), Image.BICUBIC)
        if e < 1:
            mi = mi.filter(ImageFilter.GaussianBlur(6 * (1 - e)))
        arr = np.asarray(mi, np.float32) / 255
        col = self.glint(arr.shape, color, t, period=1.5, width=46.0)
        self.over(img, arr, col, W // 2 - mi.width // 2, H // 2 - mi.height // 2 - 20, min(1.0, 0.2 + e))

    # -- intros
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
        T = self.S.INTRO_LEN
        dark, light = self.bg(True, t), self.bg(False, t)
        if self.skull:   # skull clip stretched to fit the intro: no pause, no fade
            i = min(len(self.skull) - 1, int(t / T * len(self.skull)))
            v = np.asarray(Image.open(self.skull[i]), np.float32)[..., None] / 200   # >1 = reference flash frames
            return np.clip(dark + (light - dark) * v, 0, 255), 0.0
        k = min(t / (T * 0.92), 1.0)
        size = 6 * (2600 / 6) ** (k ** 1.5) if t > 0.03 else 0
        rot = math.radians(-100 + 100 * (1 - (1 - k) ** 2))
        m = self.star_mask(size, rot)
        img = dark if m is None else dark * (1 - m[..., None]) + light * m[..., None]
        return img, k

    # -- follow card
    def draw_follow(self, img, u, color, t):
        items = [("follow for more", serif(128, 760), 360, 0.0, 0.5),
                 (self.S.SONG_CREDIT, serif(40, 650), 880, 0.5, 0.4)][:2 if self.S.SONG_CREDIT else 1]
        for txt, f, cy, delay, s in items:
            if u < delay:
                continue
            e = ease_out((u - delay) / GLIDE)
            m, _ = self.text_mask(txt, f, pad=40)
            mi = m.filter(ImageFilter.GaussianBlur(4 * (1 - e))) if e < 1 else m
            arr = self.wave(np.asarray(mi, np.float32) / 255, t, s)
            self.over(img, arr, self.glint(arr.shape, color, t), W // 2 - m.width // 2,
                      cy - m.height // 2 + int(46 * (1 - e)), min(1.0, 0.15 + e))
        if u > 0.25:
            e = ease_out((u - 0.25) / GLIDE)
            self.over(img, self.logo_big, color, W // 2 - self.logo_big.shape[1] // 2,
                      620 - self.logo_big.shape[0] // 2 + int(46 * (1 - e)), min(1.0, 0.15 + e))

    def watermark(self, img, color, a=0.92):
        lg = self.logo_wm
        self.over(img, lg, color, W // 2 - lg.shape[1] // 2, H - lg.shape[0] - 26, a)

    def render(self, t):
        S = self.S
        if t < S.INTRO_LEN:
            img, k = self.draw_intro(t)
            if self.skull is not None:
                self.watermark(img, self.c_light, 0.9)
            elif k > 0.6:
                self.watermark(img, self.c_dark, 0.9 * ease_out((k - 0.6) / 0.15))
            return img
        sg = self.seg_at(t)
        fg = self.c_light if sg.dark else self.c_dark
        img = self.bg(sg.dark, t)
        self.draw_snow(img, t, self.c_light if sg.dark else np.array([255, 255, 255], np.float32))
        if sg.kind == "small":
            self.draw_small(img, sg, t, fg)
        elif sg.kind == "big":
            self.draw_big(img, sg, t, fg)
        elif sg.kind == "notes":
            f = ImageFont.truetype(F_SYM, 84)
            m, _ = self.text_mask("♪♪♪", f, pad=20)
            arr = self.wave(np.asarray(m, np.float32) / 255, t, 0.4)
            self.over(img, arr, fg, W // 2 - m.width // 2, H // 2 - m.height // 2,
                      min(1.0, (t - sg.t0) / 0.1))
        elif sg.kind == "follow":
            self.draw_follow(img, t - sg.t0, fg, t)
            return img
        self.watermark(img, fg)
        return img

    def moving(self, t):
        """Sub-frames to average for motion blur, kept inside one segment (hard cuts stay hard)."""
        if t < self.S.INTRO_LEN:
            return (1, 0, 0) if self.skull else (5, 0.0, self.S.INTRO_LEN - 1e-4)
        sg = self.seg_at(t)
        u = t - sg.t0
        if (sg.kind == "big" and u < ZOOM + 0.03) or (sg.kind in ("small", "follow") and u < GLIDE + 0.03):
            return 5, sg.t0, sg.t1 - 1e-4
        return 1, 0, 0

    def frame(self, n):
        t = n / FPS
        k, lo, hi = self.moving(t)
        if k == 1:
            img = self.render(t)
        else:
            ts = [min(max(t - i * 0.5 / (FPS * k), lo), hi) for i in range(k)]   # trail behind
            img = sum(self.render(x) for x in ts) / k
        return np.clip(img, 0, 255).astype(np.uint8)


def load(proj):
    spec = importlib.util.spec_from_file_location("song", os.path.join(proj, "song.py"))
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)
    S.AUDIO_START = getattr(S, "AUDIO_START", 0.0)
    S.INTRO_AUDIO = getattr(S, "INTRO_AUDIO", None)          # (a, b) source seconds, if no instrumental
    S.PRE = (S.INTRO_AUDIO[1] - S.INTRO_AUDIO[0]) if S.INTRO_AUDIO else 0.0
    S.OFFSET = S.PRE - S.AUDIO_START                       # source time -> output time
    S.BEAT0_OUT = S.BEAT0 + S.OFFSET
    first = S.LINES[0][0] + S.OFFSET
    assert S.INTRO_LEN <= first - LEAD - 0.15, f"intro must end before the first lyric ({first:.2f}s)"
    return S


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
    segs = build_timeline(S)
    R = Renderer(S, segs)
    total = int(round(segs[-1].t1 * FPS))

    if a.preview:
        ts = [float(v) for v in a.preview.split(",")]
        tiles = [Image.fromarray(R.frame(int(round(t * FPS)))).resize((640, 360)) for t in ts]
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
                              "-preset", "slow", "-crf", "10", "-tune", "animation", "-pix_fmt", "yuv420p",
                              out], stdin=subprocess.PIPE)
        for n_ in range(lo, hi):
            p.stdin.write(R.frame(n_).tobytes())
        p.stdin.close()
        p.wait()
        return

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
    st, end = S.AUDIO_START, S.AUDIO_END
    body = end - st
    dur = total / FPS
    chain = []
    if S.INTRO_AUDIO:
        ia, ib = S.INTRO_AUDIO
        fx = getattr(S, "INTRO_AUDIO_FX", "")
        chain.append(f"[1:a]atrim={ia}:{ib},asetpts=PTS-STARTPTS,{fx + ',' if fx else ''}afade=t=in:d=0.05[a0];")
    chain.append(f"[1:a]atrim={st}:{end},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,"
                 f"afade=t=out:st={body - 0.35}:d=0.35[a1];")
    chain.append(f"[1:a]atrim={end - 0.7}:{end},asetpts=PTS-STARTPTS,aecho=0.8:0.6:420|840|1260:0.45|0.3|0.18,"
                 f"afade=t=in:d=0.3,apad=pad_dur=4,afade=t=out:st=0.4:d=2.6,"
                 f"adelay={int((S.PRE + body - 0.35) * 1000)}:all=1[a2];")
    if S.INTRO_AUDIO:
        chain.append("[a0][a1]concat=n=2:v=0:a=1[a01];[a01][a2]amix=inputs=2:normalize=0")
    else:
        chain.append("[a1][a2]amix=inputs=2:normalize=0")
    chain.append(f",atrim=0:{dur}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", src,
                    "-filter_complex", "".join(chain), "-map", "0:v", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-tune", "animation",
                    "-maxrate", "7M", "-bufsize", "14M", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    for i in range(a.jobs):
        os.remove(os.path.join(proj, f"part{i}.mp4"))
    print(out)


if __name__ == "__main__":
    main()
