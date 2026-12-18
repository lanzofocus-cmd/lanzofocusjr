#!/usr/bin/env python3
"""16:9 lyric / vinyl music video renderer (1920x1080, 30 fps), v2.

Left: synced lyrics, Apple-Music style (current line bright with word-by-word fill, neighbouring lines dimmed and
blurred, smooth scroll, "• • •" during long instrumental gaps), or a smooth audio spectrum when the song has no
lyrics. Right: spinning vinyl with the cover as its label, title + artist + progress bar. Backdrop: the cover,
heavily blurred, with drifting colour light, film grain and a vignette. Everything breathes with the beat.

  python3 analyze.py projects/<name>          beats/kicks/bands (same as the 9:16 template)
  python3 wide/lyrics.py projects/<name>      optional: auto lyrics with word timings -> lyrics.json (review it!)
  python3 wide/render_wide.py projects/<name>                    full render + 25 MB copy
  python3 wide/render_wide.py projects/<name> --stills 2,20,40   preview frames to output/stills/

config.json: title, artist, music, cover, musicStart, duration, fadeIn, fadeOut, handle, output, maxSizeMB,
             bgCrop (use the cover's centre for the backdrop), accent ([r,g,b]), loudness (default -9),
             lyrics: false to ignore lyrics.json, or an .lrc file name (line timings only).
"""
import json, math, os, re, subprocess, sys, random
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H, FPS = 1920, 1080, 30
_fonts = {}


def FONT(name, size):
    k = (name, size)
    if k not in _fonts: _fonts[k] = ImageFont.truetype(os.path.join(HERE, 'fonts', name), size)
    return _fonts[k]


DX, DY, DR = 1400, 430, 290          # disc centre + radius
LX0, LW, LY = 150, 800, 410          # lyric column left, width, focus line top
LFONT = ('Inter-ExtraBold.otf', 54)
G = {}


