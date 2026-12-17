#!/usr/bin/env python3
"""16:9 lyric / vinyl music video renderer (1920x1080, 30 fps).

Layout: synced lyrics on the left (or floating music notes when there are none), a spinning vinyl record with
the song's cover as its label on the right, title + artist + progress bar below it, over a blurred, beat-reactive
backdrop made from the cover itself, so it fits any song.

  python3 analyze.py projects/<name>                      (beats/kicks, same as the 9:16 template)
  python3 wide/render_wide.py projects/<name>             full render + 25 MB copy
  python3 wide/render_wide.py projects/<name> --stills 2,20,40   preview frames to output/stills/

config.json: title, artist, music, cover, musicStart, duration, fadeIn, fadeOut, handle, output, maxSizeMB,
             lyrics (optional .lrc file: "[mm:ss.xx] line"; times are song times, musicStart is subtracted),
             accent (optional [r,g,b] 0-255, default: the cover's most vivid colour), loudness (default -9).
"""
import json, math, os, re, subprocess, sys, random
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H, FPS = 1920, 1080, 30
FONT = lambda name, size: ImageFont.truetype(os.path.join(HERE, 'fonts', name), size)

# layout
DX, DY, DR = 1400, 445, 300          # disc centre + radius
LX0, LX1, LY = 130, 930, 540         # lyric column
G = {}                               # per-worker assets


def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def parse_lrc(path, start):
    out = []
    for line in open(path, encoding='utf8'):
        tags = re.findall(r'\[(\d+):(\d+(?:\.\d+)?)\]', line)
        text = re.sub(r'\[[^\]]*\]', '', line).strip()
        for m, s in tags:
            out.append((int(m) * 60 + float(s) - start, text))
    out.sort()
    return [(t, x) for t, x in out]


def vivid_colour(img):
    a = np.asarray(img.convert('RGB').resize((64, 64)), np.float32) / 255
    mx, mn = a.max(2), a.min(2)
    score = (mx - mn) * (0.3 + mx)
    if score.max() < 0.12:                   # black-and-white cover: use the brand gold
        return (255, 186, 90)
    i = np.unravel_index(score.argmax(), score.shape)
    c = a[i] / max(1e-3, a[i].max())
    return tuple(int(v * 255) for v in c)


