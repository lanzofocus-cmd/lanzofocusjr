#!/usr/bin/env python3
"""Kinetic-typography lyric renderer (wavory_ / sonancee_ edits).

usage: python3 render_lyric.py songs/<spec>.py <copy> <out.mp4> [--preview sheet.jpg]
  copy = sonance | wavory

The spec module defines AUDIO, END (seconds), SCREENS, HANDLES, END_TITLE, INTRO.
SCREENS: list of dicts
  {"kind": "phrase", "words": [(t, "word") or (t, [(t, "var1"), (t2, "var2"), ...])]}
  {"kind": "big", "t": t, "word": "SMILE" or [(t, "SMILE"), (t2, "SMIILE"), ...]}
A screen lasts until the next one starts (or END_CARD start).
HANDLES: list of (t_on, screen_index): handle under that phrase from t_on until the screen ends.
"""
import sys, math, random, subprocess, importlib.util, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 60
HERE = os.path.dirname(os.path.abspath(__file__))
COPIES = {
    "sonance": dict(dark=(0x11, 0x11, 0x17), light=(0xF4, 0xED, 0xE4), handle="@sonancee_",
                    logo="assets/sonance_logo.png"),
    "wavory": dict(dark=(0x5A, 0x18, 0x9A), light=(0xFF, 0xD6, 0x0A), handle="@wavory_",
                   logo="assets/wavory_logo.png"),
}
GOLD = np.array([0xE9, 0xC4, 0x6A], float)

PHRASE_PX = 86
HANDLE_PX = 43
GLIDE = 0.15          # seconds a word takes to glide into place
GLIDE_DY = 46         # px it rises
BIG_GLIDE = 0.17
BIG_DY = 90
OP0 = 0.75            # opacity on the first frame (word readable the moment it is sung)
SLIDE = 0.16          # s for smooth re-centring when a word/letter is added
WAVE_A = 6.0          # px, per-letter baseline wave
WAVE_T = 2.4          # s per cycle
WAVE_K = 0.011        # phase per px (wave travels through the letters)
BLUR0 = 8.0           # px gaussian blur at the start of a word's glide (fades to 0 = sharp)