def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def vivid_colour(img):
    a = np.asarray(img.convert('RGB').resize((64, 64)), np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    score = (mx - mn) * (0.3 + mx)
    if score.max() < 0.12:                   # black-and-white cover: warm silver-gold
        return (236, 196, 140)
    i = np.unravel_index(score.argmax(), score.shape)
    c = a[i] / max(1e-3, a[i].max())
    return tuple(int(v * 255) for v in c)


def circle_mask(size, r, ss=4):
    m = Image.new('L', (size * ss, size * ss), 0)
    c = size * ss / 2
    ImageDraw.Draw(m).ellipse((c - r * ss, c - r * ss, c + r * ss, c + r * ss), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def make_disc(cover):
    S = 2 * DR + 8
    ss = 2
    N = S * ss
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    c = N / 2
    r = np.hypot(xx - c, yy - c) / ss
    ang = np.arctan2(yy - c, xx - c)
    rng = np.random.default_rng(7)
    base = 11 + 3.5 * np.sin(r * 2.3) + 2.5 * np.sin(r * 0.41 + 1.3)
    for g in (0.58, 0.71, 0.84):
        base += 7 * np.exp(-((r - DR * g) / 1.4) ** 2)
    base += 26 * np.exp(-((r - DR * 0.992) / 1.6) ** 2)                    # rim light
    noise = np.asarray(Image.fromarray(rng.normal(0, 1, (N // 6, N // 6)).astype(np.float32)).resize((N, N), Image.BILINEAR))
    base += 2.0 * noise
    base += (rng.random((N, N)) > 0.9994) * 45                             # dust (rotates, shows the spin)
    v = np.clip(base, 0, 255)
    rgb = np.stack([v, v, v * 1.04], -1)
    img = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).resize((S, S), Image.LANCZOS).convert('RGBA')
    img.putalpha(circle_mask(S, DR))
    LR = int(DR * 0.40)
    lab = cover.convert('RGB').resize((2 * LR, 2 * LR), Image.LANCZOS)
    lab = lab.convert('RGBA'); lab.putalpha(circle_mask(2 * LR, LR - 1))
    img.alpha_composite(lab, (S // 2 - LR, S // 2 - LR))
    # label edge shadow + hub
    ring = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(ring); cx = S / 2
    d.ellipse((cx - LR - 2, cx - LR - 2, cx + LR + 2, cx + LR + 2), outline=(0, 0, 0, 170), width=6)
    hr = LR * 0.27
    d.ellipse((cx - hr, cx - hr, cx + hr, cx + hr), fill=(10, 10, 12, 245))
    d.ellipse((cx - hr, cx - hr, cx + hr, cx + hr), outline=(255, 255, 255, 40), width=2)
    sr = hr * 0.32
    d.ellipse((cx - sr, cx - sr, cx + sr, cx + sr), fill=(205, 207, 214, 255))
    img.alpha_composite(ring.filter(ImageFilter.GaussianBlur(1.2)))
    return img


def make_sheen(accent):
    """Static lamp reflection + faint iridescence on the grooves (does not rotate)."""
    S = 2 * DR + 8
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    c = S / 2
    r = np.hypot(xx - c, yy - c)
    ang = np.arctan2(yy - c, xx - c)
    a = np.exp(-(np.sin(ang - 0.8) / 0.30) ** 2) * 0.13
    a *= (r > DR * 0.42) * (r < DR * 0.985) * (0.55 + 0.45 * np.sin(r * 0.75) ** 2)
    hue = 0.5 + 0.5 * np.sin(ang * 2 + r * 0.02)
    col = np.stack([255 - 40 * hue, 235 + 20 * hue, 255 * np.ones_like(hue)], -1)
    col = col * 0.7 + np.array(accent, np.float32) * 0.3
    out = np.zeros((S, S, 4), np.uint8)
    out[..., :3] = col.clip(0, 255).astype(np.uint8)
    out[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out)


def blob(col, size, alpha):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.hypot(xx - size / 2, yy - size / 2) / (size / 2)
    a = np.exp(-d * d * 3.2) * alpha
    out = np.zeros((size, size, 4), np.uint8)
    out[..., :3] = col
    out[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out)


def tracked(text, font, fill, track):
    """Single-line text with letter spacing, RGBA, tight box + 20 px pad."""
    wd = int(sum(font.getlength(ch) + track for ch in text) - track) + 40
    asc, desc = font.getmetrics()
    im = Image.new('RGBA', (max(wd, 41), asc + desc + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = 20
    for ch in text:
        d.text((x, 20), ch, font=font, fill=fill); x += font.getlength(ch) + track
    return im


def wrap(words, font, maxw):
    """Lay out words into rows: returns [(word_index, x, row)], rows."""
    sp = font.getlength(' ')
    out, x, row = [], 0.0, 0
    for i, w in enumerate(words):
        wl = font.getlength(w)
        if x > 0 and x + wl > maxw:
            x, row = 0.0, row + 1
        out.append((i, x, row)); x += wl + sp
    return out, row + 1


def fade(img, a):
    if a >= 0.999: return img
    arr = np.asarray(img).copy()
    arr[..., 3] = (arr[..., 3] * max(0.0, a)).astype(np.uint8)
    return Image.fromarray(arr)


# ---------------------------------------------------------------- lyrics
def load_lyrics(proj, cfg):
    if cfg.get('lyrics') is False: return []
    if isinstance(cfg.get('lyrics'), str):                     # .lrc: spread words over each line
        st, rows = float(cfg.get('musicStart', 0)), []
        for line in open(os.path.join(proj, cfg['lyrics']), encoding='utf8'):
            for m, s in re.findall(r'\[(\d+):(\d+(?:\.\d+)?)\]', line):
                rows.append((int(m) * 60 + float(s) - st, re.sub(r'\[[^\]]*\]', '', line).strip()))
        rows.sort(); out = []
        for k, (t0, tx) in enumerate(rows):
            t1 = rows[k + 1][0] - 0.2 if k + 1 < len(rows) else t0 + 3
            ws = tx.split() or ['']; dt = (t1 - t0) * 0.8 / len(ws)
            out.append(dict(start=t0, end=t1, words=[[w, t0 + i * dt, t0 + (i + 1) * dt] for i, w in enumerate(ws)]))
        return out
    p = os.path.join(proj, 'lyrics.json')
    if not os.path.exists(p): return []
    j = json.load(open(p))
    if isinstance(j, list):                                     # wide/lyrics.py output: [{words: [[start, end, text]]}]
        j = dict(manual=False, lines=[dict(start=l['start'], end=l['end'], words=[[w[2], w[0], w[1]] for w in l['words']])
                                      for l in j])
    if j.get('manual'): return [l for l in j['lines'] if l['words']]
    return reflow([w for l in j['lines'] for w in l['words']])


def reflow(words, maxn=8):
    """Re-split words into short singable lines: at pauses, punctuation, new capitalised phrases, max 6 words."""
    out, cur = [], []
    for w in words:
        if cur:
            prev = cur[-1][0]
            brk = (w[1] - cur[-1][2] > 0.5 or len(cur) >= maxn
                   or (prev[-1:] in ',.?!' and len(cur) >= 2)
                   or (w[0][:1].isupper() and not w[0].startswith(("I'", 'I ')) and w[0] != 'I' and len(cur) >= 2))
            if brk: out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    return [dict(start=l[0][1], end=l[-1][2], words=l) for l in out]


def prep_lyrics():
    font = FONT(*LFONT)
    asc, desc = font.getmetrics(); lh = int((asc + desc) * 1.08)
    G['lh'] = lh
    for l in G['lyrics']:
        words = [w[0] for w in l['words']]
        lay, rows = wrap(words, font, LW)
        l['lay'], l['rows'] = lay, rows
        l['h'] = rows * lh
        im = Image.new('RGBA', (LW + 80, rows * lh + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i, x, row in lay:
            d.text((40 + x, 30 + row * lh), words[i], font=font, fill=(255, 255, 255, 255))
        l['img'] = im
        l['near'] = fade(im.filter(ImageFilter.GaussianBlur(1.6)), 0.40)
        l['far'] = fade(im.filter(ImageFilter.GaussianBlur(3.5)), 0.22)
        sh = np.asarray(im.filter(ImageFilter.GaussianBlur(10))).copy(); sh[..., :3] = 0
        sh[..., 3] = (sh[..., 3] * 0.55).astype(np.uint8)
        l['shadow'] = Image.fromarray(sh)
        # per-word sprites for the live (current) line
        l['wimg'] = []
        for i, x, row in lay:
            wi = Image.new('RGBA', (int(font.getlength(words[i])) + 8, lh + 20), (0, 0, 0, 0))
            ImageDraw.Draw(wi).text((4, 10), words[i], font=font, fill=(255, 255, 255, 255))
            l['wimg'].append(wi)
    build_entries()


def build_entries():
    """Lyric lines plus "• • •" slots for instrumental gaps (intro, long breaks, outro)."""
    L, E = G['lyrics'], []
    if L[0]['start'] > 2.5: E.append(dict(kind='dots', start=0.0))
    for i, l in enumerate(L):
        E.append(dict(kind='line', start=l['start'] - 0.12, l=l))
        nxt = L[i + 1]['start'] if i + 1 < len(L) else G['dur']
        if nxt - l['end'] > 3.5: E.append(dict(kind='dots', start=l['end'] + 0.9))
    for i, e in enumerate(E):
        e['next'] = E[i + 1]['start'] if i + 1 < len(E) else 1e9
    G['E'] = E


def draw_lyrics(img, t, vis, kick):
    E, lh, gapH = G['E'], G['lh'], 46
    idx = -1
    for i, e in enumerate(E):
        if t >= e['start']: idx = i
    def h(e):
        if e['kind'] == 'line': return e['l']['h'] + gapH
        return (lh + gapH) * max(0.0, ease((t - e['start']) / 0.5) - ease((t - e['next']) / 0.5))
    hs = [h(e) for e in E]
    cum = [0.0]
    for v in hs: cum.append(cum[-1] + v)
    pos = idx - 1 + ease((t - E[idx]['start']) / 0.5) if idx >= 0 else -1.0
    fl = math.floor(pos)
    focus = cum[fl] + (pos - fl) * hs[fl] if fl >= 0 else 0.0
    for i in range(max(0, idx - 2), min(len(E), idx + 4)):
        e = E[i]
        y = LY + cum[i] - focus
        if y < -300 or y > H + 40: continue
        if e['kind'] == 'dots':
            a = hs[i] / (lh + gapH)
            if a > 0.02: draw_dots(img, t, y, vis * a, kick)
            continue
        if i == idx:
            draw_live(img, e['l'], y, t, vis)
            continue
        d = sum(1 for j in range(min(i, idx) + 1, max(i, idx) + 1) if E[j]['kind'] == 'line') if idx >= 0 else i + 1
        src = e['l']['near'] if d <= 1 else e['l']['far']
        a = vis * (1.0 if d <= 1 else 0.7 if d == 2 else 0.35)
        a *= 1 - ease((y - 820) / 160) if y > 820 else 1.0           # fade toward the bottom edge
        a *= ease((y + 40) / 160) if y < 120 else 1.0                 # and the top edge
        img.alpha_composite(fade(src, a), (LX0 - 40, int(y) - 30))


def draw_live(img, l, y, t, vis):
    k = ease((t - (l['start'] - 0.12)) / 0.35) * (1 - ease((t - l['end'] - 1.2) / 0.6))                      # brightness ramps in as it becomes current
    img.alpha_composite(fade(l['shadow'], vis * k), (LX0 - 40, int(y) - 30))
    img.alpha_composite(fade(l['near'], vis * (1 - k)), (LX0 - 40, int(y) - 30))
    base = 0.36
    for (i, x, row), wi, (w, ws, we) in zip(l['lay'], l['wimg'], l['words']):
        p = ease((t - ws) / max(0.12, min(0.5, we - ws)))           # word fills as it is sung
        a = (base + (1 - base) * p) * k * vis
        lift = -4 * p * (1 - ease((t - we) / 0.3)) if p > 0 else 0   # tiny lift on the sung word
        img.alpha_composite(fade(wi, a), (int(LX0 + x - 4), int(y + row * G['lh'] - 10 + lift)))


def draw_dots(img, t, y, vis, kick):
    for j in range(3):
        ph = (t * 1.6 - j * 0.33) % 2.0
        a = 0.35 + 0.65 * ease(1 - abs(ph - 0.5) * 2) if ph < 1 else 0.35
        r = 9 + 3 * (a - 0.35) + 2 * kick
        x = LX0 + 12 + j * 40
        cy = y + G['lh'] / 2
        dot = G['dot']
        s = int(dot.width * r / 12)
        im = dot.resize((s, s), Image.BILINEAR)
        img.alpha_composite(fade(im, a * vis), (int(x - s / 2), int(cy - s / 2)))


# ---------------------------------------------------------------- spectrum (instrumentals)
def draw_spectrum(img, f, vis):
    bands = G['an']['bands']
    n = 44
    acc = np.zeros(64)
    for k in range(-2, 3):
        acc += np.array(bands[min(len(bands) - 1, max(0, f + k))]) * (3 - abs(k))
    acc /= 9
    xs = np.linspace(0, 1, n)
    v = np.interp(xs * 0.8 * 63, np.arange(64), acc)              # skip the very top bands
    v = v * (0.75 + 0.5 * xs)                                     # lift the highs a little
    v = np.convolve(v, [0.25, 0.5, 0.25], 'same')
    ov = Image.new('RGBA', (LW + 40, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    cy, bw = 280, 7
    step = LW / n
    acc_c = G['accent']
    for i, val in enumerate(v):
        h = 6 + 230 * float(val) ** 1.3
        x = 20 + i * step
        c = tuple(int(255 * (1 - 0.35 * i / n) + acc_c[k] * 0.35 * i / n) for k in range(3))
        d.rounded_rectangle((x, cy - h, x + bw, cy + h), radius=bw / 2, fill=c + (230,))
    glow = ov.filter(ImageFilter.GaussianBlur(12))
    img.alpha_composite(fade(glow, 0.55 * vis), (LX0 - 20, 270))
    img.alpha_composite(fade(ov, 0.9 * vis), (LX0 - 20, 270))
    lab = G['inst']
    img.alpha_composite(fade(lab, 0.5 * vis), (LX0 - 20, 750))


# ---------------------------------------------------------------- setup + frame
def init(proj):
    cfg = json.load(open(os.path.join(proj, 'config.json')))
    an = json.load(open(os.path.join(proj, 'analysis.json')))
    cover = Image.open(os.path.join(proj, cfg['cover'])).convert('RGB')
    accent = tuple(cfg['accent']) if cfg.get('accent') else vivid_colour(cover)
    G.update(cfg=cfg, an=an, accent=accent, dur=float(cfg['duration']))
    k = float(cfg.get('bgCrop', 1.0))
    bsrc = cover.crop((int(cover.width * (1 - k) / 2), int(cover.height * (1 - k) / 2),
                       int(cover.width * (1 + k) / 2), int(cover.height * (1 + k) / 2)))
    bw, bh = int(W * 1.1), int(H * 1.1)
    sc = max(bw / bsrc.width, bh / bsrc.height)
    bg = bsrc.resize((int(bsrc.width * sc) + 2, int(bsrc.height * sc) + 2), Image.LANCZOS)
    bg = bg.crop(((bg.width - bw) // 2, (bg.height - bh) // 2, (bg.width - bw) // 2 + bw, (bg.height - bh) // 2 + bh))
    bg = ImageEnhance.Color(bg.filter(ImageFilter.GaussianBlur(90))).enhance(1.25)
    G['bg'] = np.asarray(bg, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.7 * (((xx - W * 0.55) / (W * 0.6)) ** 2 * 0.55 + ((yy - H / 2) / (H * 0.62)) ** 2 * 0.75)
    left = 0.55 + 0.45 * np.clip((xx - 150) / 1200, 0, 1)
    G['shade'] = (np.clip(vig, 0.05, 1) * left * 0.42)[..., None]
    rng = np.random.default_rng(11)
    G['grain'] = [rng.normal(0, 5.5, (H, W, 1)).astype(np.float32) for _ in range(4)]
    a2 = tuple(int(255 - (255 - c) * 0.35) for c in accent)
    dark = float(G['bg'].mean()) < 40
    G['blobs'] = [blob(accent, 1100, 0.30 if dark else 0.20), blob(a2, 900, 0.18 if dark else 0.12)]
    G['disc'] = make_disc(cover)
    G['sheen'] = make_sheen(accent)
    G['dshadow'] = blob((0, 0, 0), 2 * DR + 260, 0.75)
    G['dglow'] = blob(accent, 2 * DR + 340, 0.55)
    # text
    title = cfg['title']
    tf = FONT('Inter-Bold.otf', 54)
    while tf.getlength(title) > 820 and tf.size > 40: tf = FONT('Inter-Bold.otf', tf.size - 2)
    lay, rows = wrap(title.split(), tf, 860)
    asc, desc = tf.getmetrics(); lh = int((asc + desc) * 1.05)
    words = title.split()
    rowsw = [sum(tf.getlength(words[i]) + tf.getlength(' ') for i, x, r in lay if r == rr) - tf.getlength(' ') for rr in range(rows)]
    ti = Image.new('RGBA', (920, rows * lh + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(ti)
    for i, x, r in lay:
        d.text((460 - rowsw[r] / 2 + x, 20 + r * lh), words[i], font=tf, fill=(255, 255, 255, 255))
    G['title'] = ti
    af = FONT('Inter-SemiBold.otf', 24)
    art = cfg.get('artist', '').upper()
    while af.getlength(art) + 3 * len(art) > 860 and af.size > 16: af = FONT('Inter-SemiBold.otf', af.size - 1)
    G['artist'] = tracked(art, af, (255, 255, 255, 255), 3)
    G['ty'] = 770 - (rows - 1) * 30
    G['ay'] = G['ty'] + rows * lh + 22 - 20
    G['by'] = G['ay'] + 70
    G['small'] = FONT('Inter-Medium.otf', 20)
    G['handle'] = tracked(cfg.get('handle', ''), FONT('Inter-SemiBold.otf', 20), (255, 255, 255, 255), 1)
    G['inst'] = tracked('INSTRUMENTAL', FONT('Inter-SemiBold.otf', 20), (255, 255, 255, 255), 6)
    dot = Image.new('RGBA', (48, 48), (0, 0, 0, 0))
    ImageDraw.Draw(dot).ellipse((12, 12, 36, 36), fill=(255, 255, 255, 255))
    G['dot'] = dot
    G['lyrics'] = load_lyrics(proj, cfg)
    if G['lyrics']: prep_lyrics()


def series(name, f):
    a = G['an'][name]
    return a[min(len(a) - 1, max(0, f))]


def frame(f):
    acc, dur = G['accent'], G['dur']
    t = f / FPS
    bass, kick, energy = series('bass', f), series('kick', f), series('energy', f)
    vis = min(ease(t / 0.9), ease((dur - t) / 1.0))
    # backdrop
    bg = G['bg']
    x0 = int((bg.shape[1] - W) / 2 + math.sin(t * 0.09) * 60)
    y0 = int((bg.shape[0] - H) / 2 + math.cos(t * 0.07) * 35)
    b = bg[y0:y0 + H, x0:x0 + W] * (G['shade'] * (0.92 + 0.25 * bass + 0.18 * kick))
    b = b * (0.25 + 0.75 * vis) + G['grain'][f % 4]
    img = Image.fromarray(b.clip(0, 255).astype(np.uint8)).convert('RGBA')
    for j, bl in enumerate(G['blobs']):
        px = W * (0.62 + 0.25 * math.sin(t * (0.05 + 0.03 * j) + j * 2.1)) - bl.width / 2
        py = H * (0.45 + 0.30 * math.cos(t * (0.04 + 0.02 * j) + j)) - bl.height / 2
        img.alpha_composite(fade(bl, (0.7 + 0.5 * energy) * vis), (int(px), int(py)))
    # disc: shadow, glow, record, static sheen
    img.alpha_composite(fade(G['dshadow'], vis), (DX - G['dshadow'].width // 2 + 26, DY - G['dshadow'].height // 2 + 34))
    img.alpha_composite(fade(G['dglow'], (0.25 + 0.35 * bass + 0.45 * kick) * vis), (DX - G['dglow'].width // 2, DY - G['dglow'].height // 2))
    intro = ease(t / 1.2)
    sc = (0.94 + 0.06 * intro) * (1 + 0.018 * kick)
    disc = G['disc'].rotate(-(t * 200.0) % 360, Image.BICUBIC)
    disc.alpha_composite(G['sheen'])
    if abs(sc - 1) > 1e-3:
        s = int(disc.width * sc); disc = disc.resize((s, s), Image.BICUBIC)
    img.alpha_composite(fade(disc, vis), (DX - disc.width // 2, DY - disc.height // 2))
    # title / artist / progress
    ti, ar = G['title'], G['artist']
    rise = int(14 * (1 - intro))
    img.alpha_composite(fade(ti, vis), (DX - ti.width // 2, G['ty'] + rise))
    img.alpha_composite(fade(ar, 0.62 * vis), (DX - ar.width // 2, G['ay'] + rise))
    ov = Image.new('RGBA', (W, 80), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    bx0, bx1, by = DX - 290, DX + 290, 20
    fr = min(1, t / dur); kx = bx0 + (bx1 - bx0) * fr
    d.rounded_rectangle((bx0, by - 2, bx1, by + 2), 2, fill=(255, 255, 255, 60))
    d.rounded_rectangle((bx0, by - 2, max(bx0 + 4, kx), by + 2), 2, fill=(255, 255, 255, 235))
    d.ellipse((kx - 7, by - 7, kx + 7, by + 7), fill=(255, 255, 255, 255))
    mm = lambda s: f'{int(s // 60)}:{int(s % 60):02d}'
    d.text((bx0, by + 16), mm(t), font=G['small'], fill=(255, 255, 255, 150))
    d.text((bx1, by + 16), '-' + mm(max(0, dur - t)), font=G['small'], fill=(255, 255, 255, 150), anchor='ra')
    img.alpha_composite(fade(ov, vis), (0, G['by'] + rise))
    # left column
    if G['lyrics']:
        draw_lyrics(img, t, vis, kick)
    else:
        draw_spectrum(img, f, vis)
    hd = G['handle']
    img.alpha_composite(fade(hd, 0.45 * vis), (W - hd.width - 18, 14))
    return img.convert('RGB').tobytes()


def _w(args):
    proj, f = args
    if not G: init(proj)
    return frame(f)


def mux(proj, cfg, video, out):
    song = os.path.join(proj, cfg['music'])
    st, ln = float(cfg.get('musicStart', 0)), float(cfg['duration'])
    fi, fo, target = cfg.get('fadeIn', 0.8), cfg.get('fadeOut', 0.9), cfg.get('loudness', -9)
    fades = f'afade=t=in:st=0:d={fi},afade=t=out:st={ln - fo:.3f}:d={fo}'
    meas = subprocess.run(['ffmpeg', '-hide_banner', '-ss', str(st), '-t', str(ln), '-i', song, '-af', f'{fades},ebur128',
                           '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', meas)
    gain = target - float(m[-1]) if m else 0
    af = f'{fades},volume={gain:.2f}dB,alimiter=limit=0.82:attack=3:release=60:level=disabled'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-ss', str(st), '-t', str(ln), '-i', song, '-map', '0:v',
                    '-map', '1:a', '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '256k', '-ar', '44100',
                    '-movflags', '+faststart', '-shortest', out], check=True)


def compress(src, mb):
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src]))
    vk = int(mb * 0.94 * 8 * 1024 * 1024 / dur / 1000 - 192)
    out = src.replace('.mp4', f'_{mb}mb.mp4')
    log = os.path.join(os.path.dirname(src), '.x265_' + os.path.basename(src))
    base = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-c:v', 'libx265', '-preset', 'slow', '-b:v', f'{vk}k', '-pix_fmt', 'yuv420p']
    subprocess.run(base + ['-x265-params', f'pass=1:stats={log}:log-level=error', '-an', '-f', 'null', '-'], check=True)
    subprocess.run(base + ['-x265-params', f'pass=2:stats={log}:log-level=error', '-map', '0:v', '-map', '0:a', '-tag:v', 'hvc1',
                           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    for f in os.listdir(os.path.dirname(src)):
        if f.startswith('.x265_' + os.path.basename(src)): os.remove(os.path.join(os.path.dirname(src), f))
    return out


def main():
    proj = sys.argv[1].rstrip('/')
    if not os.path.isabs(proj): proj = os.path.join(ROOT, proj)
    cfg = json.load(open(os.path.join(proj, 'config.json')))
    outdir = os.path.join(ROOT, 'output'); os.makedirs(outdir, exist_ok=True)
    n = int(round(float(cfg['duration']) * FPS))
    if '--stills' in sys.argv:
        init(proj)
        sd = os.path.join(outdir, 'stills'); os.makedirs(sd, exist_ok=True)
        for s in sys.argv[sys.argv.index('--stills') + 1].split(','):
            p = os.path.join(sd, f'{os.path.basename(proj)}_{s}s.jpg')
            Image.frombytes('RGB', (W, H), frame(int(float(s) * FPS))).save(p, quality=90); print(p)
        return
    raw = os.path.join(outdir, '.raw_' + cfg['output'])
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', raw],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, buf in enumerate(pool.imap(_w, [(proj, f) for f in range(n)], chunksize=6)):
            ff.stdin.write(buf)
            if i % 300 == 0: print(f'frame {i}/{n}', flush=True)
    ff.stdin.close(); ff.wait()
    out = os.path.join(outdir, cfg['output'])
    mux(proj, cfg, raw, out); os.remove(raw)
    print('video:', out)
    if cfg.get('maxSizeMB'): print('compressed:', compress(out, cfg['maxSizeMB']))


if __name__ == '__main__':
    main()