def circle_mask(size, r, ss=4):
    m = Image.new('L', (size * ss, size * ss), 0)
    c = size * ss / 2
    ImageDraw.Draw(m).ellipse((c - r * ss, c - r * ss, c + r * ss, c + r * ss), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def make_disc(cover, accent):
    """Vinyl record RGBA, (2*DR+8) square, label = cover. Grooves + specks so rotation reads."""
    S = 2 * DR + 8
    ss = 2
    N = S * ss
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    c = N / 2
    r = np.hypot(xx - c, yy - c) / ss
    ang = np.arctan2(yy - c, xx - c)
    rng = np.random.default_rng(7)
    base = 13 + 5 * np.sin(r * 2.1) + 3 * np.sin(r * 0.37 + 1.3)            # micro grooves
    for g in (0.55, 0.68, 0.81):                                            # track gaps
        base += 10 * np.exp(-((r - DR * g) / 1.6) ** 2)
    base += 22 * np.exp(-((r - DR * 0.985) / 3.0) ** 2)                      # outer rim
    noise = rng.normal(0, 1, (N // 8, N // 8)).astype(np.float32)
    noise = np.asarray(Image.fromarray(noise).resize((N, N), Image.BILINEAR))
    base += 2.5 * noise
    specks = (rng.random((N, N)) > 0.99935).astype(np.float32) * 60         # dust that rotates with it
    base += specks
    # faint off-centre arc so spinning is visible on the black part
    base += 6 * np.exp(-((ang - 0.9) / 0.35) ** 2) * (r > DR * 0.45)
    v = np.clip(base, 0, 255)
    rgb = np.stack([v * 0.98, v * 0.98, v * 1.05], -1)
    img = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).resize((S, S), Image.LANCZOS).convert('RGBA')
    img.putalpha(circle_mask(S, DR))
    # label
    LR = int(DR * 0.42)
    lab = cover.convert('RGB').resize((2 * LR, 2 * LR), Image.LANCZOS)
    lab = ImageEnhance.Sharpness(lab).enhance(1.6)
    lab = lab.convert('RGBA'); lab.putalpha(circle_mask(2 * LR, LR - 1))
    img.alpha_composite(lab, (S // 2 - LR, S // 2 - LR))
    d = ImageDraw.Draw(img)
    cx = S / 2
    d.ellipse((cx - LR, cx - LR, cx + LR, cx + LR), outline=(0, 0, 0, 200), width=3)
    # centre sticker ring + spindle
    hr = int(LR * 0.27)
    hub = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hub)
    hd.ellipse((cx - hr, cx - hr, cx + hr, cx + hr), fill=(14, 14, 18, 255))
    hd.ellipse((cx - hr, cx - hr, cx + hr, cx + hr), outline=accent + (255,), width=3)
    sr = hr * 0.42
    hd.ellipse((cx - sr, cx - sr, cx + sr, cx + sr), fill=(200, 202, 210, 255))
    hd.ellipse((cx - sr * 0.45, cx - sr * 0.45, cx + sr * 0.45, cx + sr * 0.45), fill=(30, 30, 34, 255))
    img.alpha_composite(hub.filter(ImageFilter.GaussianBlur(0.6)))
    return img


def make_sheen():
    """Static light reflection on the vinyl (does not rotate, like a real record under a lamp)."""
    S = 2 * DR + 8
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    c = S / 2
    r = np.hypot(xx - c, yy - c)
    ang = np.arctan2(yy - c, xx - c)
    a = np.exp(-((np.sin(ang - 0.75)) / 0.28) ** 2) * 0.16                # two opposite light wedges
    a *= (r > DR * 0.43) * (r < DR * 0.99)
    a *= 0.6 + 0.4 * np.sin(r * 0.9) ** 2
    out = np.zeros((S, S, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = (a * 255).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out)


def make_glow(accent, size, radius, blur):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    d.ellipse((c - radius, c - radius, c + radius, c + radius), fill=accent + (255,))
    return im.filter(ImageFilter.GaussianBlur(blur))


def make_tonearm():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    px, py = DX + DR + 70, DY - DR + 20                 # pivot
    nx, ny = DX + DR * 0.52, DY + DR * 0.30             # needle
    ex, ey = px - 10, py + 230                          # elbow
    sil = (190, 192, 200, 255)
    d.line((px, py, ex, ey), fill=(20, 20, 24, 200), width=16)
    d.line((px, py, ex, ey), fill=sil, width=10)
    d.line((ex, ey, nx, ny), fill=sil, width=10)
    ang = math.atan2(ny - ey, nx - ex)
    hx, hy = nx + 28 * math.cos(ang), ny + 28 * math.sin(ang)
    pts = []
    for dx, dy in ((-30, -16), (30, -16), (30, 16), (-30, 16)):
        pts.append((hx + dx * math.cos(ang) - dy * math.sin(ang), hy + dx * math.sin(ang) + dy * math.cos(ang)))
    d.polygon(pts, fill=(60, 62, 70, 255), outline=sil)
    d.ellipse((px - 34, py - 34, px + 34, py + 34), fill=(40, 40, 46, 255), outline=sil, width=4)
    d.ellipse((px - 12, py - 12, px + 12, py + 12), fill=sil)
    shadow = im.copy().filter(ImageFilter.GaussianBlur(10))
    sh = np.asarray(shadow).copy(); sh[..., :3] = 0; sh[..., 3] = (sh[..., 3] * 0.6).astype(np.uint8)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.alpha_composite(Image.fromarray(sh), (12, 16))
    out.alpha_composite(im)
    return out


def text_img(text, font, fill=(255, 255, 255), glow=None, maxw=None, spacing=10, center=False):
    """Wrapped text block as RGBA (left aligned), with optional soft glow."""
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if maxw and font.getlength(t) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    asc, desc = font.getmetrics()
    lh = asc + desc + spacing
    wd = int(max([font.getlength(l) for l in lines] + [1])) + 60
    ht = lh * len(lines) + 60
    im = Image.new('RGBA', (wd, ht), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = 30 + ((wd - 60 - font.getlength(l)) / 2 if center else 0)
        d.text((x, 30 + i * lh), l, font=font, fill=fill + (255,))
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(14))
        ga = np.asarray(g).copy(); ga[..., :3] = glow; ga[..., 3] = (ga[..., 3] * 0.9).astype(np.uint8)
        base = Image.fromarray(ga); base.alpha_composite(im); im = base
    return im


def fade(img, a):
    if a >= 0.999: return img
    arr = np.asarray(img).copy()
    arr[..., 3] = (arr[..., 3] * max(0, a)).astype(np.uint8)
    return Image.fromarray(arr)


def init(proj):
    cfg = json.load(open(os.path.join(proj, 'config.json')))
    an = json.load(open(os.path.join(proj, 'analysis.json')))
    cover = Image.open(os.path.join(proj, cfg['cover'])).convert('RGB')
    accent = tuple(cfg['accent']) if cfg.get('accent') else vivid_colour(cover)
    G.update(cfg=cfg, an=an, accent=accent, dur=float(cfg['duration']))
    # backdrop: blurred cover, 12% oversized for drifting
    bw, bh = int(W * 1.12), int(H * 1.12)
    k = float(cfg.get('bgCrop', 1.0))            # use the cover's centre only (e.g. round covers cut from a screenshot)
    bsrc = cover.crop((int(cover.width * (1 - k) / 2), int(cover.height * (1 - k) / 2),
                       int(cover.width * (1 + k) / 2), int(cover.height * (1 + k) / 2)))
    cover_full, cover = cover, bsrc
    sc = max(bw / cover.width, bh / cover.height)
    bg = cover.resize((int(cover.width * sc) + 2, int(cover.height * sc) + 2), Image.LANCZOS)
    bg = bg.crop(((bg.width - bw) // 2, (bg.height - bh) // 2, (bg.width - bw) // 2 + bw, (bg.height - bh) // 2 + bh))
    bg = bg.filter(ImageFilter.GaussianBlur(70))
    bg = ImageEnhance.Color(bg).enhance(1.35)
    cover = cover_full
    G['bg'] = np.asarray(bg, np.float32)
    # darkening: stronger on the left (lyrics) and edges (vignette)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.55 * (((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.8)
    left = 0.62 + 0.38 * np.clip((xx - 200) / 1100, 0, 1)
    G['shade'] = (np.clip(vig, 0, 1) * left * 0.5)[..., None]
    G['disc'] = make_disc(cover, accent)
    G['sheen'] = make_sheen()
    G['glow'] = make_glow(accent, 2 * DR + 300, DR + 10, 55)
    G['arm'] = make_tonearm()
    # bokeh particles
    rnd = random.Random(3)
    G['bokeh'] = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), r=rnd.uniform(6, 34), vx=rnd.uniform(-8, 8),
                       vy=rnd.uniform(-16, -4), ph=rnd.uniform(0, 6.28), a=rnd.uniform(0.08, 0.28)) for _ in range(28)]
    G['bsprite'] = {}
    # fonts / text
    t_font = FONT('Inter-ExtraBold.otf', 60)
    title = cfg['title']
    while t_font.getlength(title) > 800 and t_font.size > 44:
        t_font = FONT('Inter-ExtraBold.otf', t_font.size - 2)
    G['title'] = text_img(title, t_font, glow=accent, maxw=820, center=True)   # wraps to 2 lines if still too long
    two = G['title'].height - 60 > t_font.size * 1.6
    a_font = FONT('Inter-Medium.otf', 30 if two else 34)
    while a_font.getlength(cfg.get('artist', '')) > 820 and a_font.size > 22:
        a_font = FONT('Inter-Medium.otf', a_font.size - 2)
    G['artist'] = text_img(cfg.get('artist', ''), a_font, fill=(205, 208, 215))
    G['ty'] = 760 if two else 790
    G['by'] = 16 if two else 0
    G['ay'] = G['ty'] + G['title'].height - 60 - 12
    G['small'] = FONT('Inter-SemiBold.otf', 24)
    G['handle'] = text_img(cfg.get('handle', ''), FONT('Inter-SemiBold.otf', 26), fill=(230, 230, 235))
    # lyrics
    lyr = cfg.get('lyrics')
    G['lyrics'] = parse_lrc(os.path.join(proj, lyr), float(cfg.get('musicStart', 0))) if lyr else []
    G['lbig'] = [text_img(t, FONT('Inter-ExtraBold.otf', 66), glow=accent, maxw=LX1 - LX0) for _, t in G['lyrics']]
    G['lsmall'] = [text_img(t, FONT('Inter-Bold.otf', 44), fill=(235, 235, 240), maxw=LX1 - LX0) for _, t in G['lyrics']]
    # music notes (no lyrics)
    nf = {s: FONT('DejaVuSans-Bold.ttf', s) for s in (54, 76, 100, 130)}
    G['notes'] = []
    for i in range(16):
        s = rnd.choice(list(nf))
        G['notes'].append(dict(img=text_img(rnd.choice('♪♫♬♩'), nf[s], glow=accent), x=rnd.uniform(LX0, LX1 - 60),
                               t0=rnd.uniform(0, 9), per=rnd.uniform(7, 11), sw=rnd.uniform(20, 60),
                               ph=rnd.uniform(0, 6.28), a=rnd.uniform(0.45, 0.9)))


def series(name, f):
    a = G['an'][name]
    return a[min(len(a) - 1, max(0, f))]


def bokeh_sprite(r, col):
    k = (int(r), col)
    if k not in G['bsprite']:
        s = int(r * 4)
        im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse((s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r), fill=col + (255,))
        G['bsprite'][k] = im.filter(ImageFilter.GaussianBlur(r * 0.45))
    return G['bsprite'][k]


def frame(f):
    cfg, acc, dur = G['cfg'], G['accent'], G['dur']
    t = f / FPS
    bass, kick, energy = series('bass', f), series('kick', f), series('energy', f)
    fin = ease(t / 0.9) if t < 0.9 else 1.0
    fout = ease((dur - t) / 1.0)
    vis = min(fin, fout)
    # backdrop drift + beat brightness
    bg = G['bg']
    ox = (bg.shape[1] - W) / 2 + math.sin(t * 0.11) * 70
    oy = (bg.shape[0] - H) / 2 + math.cos(t * 0.083) * 40
    x0, y0 = int(ox), int(oy)
    b = bg[y0:y0 + H, x0:x0 + W]
    lum = G['shade'] * (0.9 + 0.35 * bass + 0.25 * kick)
    img = Image.fromarray((b * lum * vis).clip(0, 255).astype(np.uint8)).convert('RGBA')
    # bokeh
    for p in G['bokeh']:
        x = (p['x'] + p['vx'] * t) % (W + 100) - 50
        y = (p['y'] + p['vy'] * t) % (H + 100) - 50
        a = p['a'] * (0.6 + 0.4 * math.sin(t * 0.7 + p['ph'])) * (0.7 + 0.6 * energy) * vis
        col = acc if p['r'] > 18 else (255, 255, 255)
        sp = fade(bokeh_sprite(p['r'], col), min(1, a))
        img.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height / 2)))
    # disc glow (beat)
    gl = fade(G['glow'], (0.35 + 0.55 * bass + 0.5 * kick) * vis)
    img.alpha_composite(gl, (DX - gl.width // 2, DY - gl.height // 2))
    # disc: 33 1/3 rpm, beat pulse
    sc = 1 + 0.028 * kick + 0.012 * bass
    ang = -(t * 200.0) % 360
    disc = G['disc'].rotate(ang, Image.BICUBIC)
    if abs(sc - 1) > 1e-3:
        s = int(disc.width * sc)
        disc = disc.resize((s, s), Image.BILINEAR)
    sh = G['sheen'].resize((disc.width, disc.width), Image.BILINEAR) if disc.width != G['sheen'].width else G['sheen']
    disc = disc.copy(); disc.alpha_composite(sh)
    # drop shadow
    img.alpha_composite(fade(disc, vis), (DX - disc.width // 2, DY - disc.height // 2))
    img.alpha_composite(fade(G['arm'], vis))
    # title / artist
    ti, ar = G['title'], G['artist']
    img.alpha_composite(fade(ti, vis), (DX - ti.width // 2, G['ty']))
    img.alpha_composite(fade(ar, vis), (DX - ar.width // 2, G['ay']))
    # progress bar
    ov = Image.new('RGBA', (W, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bx0, bx1, by = DX - 300, DX + 300, 40
    fr = min(1, t / dur)
    d.rounded_rectangle((bx0, by - 3, bx1, by + 3), 3, fill=(255, 255, 255, int(60 * vis)))
    d.rounded_rectangle((bx0, by - 3, bx0 + max(6, (bx1 - bx0) * fr), by + 3), 3, fill=acc + (int(255 * vis),))
    kx = bx0 + (bx1 - bx0) * fr
    d.ellipse((kx - 9, by - 9, kx + 9, by + 9), fill=(255, 255, 255, int(255 * vis)))
    mm = lambda s: f'{int(s // 60)}:{int(s % 60):02d}'
    d.text((bx0, by + 18), mm(t), font=G['small'], fill=(220, 220, 228, int(200 * vis)))
    d.text((bx1, by + 18), mm(dur), font=G['small'], fill=(220, 220, 228, int(200 * vis)), anchor='ra')
    img.alpha_composite(ov, (0, 918 + G['by']))
    # left column
    if G['lyrics']:
        draw_lyrics(img, t, vis, kick)
    else:
        draw_notes(img, t, vis, kick)
    hd = G['handle']
    img.alpha_composite(fade(hd, 0.55 * vis), (W - hd.width + 4, -8))
    return img.convert('RGB').tobytes()


def draw_lyrics(img, t, vis, kick):
    L = G['lyrics']
    idx = -1
    for i, (lt, _) in enumerate(L):
        if t >= lt: idx = i
    # smooth scroll: position moves from previous line to current over 0.35 s
    if idx >= 0:
        k = ease((t - L[idx][0]) / 0.35)
        pos = idx - 1 + k
    else:
        pos = -1 + 0.0
    gap = 34
    # heights of each line in its state (big if current)
    hs = [(G['lbig'][i] if i == idx else G['lsmall'][i]).height - 60 + gap for i in range(len(L))]
    cum = [0.0]
    for h in hs: cum.append(cum[-1] + h)
    fl = int(math.floor(pos))
    focus = (cum[fl] + (pos - fl) * hs[fl]) if fl >= 0 else (pos - fl - 1) * hs[0]
    ytop = lambda i: cum[i] - focus
    for i in range(max(0, idx - 3), min(len(L), idx + 5)):
        cur = i == idx
        im = G['lbig'][i] if cur else G['lsmall'][i]
        y = LY + ytop(i) - (G['lbig'][max(idx, 0)].height - 60) / 2
        dist = abs(i - pos)
        a = (1.0 if cur else max(0, 0.42 - 0.1 * dist)) * vis
        if cur:  # line pops in
            a *= ease((t - L[i][0]) / 0.25)
            prev = fade(G['lsmall'][i], 0.42 * vis * (1 - ease((t - L[i][0]) / 0.25)))
            img.alpha_composite(prev, (LX0 - 30, int(y) - 30))
        if a > 0.01 and -200 < y < H + 50:
            img.alpha_composite(fade(im, a), (LX0 - 30, int(y) - 30))


def draw_notes(img, t, vis, kick):
    for n in G['notes']:
        u = ((t + n['t0']) / n['per']) % 1.0             # 0 → 1 rising
        y = H + 80 - u * (H + 260)
        x = n['x'] + math.sin(t * 0.8 + n['ph']) * n['sw']
        a = n['a'] * math.sin(math.pi * u) * vis
        im = n['img']
        s = 1 + 0.18 * kick
        if s > 1.01:
            im = im.resize((int(im.width * s), int(im.height * s)), Image.BILINEAR)
        img.alpha_composite(fade(im, a), (int(x - im.width / 2), int(y - im.height / 2)))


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
            f = int(float(s) * FPS)
            p = os.path.join(sd, f'{os.path.basename(proj)}_{s}s.jpg')
            Image.frombytes('RGB', (W, H), frame(f)).save(p, quality=90); print(p)
        return
    raw = os.path.join(outdir, '.raw_' + cfg['output'])
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', raw],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, buf in enumerate(pool.imap(_w, [(proj, f) for f in range(n)], chunksize=6)):
            ff.stdin.write(buf)
            if i % 150 == 0: print(f'frame {i}/{n}', flush=True)
    ff.stdin.close(); ff.wait()
    out = os.path.join(outdir, cfg['output'])
    mux(proj, cfg, raw, out); os.remove(raw)
    print('video:', out)
    if cfg.get('maxSizeMB'): print('compressed:', compress(out, cfg['maxSizeMB']))


if __name__ == '__main__':
    main()