def load_spec(path):
    s = importlib.util.spec_from_file_location("spec", path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def fraunces(px, wght=820):
    f = ImageFont.truetype(os.path.join(HERE, "fonts/Fraunces.ttf"), px)
    f.set_variation_by_axes([min(144, px), wght, 100, 0])
    return f


def anton(px):
    return ImageFont.truetype(os.path.join(HERE, "fonts/Anton.ttf"), px)


_cache = {}


def glyph(text, font, key):
    """Alpha mask (float32 0..1) of text, with a fixed baseline box from the font metrics."""
    k = (text, key)
    if k in _cache:
        return _cache[k]
    asc, desc = font.getmetrics()
    w = int(math.ceil(font.getlength(text))) + 8
    im = Image.new("L", (w, asc + desc + 8), 0)
    ImageDraw.Draw(im).text((4, 4), text, font=font, fill=255)
    a = np.asarray(im, np.float32) / 255.0
    _cache[k] = (a, font.getlength(text))
    return _cache[k]


_ccache = {}


def wave_word(text, font, key, t, x_glob, amp):
    """Alpha of a word whose letters sit on a travelling sine wave (per-letter baseline)."""
    pad = int(math.ceil(amp)) + 2
    asc, desc = font.getmetrics()
    w = int(math.ceil(font.getlength(text))) + 8
    out = np.zeros((asc + desc + 9 + 2 * pad, w), np.float32)
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        k = (ch, key)
        if k not in _ccache:
            cw = int(math.ceil(font.getlength(ch))) + 12
            im = Image.new("L", (cw, asc + desc + 8), 0)
            ImageDraw.Draw(im).text((4, 4), ch, font=font, fill=255)
            _ccache[k] = np.asarray(im, np.float32) / 255.0
        g = _ccache[k]
        x = int(round(font.getlength(text[:i])))
        cx = x_glob + x + font.getlength(ch) / 2
        dy = amp * math.sin(2 * math.pi * t / WAVE_T - WAVE_K * cx)
        yf = pad + dy
        y = int(math.floor(yf)); f = yf - y
        gs = np.pad(g, ((0, 1), (0, 0)))
        gs = gs * (1 - f) + np.roll(gs, 1, 0) * f          # sub-pixel letter height
        gw = min(gs.shape[1], w - x)
        hh = min(gs.shape[0], out.shape[0] - y)
        out[y:y + hh, x:x + gw] = np.maximum(out[y:y + hh, x:x + gw], gs[:hh, :gw])
    return out, pad


def gblur(a, r):
    """Gaussian blur; returns (alpha, padding added on each side)."""
    if r < 0.6:
        return a, 0
    p = int(r * 2.5) + 2
    im = Image.fromarray((np.pad(a, p) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32)[:, :] / 255.0, p


def vblur(a, n):
    """Vertical motion blur of n px (box)."""
    n = int(n)
    if n < 2:
        return a
    pad = np.pad(a, ((n, n), (0, 0)))
    c = np.cumsum(pad, 0)
    out = (c[n:] - c[:-n])[: a.shape[0] + n] / n
    return out


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def current_text(spec_word, t):
    if isinstance(spec_word, str):
        return spec_word
    txt = spec_word[0][1]
    for tt, v in spec_word:
        if t >= tt - 1e-6:
            txt = v
    return txt


def changes(spec_word):
    return [] if isinstance(spec_word, str) else [tt for tt, _ in spec_word]


def last_change(spec_word, t):
    c = [tt for tt in changes(spec_word) if tt <= t + 1e-6]
    return max(c) if c else None


def longest(spec_word):
    if isinstance(spec_word, str):
        return spec_word
    return max((v for _, v in spec_word), key=len)


def star_mask(R, ang_deg, cx, cy, ss=2):
    """Anti-aliased 4-point sparkle with concave sides (reference star intro), radius R px."""
    im = Image.new("L", (W * ss, H * ss), 0)
    pts = []
    a0 = math.radians(ang_deg - 90)
    for i in range(4):
        t1 = a0 + i * math.pi / 2
        t2 = t1 + math.pi / 2
        p0 = (cx + R * math.cos(t1), cy + R * math.sin(t1))
        p2 = (cx + R * math.cos(t2), cy + R * math.sin(t2))
        c = (cx + 0.40 * R * math.cos(t1 + math.pi / 4), cy + 0.40 * R * math.sin(t1 + math.pi / 4))
        for k in range(24):
            u = k / 24
            pts.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p2[0],
                        (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p2[1]))
    ImageDraw.Draw(im).polygon([(x * ss, y * ss) for x, y in pts], fill=255)
    return np.asarray(im.resize((W, H), Image.BILINEAR), np.float32) / 255.0


class Renderer:
    def __init__(self, spec, copy):
        self.s = spec
        self.c = COPIES[copy]
        self.pf = fraunces(PHRASE_PX)
        self.hf = fraunces(HANDLE_PX, 600)
        self.space = self.pf.getlength(" ")
        self.end_t = spec.END_CARD
        self.beats = np.array(spec.BEATS)
        self.strong = set(getattr(spec, "STRONG", []))
        self.kicks = np.array(getattr(spec, "KICKS", None) or [], float)  # colour flips after the drop
        if getattr(spec, "INTRO", None):
            self.kicks = self.kicks[self.kicks >= spec.INTRO["end"]]   # intro keeps its own colours
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2)
        self.vig = np.clip(1 - r, 0, 1).astype(np.float32) ** 1.6  # 1 centre .. 0 edge
        logo = np.asarray(Image.open(os.path.join(HERE, self.c["logo"])).convert("RGBA"))[..., 3].astype(np.float32)
        logo = np.clip(logo / max(1.0, np.percentile(logo[logo > 30], 90)), 0, 1)  # full-strength ink
        self.logo = logo
        lh = 58
        self.logo_s = np.asarray(Image.fromarray((logo * 255).astype(np.uint8)).resize(
            (int(logo.shape[1] * lh / logo.shape[0]), lh), Image.LANCZOS), np.float32) / 255
        lh2 = 120
        self.logo_l = np.asarray(Image.fromarray((logo * 255).astype(np.uint8)).resize(
            (int(logo.shape[1] * lh2 / logo.shape[0]), lh2), Image.LANCZOS), np.float32) / 255
        # screen start times and colours (flip each screen)
        self.starts = []
        for sc in spec.SCREENS:
            self.starts.append(sc["t"] if sc["kind"] == "big" else sc["words"][0][0])
        self.big_px = {}
        for i, sc in enumerate(spec.SCREENS):
            if sc["kind"] == "big":
                lw = longest(sc["word"])
                px = 640
                while True:
                    f = anton(px)
                    bb = f.getbbox(lw)
                    if bb[2] - bb[0] <= 1640 and bb[3] - bb[1] <= 600:
                        break
                    px -= 10
                self.big_px[i] = px
        self.rng = random.Random(7)
        self.flick = [1 - 0.035 * self.rng.random() for _ in range(int(spec.END * FPS) + 10)]

    # ---------- colours ----------
    def scheme(self, idx):
        bg_dark = (idx % 2 == 1)
        d, l = np.array(self.c["dark"], float), np.array(self.c["light"], float)
        return (d, l) if bg_dark else (l, d)

    def screen_at(self, t):
        i = -1
        for k, st in enumerate(self.starts):
            if t >= st - 1e-6:
                i = k
        return i

    def beat_env(self, t):
        past = self.beats[self.beats <= t]
        if not len(past):
            return 0.0, 0.0
        b = past[-1]; dt = t - b
        pulse = math.exp(-dt / 0.18)
        flash = math.exp(-dt / 0.05) if (dt < 0.12) else 0.0
        return pulse, flash

    # ---------- drawing helpers ----------
    def paste(self, frame, alpha, x, y, col, opacity=1.0):
        fx, fy = x - math.floor(x), y - math.floor(y)
        if fx > 0.02 or fy > 0.02:   # sub-pixel placement: bilinear split, no 1-px stepping
            a2 = np.pad(alpha, ((0, 1), (0, 1)))
            a2 = a2 * (1 - fx) + np.roll(a2, 1, 1) * fx
            alpha = a2 * (1 - fy) + np.roll(a2, 1, 0) * fy
            if col.ndim == 3:
                col = np.pad(col, ((0, 1), (0, 1), (0, 0)), mode="edge")
        h, w = alpha.shape
        x, y = int(math.floor(x)), int(math.floor(y))
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, W), min(y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        a = alpha[y0 - y:y1 - y, x0 - x:x1 - x] * opacity
        if col.ndim == 1:
            frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a[..., None]) + col * a[..., None]
        else:
            cc = col[y0 - y:y1 - y, x0 - x:x1 - x]
            frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a[..., None]) + cc * a[..., None]

    def glint_col(self, alpha, fg, t0, t, dur=0.55):
        """Per-pixel colour with a gold diagonal glint sweeping once across the word."""
        p = (t - t0 - 0.06) / dur
        if p < 0 or p > 1:
            return fg
        h, w = alpha.shape
        yy, xx = np.mgrid[0:h, 0:w]
        pos = (xx + (h - yy) * 0.45) / (w + h * 0.45)
        band = np.clip(1 - np.abs(pos - (p * 1.3 - 0.15)) / 0.06, 0, 1) ** 1.5 * 0.85
        return fg[None, None, :] * (1 - band[..., None]) + GOLD[None, None, :] * band[..., None]

    # ---------- frame ----------
    def frame(self, n):
        t = n / FPS
        s = self.s
        pulse, flash = self.beat_env(t)
        if t >= self.end_t:
            bg, fg = self.scheme(0)   # end card: light background
            idx = None
        else:
            idx = self.screen_at(t)
            bg, fg = self.scheme(max(idx, 0))  # pre-roll uses screen 0's colours
            if len(self.kicks) and t >= self.kicks[0]:
                # after the drop: colours swap on every kick (screen changes no longer flip)
                s0 = max(self.screen_at(self.kicks[0] - 1e-3), 0)
                bg, fg = self.scheme(s0 + int(np.searchsorted(self.kicks, t + 1e-6)))
        lum = 1 + 0.025 * pulse + 0.03 * flash
        lum *= (1 - 0.012 * (self.flick[n] < 0.975))  # faint flicker
        centre = 0.07 if bg.mean() < 128 else 0.035
        base = bg[None, None, :] * (1 - 0.10 * (1 - self.vig[..., None]))  # darker edges
        frame = base + (255 - bg)[None, None, :] * (centre * (1 + 0.6 * pulse)) * self.vig[..., None]
        frame = frame * lum
        txt_op = self.flick[n]

        intro = getattr(s, "INTRO", None)
        if intro and intro.get("kind") == "star" and t < intro["end"]:
            return self.draw_star_intro(t, intro["end"])
        if intro and intro.get("kind") == "skull" and t < intro["end"]:
            return self.draw_skull_intro(t, intro["end"])
        if t >= self.end_t:
            self.draw_end(frame, fg, t)
        elif idx is not None and idx >= 0:
            sc = s.SCREENS[idx]
            if sc["kind"] == "big":
                self.draw_big(frame, idx, sc, fg, t, txt_op, pulse)
            else:
                self.draw_phrase(frame, idx, sc, fg, t, txt_op)
        # logo bottom centre
        if t < self.end_t:
            lg = self.logo_s
            self.paste(frame, lg, (W - lg.shape[1]) / 2, H - lg.shape[0] - 44, fg, 0.92)
        return np.clip(frame, 0, 255).astype(np.uint8)

    def entrance(self, a, t, t0, glide, dy0, blur0=BLUR0):
        """Glide-up offset plus smooth motion blur (gaussian + vertical streak) that ends sharp."""
        x = (t - t0) / glide
        p = 1 - (1 - min(max(x, 0), 1)) ** 4
        dy = (1 - p) * dy0
        if x >= 1:
            return a, dy, 0
        vel = dy0 * 4 * (1 - min(x, 1)) ** 3 / glide / FPS      # px per frame
        a = vblur(a, vel * 1.2)
        a, pad = gblur(a, blur0 * (1 - min(x, 1)) ** 2.2)
        return a, dy - pad, pad

    def draw_star_intro(self, t, T):
        """Star intro sped up from the E211 reference: tiny sparkle at centre, grows exponentially while spinning
        clockwise (~65 deg, easing out), fills the screen with the first lyric's background colour at T."""
        light, dark = self.scheme(0)        # screen 0: bg (star colour), text colour (intro background)
        u = min(max(t / T, 0.0), 1.0)
        R = 10 * math.exp(math.log(300) * u ** 1.05)      # 10 px -> 3000 px: fully covers the frame by ~93%
        ang = 65 * (1 - (1 - u) ** 1.4)
        cy = H / 2 - 66 * max(0.0, (u - 0.78) / 0.22)        # slight upward drift as it fills (as in reference)
        base = dark[None, None, :] * (1 - 0.10 * (1 - self.vig[..., None]))
        frame = base + (255 - dark)[None, None, :] * 0.07 * self.vig[..., None]
        m = star_mask(R, ang, W / 2, cy)[..., None]
        lit = light[None, None, :] * (1 - 0.10 * (1 - self.vig[..., None])) \
            + (255 - light)[None, None, :] * (0.07 if light.mean() < 128 else 0.035) * self.vig[..., None]
        frame = frame * (1 - m) + lit * m       # same shading as the first lyric screen: seamless cut
        return np.clip(frame, 0, 255).astype(np.uint8)

    def draw_skull_intro(self, t, T):
        """Skull intro from the E190 reference (full res, motion-interpolated to 120 fps, ASTRE logo removed),
        time-resampled to end at T (nearest of the 240 fps optical-flow frames).
        Skull in screen 0's background colour on the text colour; hard cut to screen 0 at T."""
        if not hasattr(self, "_skull"):
            import subprocess
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "assets", "skull_intro_mask.mp4"),
                                  "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                                 capture_output=True, check=True).stdout
            self._skull = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
        light, dark = self.scheme(0)
        n = len(self._skull)
        x = min(n - 1.0, max(0.0, t / T * (n - 1)))
        m = self._skull[int(round(x))].astype(np.float32)[..., None] / 255   # nearest crisp 240 fps frame (no ghosting)
        base = dark[None, None, :] * (1 - 0.10 * (1 - self.vig[..., None]))
        frame = base + (255 - dark)[None, None, :] * 0.07 * self.vig[..., None]
        frame = frame * (1 - m) + light[None, None, :] * m
        lg = self.logo_s
        self.paste(frame, lg, (W - lg.shape[1]) / 2, H - lg.shape[0] - 44, light, 0.92)
        return np.clip(frame, 0, 255).astype(np.uint8)

    def draw_big(self, frame, idx, sc, fg, t, op, pulse):
        txt = current_text(sc["word"], t)
        px = self.big_px[idx]
        f = anton(px)
        bb = f.getbbox(txt)
        x0 = (W - (bb[2] - bb[0])) / 2 - bb[0] - 4
        te = last_change(sc["word"], t)          # a letter was just added: glide to the new centre
        if te is not None and te > sc["t"] + 1e-6 and t - te < SLIDE:
            pt = current_text(sc["word"], te - 1e-4)
            pb = f.getbbox(pt)
            px0 = (W - (pb[2] - pb[0])) / 2 - pb[0] - 4
            k = ease_out((t - te) / SLIDE)
            x0 = px0 * (1 - k) + x0 * k
            x0 = min(x0, W - 70 - (bb[2] - bb[0]) - bb[0])   # never touch the right edge mid-slide
        a, wpad = wave_word(txt, f, ("anton", px), t, x0, WAVE_A * 1.3)
        a, dy, pad = self.entrance(a, t, sc["t"], BIG_GLIDE, BIG_DY)
        cy = (bb[1] + bb[3]) / 2 + 4
        y = H / 2 - 20 - cy - wpad + dy
        opac = op * min(1.0, OP0 + (1 - OP0) * (t - sc["t"]) / 0.05)
        col = self.glint_col(a, fg, sc["t"], t)
        self.paste(frame, a, x0 - pad, y, col, opac)

    MAXW = 1560

    def split_point(self, full):
        """Line break for the FULL phrase (so words never jump lines while they appear): None = one line."""
        widths = [self.pf.getlength(w) for w in full]
        total = sum(widths) + self.space * (len(full) - 1)
        if total <= self.MAXW or len(full) < 2:
            return None
        best, bk = None, None
        for k in range(1, len(full)):
            l1 = sum(widths[:k]) + self.space * (k - 1)
            l2 = sum(widths[k:]) + self.space * (len(full) - k - 1)
            sc_ = max(l1, l2) + (0 if l1 >= l2 else 60)   # balanced, prefer the longer line on top
            if best is None or sc_ < best:
                best, bk = sc_, k
        return bk

    def phrase_layout(self, words, split=None):
        """x, y (top) of each word; 1 or 2 centred lines; the block is centred vertically."""
        widths = [self.pf.getlength(w) for w in words]
        lines = [list(range(len(words)))] if split is None or len(words) <= split else \
            [list(range(split)), list(range(split, len(words)))]
        asc, desc = self.pf.getmetrics()
        lh = int(PHRASE_PX * 1.12)
        top = H / 2 - 20 - (asc + desc) / 2 - 10 - (len(lines) - 1) * lh / 2
        xs, ys = [0.0] * len(words), [0.0] * len(words)
        for li, ln in enumerate(lines):
            tot = sum(widths[i] for i in ln) + self.space * (len(ln) - 1)
            x = (W - tot) / 2
            for i in ln:
                xs[i] = x; ys[i] = top + li * lh; x += widths[i] + self.space
        return xs, ys, widths

    def draw_phrase(self, frame, idx, sc, fg, t, op):
        words = sc["words"]
        split = self.split_point([longest(w) for _, w in words])
        shown = [(wt, w) for wt, w in words if t >= wt - 1e-6]
        texts = [current_text(w, t) for _, w in shown]
        xs, ys, widths = self.phrase_layout(texts, split)
        # smooth re-centring after the latest change (a word added or a held word gaining a letter)
        evs = [wt for wt, _ in shown[1:]] + [c for _, w in shown for c in changes(w)[1:]]
        evs = [e for e in evs if e <= t + 1e-6]
        if evs:
            te = max(evs)
            if t - te < SLIDE:
                prev = [(wt, w) for wt, w in words if te - 1e-4 >= wt - 1e-6]
                ptexts = [current_text(w, te - 1e-4) for _, w in prev]
                pxs, pys, _ = self.phrase_layout(ptexts, split)
                k = ease_out((t - te) / SLIDE)
                for i in range(len(xs)):
                    if i < len(pxs):
                        xs[i] = pxs[i] * (1 - k) + xs[i] * k
                        ys[i] = pys[i] * (1 - k) + ys[i] * k
                    elif split is None or i != split:   # new word rides on its left neighbour
                        xs[i] = xs[i - 1] + widths[i - 1] + self.space
                        ys[i] = ys[i - 1]
                    # (first word of line 2 starts at its final place)
        for i, ((wt, w), txt) in enumerate(zip(shown, texts)):
            a, wpad = wave_word(txt, self.pf, "fr", t, xs[i], WAVE_A)
            a, dy, pad = self.entrance(a, t, wt, GLIDE, GLIDE_DY, blur0=4.5)
            opac = op * min(1.0, OP0 + (1 - OP0) * (t - wt) / 0.05)
            col = self.glint_col(a, fg, wt, t, dur=0.45)
            self.paste(frame, a, xs[i] - 4 - pad, ys[i] - wpad + dy - 4, col, opac)
        for t_on, si in self.s.HANDLES:   # handle: fixed, left of the lyric block, tight under its last line
            if si == idx and t >= t_on:
                full = [current_text(w, t) for _, w in words]
                fxs, fys, _ = self.phrase_layout(full, split)
                asc, desc = self.pf.getmetrics()
                ha, _ = glyph(self.c["handle"], self.hf, "hf")
                self.paste(frame, ha, min(fxs) - 4, max(fys) + asc + desc - 8, fg,
                           op * min(1, (t - t_on) / 0.08))

    def draw_end(self, frame, fg, t):
        t0 = self.end_t
        f = fraunces(PHRASE_PX)
        a, wl = glyph("follow for more", f, "fr")
        p = ease_out((t - t0) / GLIDE)
        dy = (1 - p) * GLIDE_DY
        vel = GLIDE_DY * 3 * (1 - p) ** 2 / GLIDE / FPS if p < 1 else 0
        if vel > 1:
            a = vblur(a, vel * 1.3)
        has_title = bool(self.s.END_TITLE)
        y0 = H / 2 - (150 if has_title else 110)
        wave = WAVE_A * math.sin(2 * math.pi * t / WAVE_T)
        self.paste(frame, a, (W - a.shape[1]) / 2, y0 + dy + wave, fg, min(1, (t - t0) / 0.08 + 0.2))
        lg = self.logo_l
        q = ease_out((t - t0 - 0.12) / GLIDE)
        if t > t0 + 0.12:
            self.paste(frame, lg, (W - lg.shape[1]) / 2, y0 + 130 + (1 - q) * 50 + wave * 0.6, fg, min(1, q * 1.5))
        if has_title and t > t0 + 0.24:
            tf = fraunces(46, 500)
            ta, _ = glyph(self.s.END_TITLE, tf, "tf")
            r = ease_out((t - t0 - 0.24) / GLIDE)
            self.paste(frame, ta, (W - ta.shape[1]) / 2, y0 + 285 + (1 - r) * 40 + wave * 0.4, fg, min(1, r * 1.5))


def audio_filter(spec):
    """Fade out at the end; with AUDIO_CUT (tools/outro_cut.py) the TikTok outro jingle is cut off and silence kept."""
    cut = getattr(spec, "AUDIO_CUT", None)
    if cut is None:
        return f"afade=t=out:st={spec.END - 0.25:.3f}:d=0.25"
    c = cut - getattr(spec, "AUDIO_OFFSET", 0.0)
    return f"atrim=0:{c:.3f},afade=t=out:st={c - 0.12:.3f}:d=0.12,apad"


def main():
    spec_path, copy, out = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = load_spec(spec_path)
    R = Renderer(spec, copy)
    if "--preview" in sys.argv:
        times = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
        tiles = []
        for tt in times:
            im = Image.fromarray(R.frame(int(round(tt * FPS)))).resize((480, 270))
            ImageDraw.Draw(im).text((6, 4), f"{tt:.2f}", fill=(255, 0, 0))
            tiles.append(im)
        cols = 6
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (480 * cols, 270 * rows))
        for i, im in enumerate(tiles):
            sheet.paste(im, ((i % cols) * 480, (i // cols) * 270))
        sheet.save(out, quality=88)
        return
    nfr = int(round(spec.END * FPS))
    # 1) near-lossless intermediate, 2) two-pass x264 to ~7.2 MB with extra bits for the intro (fast full-screen
    #    motion starves under a flat bitrate cap and smears)
    tmp = out + ".hq.mkv"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-ss", str(getattr(spec, "AUDIO_OFFSET", 0.0)), "-i", spec.AUDIO,
           "-t", f"{spec.END:.3f}", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv420p",
           "-c:a", "pcm_s16le", "-af", audio_filter(spec), tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(nfr):
        p.stdin.write(R.frame(n).tobytes())
        if n % 300 == 0:
            print(f"{copy}: frame {n}/{nfr}", flush=True)
    p.stdin.close(); p.wait()
    MB = float(os.environ.get("TARGET_MB", "7.2"))
    vk = int(min(3600, MB * 8 * 1000 / spec.END - 140))
    xp = ""
    intro = getattr(spec, "INTRO", None)
    if intro:
        xp = f"zones=0,{int(intro['end'] * FPS) + 6},b=3.0"
    plog = out + ".2pass"
    base = ["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "libx264", "-preset", "slow", "-b:v", f"{vk}k",
            "-pix_fmt", "yuv420p", "-passlogfile", plog] + (["-x264-params", xp] if xp else [])
    subprocess.run(base + ["-pass", "1", "-an", "-f", "mp4", "/dev/null"], check=True)
    subprocess.run(base + ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    for x in [tmp] + [f for f in os.listdir(os.path.dirname(os.path.abspath(out)))
                      if f.startswith(os.path.basename(plog))]:
        try:
            os.remove(x if os.path.isabs(x) or x == tmp else os.path.join(os.path.dirname(os.path.abspath(out)), x))
        except OSError:
            pass
    print("wrote", out)


if __name__ == "__main__":
    main()
