#!/usr/bin/env python3
"""Kinetic-typography "lyric edit" renderer (the burgundy/cream and white/black text edits).

Styles
  burgundy  Deep Burgundy #4B0D0D / Warm Cream #F5DCAB. The background flips between the two on every card,
            phrases build word by word (blur-in + light sheen on the newest word), single *WORDS* slam in huge in
            a condensed face, a small star sits at the bottom centre, the video opens on a spinning star wipe.
            Watermark: the lanzowavvvv_ logo (assets/logo_lanzowavvvv.png) bottom centre, tinted to the text colour.
  mono      Off-white page, black grotesk text left-aligned, words blur in, cards smear out sideways.
            Same logo watermark, bottom centre.

scenes.py
  STYLE = "burgundy" | "mono"; FONT = "serif" | "sans" (burgundy phrase face); TITLE = "two words";
  OUTPUT, MUSIC, DROP_LINE as usual;  LINES = ["this is / my *QUIET* / *COMEBACK*", ...]
    "/" starts a new card, *WORD* is a full-screen punch card. Then:  from typo import prep; SPOKEN, SPEC = prep(LINES)

Usage (called by build.sh when scenes.py sets STYLE):
  python3 typo.py timings.json out_silent.mp4 scenes.py [beats.json] [cuts.json]
"""
import importlib.util, json, math, os, re, subprocess, sys
import intros
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = int(os.environ.get('LYRIC_FPS', '30'))  # 30 default; 60/120 for smoother motion (re-render)
HERE = os.path.dirname(os.path.abspath(__file__))
FD = os.path.join(HERE, "assets", "fonts")
BURG = (0x4B, 0x0D, 0x0D)
CREAM = (0xF5, 0xDC, 0xAB)
PAPER = (247, 246, 243)
INK = (22, 22, 22)


# ------------------------------------------------------------------ script markup
def parse(line):
    """'a b / *BIG* c' -> [(kind, [words])...] with kind 'p' (phrase) or 'x' (punch)."""
    cards = []
    bar = line.lstrip().startswith("#")  # "#" line: phrases sit on a full-width highlight bar
    if bar:
        line = line.lstrip()[1:]
    for chunk in line.split("/"):
        cur = []
        for tok in chunk.split():
            if tok.startswith("*") and tok.rstrip(",.!?").endswith("*") and len(tok) > 2:
                if cur:
                    cards.append(("p", cur)); cur = []
                word = tok[1:].rstrip(",.!?")[:-1] + tok[len(tok.rstrip(",.!?")):]  # strip only the outer *...* (keeps "F*CK")
                parts = word.split("-") if "-" in word.strip("-") else [word]
                for k in range(len(parts)):  # *BO-DY* -> "BO" then "BODY" on the next syllable
                    cards.append(("x", ["".join(parts[:k + 1])]))
            else:
                cur.append(tok)
        if cur:
            cards.append(("p", cur))
    return [("b" if bar and k == "p" else k, ws) for k, ws in cards]


def spoken(line):
    s = re.sub(r"\s+", " ", line.replace("/", " ").replace("*", "")).strip()
    s = s.lower()  # punch words are caps on screen only; the voice reads plain sentence case
    s = re.sub(r"\bi\b", "I", s)
    s = re.sub(r"\bi'", "I'", s)
    return s[:1].upper() + s[1:] if s else s


def prep(lines):
    return [spoken(l) for l in lines], list(lines)


# ------------------------------------------------------------------ helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def mix(a, b, p):
    return tuple(int(a[i] + (b[i] - a[i]) * p) for i in range(3))


_fonts = {}


def font(kind, size):
    k = (kind, size)
    if k in _fonts:
        return _fonts[k]
    if kind == "serif":
        f = ImageFont.truetype(os.path.join(FD, "Fraunces.ttf"), size)
        f.set_variation_by_axes([144, 800, 100, 0])
    elif kind == "sans":
        f = ImageFont.truetype(os.path.join(FD, "Archivo.ttf"), size)
        f.set_variation_by_axes([620, 100])
    elif kind == "cond":  # condensed grotesk for the moving-text style
        f = ImageFont.truetype(os.path.join(FD, "Archivo.ttf"), size)
        f.set_variation_by_axes([560, 62])
    elif kind == "grotesk":
        f = ImageFont.truetype(os.path.join(FD, "Archivo.ttf"), size)
        f.set_variation_by_axes([430, 92])
    elif kind == "punch":
        f = ImageFont.truetype(os.path.join(FD, "Anton.ttf"), size)
    elif kind == "sig":
        f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf", size)
    else:
        f = ImageFont.truetype(os.path.join(FD, "Archivo.ttf"), size)
        f.set_variation_by_axes([500, 100])
    _fonts[k] = f
    return f


def star_pts(cx, cy, r, rot=0.0, inner=0.45, n=5):
    pts = []
    for i in range(n * 2):
        a = rot - math.pi / 2 + i * math.pi / n
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


_sprite = {}


def sprite(text, kind, size, color, blur=0, smear=0, vtrail=0):
    """White-on-transparent word image tinted to color; cached, padded for blur.
    vtrail = vertical motion-blur trail (px) below the word, for words rising into place (SMOOTH)."""
    key = (text, kind, size, color, int(blur), int(smear), int(vtrail))
    if key in _sprite:
        return _sprite[key]
    f = font(kind, size)
    l, t, r, b = f.getbbox(text)
    pad = int(max(blur, smear, vtrail) * 3) + 8
    im = Image.new("L", (r - l + pad * 2, b - t + pad * 2), 0)
    ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=255)
    if vtrail:  # one-sided streak: the word is moving up, its blur trails below it (fading)
        k = int(vtrail)
        arr = np.asarray(im, dtype=np.float32)
        acc = np.zeros_like(arr); wsum = 0.0
        for dy in range(0, k + 1, max(1, k // 10)):
            wgt = 1.0 - 0.7 * dy / max(1, k)
            acc += np.roll(arr, dy, axis=0) * wgt; wsum += wgt
        im = Image.fromarray(np.clip(acc / wsum * 1.15, 0, 255).astype(np.uint8))
    if smear:
        k = int(smear)
        arr = np.asarray(im, dtype=np.float32)
        acc = np.zeros_like(arr)
        for dx in range(-k, k + 1, max(1, k // 6)):
            acc += np.roll(arr, dx, axis=1)
        acc /= len(range(-k, k + 1, max(1, k // 6)))
        im = Image.fromarray(acc.astype(np.uint8))
    if blur >= 1:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", im.size, color + (0,))
    out.putalpha(im)
    res = (out, l - pad, t - pad)
    if len(_sprite) > 4000:
        _sprite.clear()
    _sprite[key] = res
    return res


def expo(x):
    """Ease-out expo: most of the move in the first frames (reads on time), long soft settle."""
    x = max(0.0, min(1.0, x))
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def paste(layer, text, kind, size, color, x, y, alpha=1.0, blur=0, smear=0, vtrail=0):
    """Draw text with its (font-space) origin at x, y."""
    if alpha <= 0.01:
        return
    im, ox, oy = sprite(text, kind, size, color, round(blur), round(smear), round(vtrail / 2) * 2)
    if alpha < 0.99:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v, a=alpha: int(v * a)))
    layer.alpha_composite(im, (int(x + ox), int(y + oy)))


LOGO = os.path.join(HERE, "assets", "logo_lanzowavvvv.png")
LOGO_W = 330
_logo = {}


ASTRE_MASK = os.path.join(HERE, "assets", "astre", "astre_mask.png")
ENDLOGO_W = 760


def logo(color, width):
    """The signature logo (transparent PNG, or the ASTRE alpha mask) tinted to color, scaled to width."""
    k = (LOGO, color, width)
    if k not in _logo:
        raw = Image.open(LOGO)
        a = raw.getchannel("A") if raw.mode == "RGBA" else raw.convert("L")
        bb = a.getbbox()
        if bb and LOGO == ASTRE_MASK:  # the mask is padded: crop to the artwork
            a = a.crop((max(0, bb[0] - 6), max(0, bb[1] - 6), bb[2] + 6, bb[3] + 6))
        a = a.resize((width, round(a.height * width / a.width)), Image.LANCZOS)
        im = Image.new("RGBA", a.size, color + (0,))
        im.putalpha(a)
        _logo[k] = im
    return _logo[k]


def text_fx(layer, T, kick):
    """Wavy wobble (rows shift on two sine waves, harder on beats), gold vertical gradient and a white glint
    sweeping diagonally across the letters. Works on the text's bounding box only."""
    bb = layer.getbbox()
    if not bb:
        return layer
    pad = 24
    x0, y0, x1, y1 = max(0, bb[0] - pad), max(0, bb[1] - pad), min(W, bb[2] + pad), min(H, bb[3] + pad)
    L = np.asarray(layer.crop((x0, y0, x1, y1)), dtype=np.float32)
    h, w = L.shape[:2]
    ys = np.arange(y0, y1)
    # wobbly letter edges: small fast ripples both ways (no shear), a little stronger on each beat, plus a sway
    xs = np.arange(x0, x1)
    a1 = 1.0 + 0.4 * kick
    sway = 0.0
    sx = 1.6 * a1 * np.sin(ys / 26.0 + T * 2.2) + sway
    sy = 4.5 * a1 * np.sin(xs / 70.0 - T * 2.6)  # clear, slow wave travelling along the text
    ix = np.clip(np.round(np.arange(w)[None, :] - sx[:, None]).astype(int), 0, w - 1)
    iy = np.clip(np.round(np.arange(h)[:, None] - sy[None, :]).astype(int), 0, h - 1)
    L = L[iy, ix]
    yy = ys[:, None].astype(np.float32)
    xx = np.arange(x0, x1)[None, :].astype(np.float32)
    rgb = L[..., :3]
    # gradient: brighter at the top of the text block, deeper at the bottom (gold / metallic look)
    rel = (yy - y0) / max(1.0, (y1 - y0))
    rgb = rgb * (1.1 - 0.22 * rel)[..., None]
    # glint: a soft white band travelling left to right every 1.4 s
    pos = (T % 1.4) / 1.4 * (W * 1.5) - W * 0.25
    band = np.exp(-(((xx - 0.45 * yy) - pos) / 55.0) ** 2)
    rgb = rgb + (255 - rgb) * (0.7 * band)[..., None]
    L[..., :3] = rgb
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(Image.fromarray(np.clip(L, 0, 255).astype(np.uint8), "RGBA"), (x0, y0))
    return out


def syllable_parts(word):
    """'ambulance' -> ['am', 'ambu', 'ambulance'] (progressive syllable builds); short words -> [word]."""
    core = word.rstrip(",.!?")
    tail = word[len(core):]
    low = core.lower()
    V = "aeiouy"
    groups = [(m.start(), m.end()) for m in re.finditer(r"[aeiouy]+", low)]
    if groups and low.endswith("e") and len(groups) > 1 and groups[-1][0] == len(low) - 1 and not low.endswith(("le", "ee")):
        groups = groups[:-1]  # silent final e
    if len(groups) < 2 or len(core) < 4 or not core.replace("'", "").isalpha():
        return [word]
    cuts = []
    for (s1, e1), (s2, e2) in zip(groups, groups[1:]):
        cl = s2 - e1  # consonants between the vowel groups
        mid = low[e1:s2]
        if cl >= 2 and mid[:2] in ("th", "sh", "ch", "ph", "wh", "gh", "ck") and cl == 2:
            cuts.append(e1)  # keep digraphs together: a-ny-thing
        elif cl >= 2 and mid[-2:] in ("th", "sh", "ch", "ph", "wh", "gh"):
            cuts.append(s2 - 2)
        else:
            cuts.append(e1 + (1 if cl >= 2 else 0) if cl else e1)
    parts = [core[:c] for c in cuts if 0 < c < len(core)]
    return parts + [core + tail] if parts else [word]


def syl_text(word, T, wt, nxt):
    """Prefix of word to show at time T (word starts at wt; next word at nxt)."""
    parts = syllable_parts(word)
    if len(parts) == 1:
        return word
    for e in SYLT:   # exact syllable times from edit.py SYLTIMES = {pin: [start of 2nd part, 3rd part ...]}
        if abs(e[0] - wt) < 0.03:
            k = sum(1 for x in e[1] if T >= x)
            k = min(len(parts) - 1, k)
            return parts[k] + ("~" if k < len(parts) - 1 else "")
    span = min((nxt or wt + 0.7) - wt, SYL_MAX)
    if span < 0.16:  # next word follows at once: show it whole (never a half word next to the next one)
        return word
    k = int((T - wt) / (span / len(parts)))
    k = min(len(parts) - 1, max(0, k))
    return parts[k] + ("~" if k < len(parts) - 1 else "")  # partial words end in "~" until the whole word is sung


SYLT = []         # [(pin, [part start times])] in output time
SYL_MAX = 0.9     # longest time a syllable build is spread over (slow songs: SYL_MAX in edit.py)
HOLD_LETTER = 0.25  # held note: one more letter every 0.25 s (user)
MOTION_T = 0.26   # seconds a word's glide / motion blur lasts (alpha lands faster, so the text still starts on the sung frame)
HOLD_STEP = 0.3   # held note: one more letter every 0.3 s
HOLDS = []        # [(word pin time, hold start, hold end)] in output time (from mod.HOLDS)


def hold_text(word, T, wt, longest=False):
    """Held note grows while it is sung: FLO -> FLOO -> FLOOOO -> FLOOOOO -> FLOOOOORR (vowel repeats, last stage also
    doubles the final letter). Single-syllable words start from the part before the vowel; longer words start whole.
    Stays at the last stage once the note ends. longest=True = widest version (for sizing)."""
    for h in HOLDS:
        if abs(h[0] - wt) < 0.03:
            hs, he = h[1], h[2]
            core = word.rstrip("*,.!?'\"~")
            tail = word[len(core):]
            m = list(re.finditer(r"[aeiouAEIOU]+|[yY](?![aeiouAEIOU])", core))   # y before a vowel is a consonant (IYONG: stretch the O)
            if len(m) >= 2 and core.lower().endswith("e") and m[-1].end() == len(core) and m[-1].group().lower() == "e":
                m = m[:-1]       # silent final e: stretch the sounded vowel (MAAADE, not MADEEEE)
            g0, g1 = (m[-1].start(), m[-1].end()) if m else (len(core) - 1, len(core))
            single = syllables(core) == 1
            t0 = wt if single else hs
            if not longest and T < wt:
                return word
            if not single and len(m) >= 2:
                # multi-syllable, built up like it is sung: MI, MII, MIII, MIIIDNI, MIIIDNII ... MIIIDNIIIIIIGHT
                # (only ever adds letters; later syllables appear with their vowel, the final consonants last)
                Rs = ([1, 4] if hs - wt > 0.15 else [3, 4]) if len(m) == 2 else [1] * (len(m) - 1) + [4]   # 2 syllables: both stretch a little; 3+: only the last vowel (BROKENHEARTED stays readable)
                stages = []           # (start time, text)
                t = wt
                def gtxt(g, r):       # a vowel group stretched to r letters (EA keeps its A, OO never gets shorter than OO)
                    q = g.group()
                    return q[0] * max(r, len(q)) if len(set(q.lower())) == 1 else q[0] * r + q[1:]
                for gi, g in enumerate(m):
                    lead = core[(m[gi - 1].end() if gi else 0):g.start()]
                    base = "".join(core[(m[j - 1].end() if j else 0):m[j].start()] + gtxt(m[j], Rs[j]) for j in range(gi))
                    if gi:
                        t = max(t, hs)
                        step = HOLD_LETTER
                    else:
                        step = HOLD_LETTER
                    for r in range(1, Rs[gi] + 1):
                        stages.append((t, base + lead + gtxt(g, r))); t += step
                full_s = "".join(core[(m[j - 1].end() if j else 0):m[j].start()] + gtxt(m[j], Rs[j]) for j in range(len(m)))
                stages.append((t, full_s + core[m[-1].end():]))
                if longest:
                    return stages[-1][1] + tail
                if T < wt:
                    return word
                cur = stages[0][1]
                for st, tx in stages:
                    if T >= st:
                        cur = tx
                return cur + tail
            V = 4                                   # most vowel letters shown (user: too many extra letters mess up the timing)
            vs = list(range(1, V + 1))
            full = [(v, False, False) for v in vs] + [(vs[-1], True, False), (vs[-1], True, True)]
            nfit = max(2, int((he - t0) / HOLD_LETTER))   # one letter per HOLD_LETTER s, never skipping
            stages = full[:nfit]
            if len(stages) < len(full):                   # short hold: stop early, but the word still ends whole
                stages[-1] = (stages[-1][0], True, False)
            k = len(stages) - 1 if longest else max(0, min(len(stages) - 1, int((T - t0) / HOLD_LETTER)))
            v, show_rest, dbl = stages[k]
            grp = core[g0:g1]
            gtail = "" if len(set(grp.lower())) == 1 else grp[1:]     # EA, OU ...: keep the rest of the vowel group
            pre = core[:g0] + core[g0] * v + (gtail if (len(grp) > 1 and len(set(grp.lower())) == 1 and v < len(grp)) else gtail)
            if len(set(grp.lower())) == 1:
                pre = core[:g0 + 1] + core[g0] * (v - 1)
            rest = core[g1:] if show_rest else ""
            if dbl and rest and not rest.lower().endswith("e"):
                rest = rest + rest[-1]   # FLOOOOOORR
            return pre + rest + tail
    return word


# ------------------------------------------------------------------ word timings
def load_audio(path, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32), sr


def syllables(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and n > 1 and not w.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def word_times(words, s, e, env, hop, intro):
    """Onset time of each word inside [s, e]: syllable-weighted split, snapped to energy dips."""
    wts = [syllables(w) + 0.35 + (0.9 if w[-1] in ",.!?…" else 0) for w in words]
    tot = sum(wts)
    times, acc = [], 0.0
    for i, w in enumerate(wts):
        t = s + (e - s) * acc / tot
        if i > 0:  # snap to the quietest 10 ms within ±0.12 s
            a = int((t - intro - 0.12) / hop); b = int((t - intro + 0.12) / hop)
            a, b = max(0, a), min(len(env), b)
            if b > a:
                t = intro + (a + int(np.argmin(env[a:b]))) * hop
        times.append(max(s, t))
        acc += w
    for i in range(1, len(times)):
        times[i] = max(times[i], times[i - 1] + 0.08)
    return times


# ------------------------------------------------------------------ layout
def layout(words, kind, size, maxw, align):
    f = font(kind, size)
    space = f.getlength(" ")
    lines, cur, cw = [], [], 0
    for w in words:
        if w == "¦":  # forced line break: two stacked lines that can build at the same time
            cur.append(w); lines.append(cur); cur, cw = [], 0
            continue
        lw = f.getlength(w)
        if cur and cw + space + lw > maxw:
            lines.append(cur); cur, cw = [], 0
        cur.append(w); cw += (space if len(cur) > 1 else 0) + lw
    lines.append(cur)
    lh = size * (0.98 if kind == "serif" else 1.08)
    widths = [sum(f.getlength(w) for w in ln if w != "¦") + space * (len([w for w in ln if w != "¦"]) - 1)
              for ln in lines]
    return lines, widths, lh, space


def fit(words, kind, base, maxw, maxh, align):
    size = base
    while size > 30:
        lines, widths, lh, sp = layout(words, kind, size, maxw, align)
        if max(widths) <= maxw * 1.02 and lh * len(lines) <= maxh:
            return size, lines, widths, lh, sp
        size -= 4
    return (size,) + layout(words, kind, size, maxw, align)


# ------------------------------------------------------------------ main
def main():
    timing = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    spec = importlib.util.spec_from_file_location("scenes", sys.argv[3])
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, HERE)
    spec.loader.exec_module(mod)
    style = mod.STYLE
    pfont = getattr(mod, "FONT", "serif") if style == "burgundy" else "grotesk"
    beats, drop = [], -1
    if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
        bj = json.load(open(sys.argv[4])); beats, drop = bj["beats"], bj["drop"]
    intro, segs, end = timing["intro"], timing["segments"], timing["end"]
    proj = os.path.dirname(sys.argv[3])
    audio, sr = load_audio(os.path.join(proj, "voiceover.mp3"))
    hop = 0.01
    n = len(audio) // int(sr * hop)
    env = np.sqrt((audio[:n * int(sr * hop)].reshape(n, -1) ** 2).mean(axis=1))
    env = np.convolve(env, np.ones(3) / 3, mode="same")

    # ---- cards: (kind, words, word_times, start)
    cards = []
    # intro: the title slams in word by word (burgundy: punch words after the star wipe; mono: one phrase)
    tw = mod.TITLE.split()
    if style == "burgundy":
        t0, span = 0.95, intro - 0.95
        for i, w in enumerate(tw):
            st = t0 + span * i / len(tw)
            cards.append(("x", [w.upper()], [st], st))
    else:
        ts = [0.25 + 0.55 * i for i in range(len(tw))]
        cards.append(("p", tw, ts, 0.0))
    for li, line in enumerate(mod.LINES):
        s, e = segs[li]
        parsed = parse(line)
        allw = [w for _, ws in parsed for w in ws]
        if not allw:
            continue
        times = word_times(allw, s, e, env, hop, intro)
        k = 0
        for kind, ws in parsed:
            tt = times[k:k + len(ws)]
            cards.append((kind, ws, tt, tt[0] - 0.03))
            k += len(ws)
    last_speech = segs[len(mod.LINES) - 1][1]
    follow_at = last_speech + 0.55
    cards.append(("f", [], [follow_at], follow_at))
    if len(sys.argv) > 5:  # whoosh only on the punch cards and the follow card
        json.dump([c[3] for c in cards if c[0] in "xf" and c[3] > intro], open(sys.argv[5], "w"))
    render(cards, mod, end, beats, drop, out)


def render(cards, mod, end, beats, drop, out, flip_beats=0, t_offset=0.0, flip_words=False, fast=False):
    """cards: [(kind, words, word_times, start)], kind p=phrase x=punch n=instrumental notes f=follow card.
    flip_beats: song edits also flip the background every N beats inside a long phrase card."""
    style = mod.STYLE
    pfont = getattr(mod, "FONT", "serif") if style == "burgundy" else "grotesk"
    global LOGO, LOGO_W, ENDLOGO_W, HOLDS, SYL_MAX, SYLT, BURG, CREAM
    _po0 = (mod.PREROLL[1] - mod.PREROLL[0]) if getattr(mod, 'PREROLL', None) else 0.0
    SYLT = [(k + _po0 - mod.CLIP[0], [x + _po0 - mod.CLIP[0] for x in v]) for k, v in getattr(mod, 'SYLTIMES', {}).items()]
    SYL_MAX = float(getattr(mod, 'SYL_MAX', 0.9))
    if getattr(mod, "HOLDS", None):
        _po = (mod.PREROLL[1] - mod.PREROLL[0]) if getattr(mod, "PREROLL", None) else 0.0
        _ho = _po - mod.CLIP[0]
        HOLDS = [(h[0] + _ho, (h[1] if len(h) > 2 else h[0] + 0.35) + _ho, h[-1] + _ho) for h in mod.HOLDS]
    else:
        HOLDS = []
    if getattr(mod, "WATERMARK", "lanzowav") == "astre":  # ASTRE copy: only the logo changes
        LOGO, LOGO_W, ENDLOGO_W = ASTRE_MASK, 300, 600
    _BR = {"sonance": ((0x11, 0x11, 0x17), (0xF4, 0xED, 0xE4), "sonance_logo.png", "@sonancee_"),
           "wavory": ((0x5A, 0x18, 0x9A), (0xFF, 0xD6, 0x0A), "wavory_logo.png", "@wavory_")}
    _wm = getattr(mod, "WATERMARK", "lanzowav")
    if _wm in _BR:   # Sonance / Wavory copies: own colour pair, logo and handle (the edit itself is unchanged)
        BURG, CREAM = _BR[_wm][0], _BR[_wm][1]
        LOGO, LOGO_W, ENDLOGO_W = os.path.join(HERE, "assets", _BR[_wm][2]), 300, 600
        try:
            import intros as _in
            _in.BURG, _in.CREAM = BURG, CREAM
        except Exception as _e:
            print("intros colours not set:", _e)
    cards = [(c[0], [w.replace("\u00a7", "*") for w in c[1]], c[2], c[3]) if c[0] in "pxb" else c for c in cards]   # \u00a7 = censor asterisk (b\u00a7tch -> b*tch)
    lead = getattr(mod, "WORD_LEAD", -0.08) if fast else 0.0  # words start this much BEFORE their pin so they are readable ON the sung frame
    if lead:
        cards = [(c[0], c[1], [t - lead for t in c[2]], c[3] - lead) if c[0] in "pxb" else c for c in cards]
    starts = [c[3] for c in cards]
    # handle line (@account) below the lyrics every 3rd/4th lyric (user: so the watermark can't just be cropped off)
    HANDLE = getattr(mod, "HANDLE", _BR[_wm][3] if _wm in _BR else ("@lyriclooppp_" if _wm == "astre" else "@lanzowavvvvv_"))
    handle_cards = set()
    if style == "burgundy":
        _hb = getattr(mod, "PHRASE_SIZE", 240 if pfont == "serif" else 185)
        _hm = W * getattr(mod, "PHRASE_WIDTH", 0.6 if pfont == "serif" else 0.7)
        _longs = []
        for _i, _c in enumerate(cards):
            if _c[0] in "pb":
                _ws = [w.replace("_", "") for w in _c[1]]
                _sz, _ln, _wd, _lh, _sp = fit(_ws, pfont, _hb, _hm, H * 0.6, "c")
                if len(_ln) >= 2 or (_wd and max(_wd) > 0.42 * W):
                    _longs.append(_i)
        # 1-3 handles per video (user: never 0, never more than 3), on long lyrics that stay on screen long enough after their last word
        def _room(i):
            nxt = starts[i + 1] if i + 1 < len(cards) else end
            return nxt - (max(cards[i][2]) + 0.12)
        _cand = [i for i in _longs if _room(i) >= 0.45]
        if not _cand:      # no long lyric with room: take the phrase card that stays longest after its last word
            _cand = sorted([i for i, c in enumerate(cards) if c[0] in "pb"], key=lambda i: -_room(i))[:1]
        _n = min(3, len(_cand))
        handle_cards = set(_cand[int((k + 0.5) * len(_cand) / _n)] for k in range(_n)) if _n else set()
    import bisect
    all_wt = sorted(t for c in cards if c[0] in "pxb" for t in c[2])
    # background flips on a word only if the last flip was at least MIN_FLIP s ago, so fast runs of words
    # change colour every 2-3 words instead of on every one
    min_flip = getattr(mod, "MIN_FLIP", 0.42)
    # lyric lines = a phrase card (+ its big last word); a line that repeats the previous one EXACTLY flips the colour once
    # (user: "same exact lyric: change colour one time, not two") - no flips inside it
    import re as _re2
    _lines = []
    for _i, _c in enumerate(cards):
        if _c[0] not in "pxb":
            continue
        _txt = " ".join(_c[1])
        if _c[0] == "x" and _lines and _i > 0 and cards[_i - 1][0] in "pb":
            _lines[-1]["txt"] += " " + _txt; _lines[-1]["t"] += list(_c[2])
        else:
            _lines.append({"txt": _txt, "t": list(_c[2])})
    _norm = lambda q: _re2.sub(r"[^a-z0-9 ]", "", q.lower().replace("\u00a7", "")).strip()
    flip_t = []
    _prev = None
    for _ln in _lines:
        _n = _norm(_ln["txt"]); _ts = sorted(_ln["t"])
        if _prev is not None and _n and _n == _prev:      # exact repeat: one flip, at the line start
            if not flip_t or _ts[0] - flip_t[-1] >= 0.15:
                flip_t.append(_ts[0])
        else:
            for t in _ts:
                if not flip_t or t - flip_t[-1] >= min_flip:
                    flip_t.append(t)
        _prev = _n
    _bf = getattr(mod, "BEAT_FLIPS", None)   # [song times]: from the first one on the background flips on EVERY listed beat (the drop)
    if _bf:
        _bfo = ((mod.PREROLL[1] - mod.PREROLL[0]) if getattr(mod, "PREROLL", None) else 0.0) - mod.CLIP[0]
        _bt = [x + _bfo for x in _bf]
        flip_t = [t_ for t_ in flip_t if t_ < _bt[0] - 0.05] + _bt
    ramp_p, ramp_x, exit_d = (0.05, 0.06, 0.04) if fast else (0.15, 0.12, 0.13)
    smooth = getattr(mod, "SMOOTH", True)  # glide-in with motion blur instead of a hard pop (song edits)
    if smooth and fast:
        ramp_p, ramp_x, exit_d = 0.12, 0.14, 0.07  # quicker landing: readable within ~2 frames of the pin
    star_wipe = getattr(mod, "STAR_WIPE", True) and (not cards or cards[0][3] >= 1.0)  # never over the first lyric
    # ---- precomputed backgrounds / textures
    rng = np.random.default_rng(7)
    grains = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    grains = [np.kron(g, np.ones((2, 2), dtype=np.float32))[..., None] for g in grains]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    vign = np.clip(1 - 0.13 * rr ** 2.2, 0.75, 1)[..., None].astype(np.float32)

    fx = getattr(mod, "EFFECTS", fast)  # wavy text, metallic shine, flicker, beat flashes (song edits)
    fx_rng = np.random.default_rng(3)
    intro_name = getattr(mod, "INTRO", None)
    intro_dur = getattr(mod, "INTRO_DUR", 1.5)
    intro_t0 = getattr(mod, "INTRO_START", 0.0)  # intro may start later and end exactly on the first lyric
    skull_w = getattr(mod, "SKULL_WINDOW", None)  # (t0, t1): the skull eats the words in a singing break
    if intro_name:
        star_wipe = False
    bgfx_w = []
    if getattr(mod, "BGFX", None):  # windows are in song time: output time = song time - clip start + pre-roll
        import bgfx
        _pre = (mod.PREROLL[1] - mod.PREROLL[0]) if getattr(mod, "PREROLL", None) else 0.0
        _off = _pre - mod.CLIP[0]
        bgfx_w = [(a + _off, b + _off, k, o) for a, b, k, o in mod.BGFX]
    nframes = int(math.ceil(end * FPS))
    mr = int(min(2800, max(1100, 7.5e6 * 8 / max(end, 1) / 1000 - 130)) * {30: 1.0, 60: 1.5}.get(FPS, 2.0)); mr = int(min(mr, max(1100, 7.8e6 * 8 / max(end, 1) / 1000 - 130)))  # never above ~7.8 MB (user: 5-8 MB)  # aim for <= ~7.5 MB per video (user: 5-8 MB)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", f"{mr}k", "-bufsize", f"{2*mr}k",
                             "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)

    for fi in range(nframes):
        T = fi / FPS
        ci = max([i for i, s in enumerate(starts) if s <= T], default=-1)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        zoom = 1.0
        kick = 0.0
        if beats:
            past = [b for b in beats if b <= T]
            if past:
                kick = math.exp(-(T - past[-1]) / 0.12)
        in_intro = intro_name and intro_t0 <= T < intro_t0 + intro_dur
        in_skull = bool(skull_w) and skull_w[0] <= T < skull_w[1]
        sk = intros.skull_phase(T - skull_w[0], skull_w[1] - skull_w[0]) if in_skull else None
        if in_intro:
            ci = -1
        if style == "burgundy":
            # background colour: flips every card; before the first card it is cream (star wipe)
            flips = bisect.bisect_right(flip_t, T + 0.035) if flip_words else ci
            if flip_beats and not flip_words and ci >= 0 and cards[ci][0] == "p":
                flips += sum(1 for bt in beats if starts[ci] + 0.05 < bt <= T) // flip_beats
            on_burg = (flips % 2 == 0) if ci >= 0 else False
            fg = CREAM if on_burg else BURG
            bgc = BURG if on_burg else CREAM
            if intro_name and T < intro_t0 and ci < 0:  # waiting for a short intro: hold on its burgundy
                on_burg, fg, bgc = True, CREAM, BURG
            if in_skull:  # the skull lives on burgundy: the words turn cream so it can swallow them
                on_burg, fg, bgc = True, CREAM, BURG
            bg = Image.new("RGBA", (W, H), bgc + (255,))
            if star_wipe and T < 1.0:  # star wipe: burgundy star spins up from the centre and swallows the frame
                p = T / 1.0
                r = 8 + (2600 - 8) * (p ** 2.6)
                ImageDraw.Draw(bg).polygon(star_pts(W / 2, H / 2, r, rot=p * 1.9), fill=BURG + (255,))
        else:
            fg, bgc, on_burg = INK, PAPER, False
            bg = Image.new("RGBA", (W, H), PAPER + (255,))
        if ci >= 0:
            kind, words, times, st = cards[ci]
            en = starts[ci + 1] if ci + 1 < len(cards) else end
            _lt = max([max(times)] + [h[2] for h in HOLDS if any(abs(h[0] - t_) < 0.03 for t_ in times)])  # a held note keeps its word up
            if kind in ("p", "x", "b") and en - _lt > 3.2:      # long instrumental gap: the lyric leaves 2.5 s after its last word
                en = _lt + 2.5
            local = T - st
            ed = min(exit_d, 0.2 * (en - st)) if smooth else exit_d  # very short cards: keep the exit tiny
            out_p = clamp((T - (en - ed)) / max(ed, 1e-3))  # exit
            prog = clamp(local / max(0.3, en - st))
            if getattr(mod, "MOTION", False) and kind in "pxb":
                import kinetic
                mode = getattr(mod, "CARD_MODES", {}).get(round(st, 3), "line")
                zoom = kinetic.draw(layer, mode, [w.replace("*", "") if kind != "x" else w for w in words], times,
                                    T, st, en, fg, bgc, font, paste)
            elif kind == "x":
                word = words[0]
                full_w = word
                if getattr(mod, "SYLLABLES", False):
                    word = syl_text(word, T, times[0], starts[ci + 1] if ci + 1 < len(cards) else None)
                hw = hold_text(full_w, T, times[0])
                if hw != full_w:
                    word = hw
                longest = hold_text(full_w, T, times[0], longest=True)
                maxw, maxh = W * 0.72, H * 0.5
                size = 700
                f = font("punch", size)
                l, t_, r, b = f.getbbox(longest)  # size for the longest version so it never changes or runs off screen
                size = int(size * min(maxw / (r - l), maxh / (b - t_)))
                l, t_, r, b = f.getbbox(word)
                size = min(size, 720)
                f = font("punch", size)
                l, t_, r, b = f.getbbox(word)
                p_in = ease(local / ramp_x)
                sc = (1.12 - 0.12 * p_in) if fast else (1.22 - 0.22 * p_in)
                zoom = sc * (1 + 0.035 * prog)
                blur = (1 - p_in) * 10 + out_p * 12
                if fx and getattr(mod, "GLOW", False):  # soft glow behind the big words (off: user rule "no glow")
                    paste(layer, word, "punch", size, fg, W / 2 - (l + r) / 2, H * 0.47 - (t_ + b) / 2,
                          alpha=0.45 * min(1, p_in * 1.6) * (1 - out_p), blur=26)
                if smooth and fast:  # zoom motion blur: fading copies trail outward while it lands
                    e = expo(local / min(MOTION_T, 0.6 * (en - st)))  # motion-blur landing (fast cards land quicker)
                    zoom = (1.24 - 0.24 * e) * (1 + 0.035 * prog)
                    for gk in (1, 2, 3, 4):
                        ga = 0.34 * (1 - e) * (1 - out_p) / (0.7 * gk)
                        if ga > 0.01:
                            gs = int(size * (1 + 0.075 * gk * (1 - e)))
                            gf = font("punch", gs); gl, gt, gr, gb = gf.getbbox(word)
                            paste(layer, word, "punch", gs, fg, W / 2 - (gl + gr) / 2, H * 0.47 - (gt + gb) / 2,
                                  alpha=ga, blur=5 + 5 * gk)
                    blur = (1 - e) * 11 + out_p * 10
                paste(layer, word, "punch", size, fg, W / 2 - (l + r) / 2, H * 0.47 - (t_ + b) / 2,
                      alpha=min(1, p_in * 1.6) * (1 - out_p), blur=blur)
            elif kind in "pb":
                hl = [w.startswith("_") and w.rstrip(",.!?").endswith("_") and len(w) > 2 for w in words]
                words = [w.replace("_", "") if h else w for w, h in zip(words, hl)]
                tcol = fg
                if style == "burgundy" and kind == "b":  # highlight bar wipes in behind the phrase
                    tcol = bgc
                if style == "burgundy":
                    base = getattr(mod, "PHRASE_SIZE", 240 if pfont == "serif" else 185)
                    maxw = W * getattr(mod, "PHRASE_WIDTH", 0.6 if pfont == "serif" else 0.7)
                    origw = list(words)
                    words = [hold_text(w, 0, times[i], longest=True) if (i < len(times) and w != "¦") else w for i, w in enumerate(origw)]
                    size, lines, widths, lh, sp = fit(words, pfont, base, maxw, H * 0.6, "c")
                    f = font(pfont, size)
                    asc = f.getmetrics()[0]
                    y0 = H * 0.45 - lh * len(lines) / 2
                    if kind == "b":
                        bw = W * ease(local / 0.14)
                        ImageDraw.Draw(layer).rectangle([0, y0 - size * 0.35, bw, y0 + lh * len(lines) + size * 0.25],
                                                        fill=fg + (int(255 * (1 - out_p)),))
                    k = 0
                    for li, (ln, lw) in enumerate(zip(lines, widths)):
                        x = W / 2 - lw / 2
                        vis_w_ = lw
                        if fast:  # song edits: the line re-centres as each word arrives (like the references)
                            idx = [j_ for j_, w in enumerate(ln) if T >= times[k + j_] and w != "¦"]
                            shown = [hold_text(origw[k + j_], T, times[k + j_]) for j_ in idx]
                            if shown:
                                tw_ = sum(f.getlength(w) for w in shown) + sp * (len(shown) - 1)
                                if smooth and len(shown) > 1:  # glide to the new centre instead of jumping
                                    pw_ = tw_ - f.getlength(shown[-1]) - sp
                                    g_ = expo((T - times[k + idx[-1]]) / 0.24)
                                    tw_ = pw_ + (tw_ - pw_) * g_
                                x = W / 2 - tw_ / 2
                                vis_w_ = tw_
                        blk_ext_ = (x, vis_w_)
                        for w in ln:
                            if w == "¦":
                                k += 1
                                continue
                            wt = times[k] - (0.0 if fast else 0.05); k += 1  # song edits: never before it's sung
                            ow_ = origw[k - 1]
                            w = ow_
                            w_full = hold_text(ow_, T, times[k - 1])
                            if getattr(mod, "SYLLABLES", False):
                                nx = times[k] if k < len(times) else (starts[ci + 1] if ci + 1 < len(cards) else None)
                                w = syl_text(w, T, times[k - 1], nx)
                            hw_ = hold_text(ow_, T, times[k - 1])
                            if hw_ != ow_:
                                w = hw_
                            a = clamp((T - wt) / ramp_p)
                            if a > 0:
                                sheen = 0.0 if fast else clamp(1 - (T - wt) / 0.55)
                                c = mix(tcol, (255, 250, 240), 0.55 * sheen)
                                if hl[k - 1]:  # highlighted word: box in the text colour, word cut out of it
                                    yb = y0 + li * lh
                                    ImageDraw.Draw(layer).rectangle([x - size * 0.12, yb - size * 0.05, x + f.getlength(w) + size * 0.12, yb + lh * 0.98],
                                                                    fill=tcol + (int(255 * ease(a) * (1 - out_p)),))
                                    c = fg if tcol == bgc else bgc
                                yw = y0 + li * lh + (lh - asc) * 0.5 - size * 0.08
                                if smooth:  # rises into place; streak + soft focus while it moves (motion runs 0.26 s, alpha lands in 0.12 s)
                                    e = expo(a)
                                    vel = 1 - expo(clamp((T - wt) / MOTION_T))
                                    paste(layer, w, pfont, size, c, x, yw + vel * size * 0.45 - out_p * size * 0.12,
                                          alpha=min(1.0, e * 1.25) * (1 - out_p), blur=vel * 9 + out_p * 6,
                                          vtrail=vel * size * 0.55)
                                else:
                                    paste(layer, w, pfont, size, c, x, yw + (1 - ease(a)) * 10,
                                          alpha=ease(a) * (1 - out_p), blur=(1 - a) * 7 + out_p * 8)
                            x += f.getlength(w_full) + sp
                    zoom = 1 + 0.03 * prog
                else:  # mono: left-aligned grotesk, narrow column
                    size, lines, widths, lh, sp = fit(words, "grotesk", 150, W * 0.3, H * 0.5, "l")
                    f = font("grotesk", size)
                    lh = size * 1.02
                    y0 = H * 0.43 - lh * len(lines) / 2
                    x0 = W * 0.37
                    k = 0
                    for li, ln in enumerate(lines):
                        x = x0
                        for w in ln:
                            wt = times[k] - (0.0 if fast else 0.05); k += 1  # song edits: never before it's sung
                            a = clamp((T - wt) / 0.2)
                            if a > 0:
                                paste(layer, w, "grotesk", size, fg, x + out_p * 60, y0 + li * lh,
                                      alpha=ease(a) * (1 - out_p * 0.85), blur=(1 - a) * 9,
                                      smear=out_p * 26)
                            x += f.getlength(w) + sp
                    zoom = 1 + 0.025 * prog
            elif kind == "n":  # instrumental break: three notes bobbing on the beat
                a = ease(local / 0.25) * (1 - out_p)
                fn = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 70)
                d = ImageDraw.Draw(layer)
                for i in range(3):
                    bob = 10 * math.sin((T * 4.0 + i * 0.9))
                    d.text((W / 2 + (i - 1) * 64, H * 0.45 + bob), "\u266a", font=fn, fill=fg + (int(235 * a),), anchor="mm")
            elif kind == "f":  # follow card
                a = ease(local / 0.35)
                d = ImageDraw.Draw(layer)
                if style == "burgundy":
                    ft = font(pfont, 170 if pfont == "serif" else 130)
                    paste(layer, "follow for more", pfont, ft.size, fg, W / 2 - ft.getlength("follow for more") / 2,
                          H * 0.36, alpha=a, blur=(1 - a) * 8)
                    a2 = ease((local - 0.45) / 0.35)
                    if a2 > 0:  # the signature logo, big, under the line
                        lg = logo(fg, ENDLOGO_W)
                        lg = lg.copy(); lg.putalpha(lg.getchannel("A").point(lambda v, q=a2: int(v * q)))
                        layer.alpha_composite(lg, (int(W / 2 - lg.width / 2), int(H * 0.56)))
                    song_name = getattr(mod, "SONG_NAME", "")
                    a3 = ease((local - 0.8) / 0.35)
                    if song_name and a3 > 0:  # "Song name: ..." under the logo
                        txt = f"Song name: {song_name}"
                        sz = 58
                        while sz > 30 and font(pfont, sz).getlength(txt) > W * 0.86:
                            sz -= 2
                        paste(layer, txt, pfont, sz, fg, W / 2 - font(pfont, sz).getlength(txt) / 2, H * 0.80,
                              alpha=a3, blur=(1 - a3) * 6)
                    zoom = 1 + 0.02 * clamp(local / 3)
                else:
                    fsz = 140
                    for i, w in enumerate(["follow", "for more"]):
                        ai = ease((local - i * 0.35) / 0.25)
                        paste(layer, w, "grotesk", fsz, fg, W * 0.37, H * 0.43 - fsz + i * fsz * 1.02,
                              alpha=ai, blur=(1 - ai) * 9)
                    a2 = ease((local - 0.8) / 0.35)
                    if a2 > 0:
                        lg = logo(fg, 620).copy(); lg.putalpha(lg.getchannel("A").point(lambda v, q=a2: int(v * q)))
                        layer.alpha_composite(lg, (int(W * 0.37), int(H * 0.6)))
        # beat pulse (gentle) + harder hits right after the drop
        if beats:
            big = drop > 0 and 0 <= T - drop < 5.0
            zoom *= 1 + (0.02 if big else 0.007) * kick
        if in_skull:  # the words get pulled into the mouth with the skull's dive, and are gone when it closes
            idx, frac = sk
            pull = ease(max(0.0, (frac - 0.66) / 0.34))
            zoom *= 1 + 4.0 * pull
            if pull > 0:
                layer.putalpha(layer.getchannel("A").point(lambda v, q=pull: int(v * (1 - q))))
        if abs(zoom - 1) > 0.0005:
            inv = 1 / zoom
            layer = layer.transform((W, H), Image.AFFINE, (inv, 0, W / 2 * (1 - inv), 0, inv, H * 0.46 * (1 - inv)),
                                    Image.BILINEAR)
        if fx:
            layer = text_fx(layer, T, kick)
        frame = bg
        if bgfx_w and not in_intro and not in_skull and not (ci >= 0 and cards[ci][0] == "f"):  # lyric-driven background animation behind the words
            bl = bgfx.draw(T, bgfx_w, fg, kick)
            if bl is not None:
                frame.alpha_composite(bl)
        frame.alpha_composite(layer)
        if in_intro:
            frame, fg = intros.frame(intro_name, T - intro_t0, intro_dur, mod, font, beats)
        if ci in handle_cards and cards[ci][0] in "pb" and not in_intro and not in_skull and HANDLE:
            # @handle: only on long lyrics, fixed at the very left, tight under the finished lyric, shown from when the
            # last word has landed until the lyric changes (user's reference)
            _t_done = max(cards[ci][2]) + 0.12
            if T >= _t_done:
                _base = getattr(mod, "PHRASE_SIZE", 240 if pfont == "serif" else 185)
                _hs = int(0.5 * min(size, _base))
                _x = W / 2 - max(widths) / 2
                _hf = font(pfont, _hs)
                _asc = f.getmetrics()[0]
                _yw = H * 0.45 - lh * len(lines) / 2 + (len(lines) - 1) * lh + (lh - _asc) * 0.5 - size * 0.08   # origin of the last line
                _desc = _yw + f.getbbox("gjpqy")[3]                                                                  # bottom of its descenders
                _y = _desc + 3 - _hf.getbbox(HANDLE)[1]                                                              # handle's glyph top sits right under them
                _ha = ease(clamp((T - _t_done) / 0.1)) * (1 - out_p) * 0.9
                _tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                paste(_tl, HANDLE, pfont, _hs, fg, _x, _y, alpha=_ha)
                frame.alpha_composite(_tl)
        # the only watermark: the lanzowavvvv_ signature, bottom centre, in the text colour
        if not (ci >= 0 and cards[ci][0] == "f"):
            lg = logo(fg, LOGO_W)
            frame.alpha_composite(lg, (int(W / 2 - lg.width / 2), int(H - 34 - lg.height)))
        arr = np.asarray(frame.convert("RGB"), dtype=np.float32)
        if in_skull:  # overlay the recoloured skull: its strokes in cream, its darkness covering everything at the end
            v = intros.skull_value(sk[0])
            arr = arr * (1 - v) + np.array(CREAM, np.float32) * v
        flash = 0.0
        if drop > 0 and T >= drop:
            flash = 0.55 * math.exp(-(T - drop) / 0.18)
        if flash > 0.01:
            arr = arr + (255 - arr) * flash * (0.5 if style == "burgundy" else 0.2)
        if fx and style == "burgundy":
            # exposure flicker every frame + one-frame flashes on the beat you can barely see
            arr = arr * (1 - 0.04 * fx_rng.random())
            hit = [] if (in_intro or in_skull) else [k for k, bt in enumerate(beats) if 0 <= T - bt < 1 / 30]
            if hit:
                if hit[0] % 4 == 3:  # every 4th beat: one frame with the colours swapped
                    arr = (np.array(BURG, np.float32) + np.array(CREAM, np.float32)) - arr
                else:
                    arr = arr + (255 - arr) * 0.2
        g = grains[fi % len(grains)]
        arr = arr * (vign if style == "burgundy" else 0.82 + 0.18 * vign) + (0 if fx else g * (7.0 if style == "burgundy" else 4.0))  # no grain/static in song edits
        proc.stdin.write(np.clip(arr, 0, 255).astype(np.uint8).tobytes())
        if fi % 150 == 0:
            print(f"frame {fi}/{nframes}", flush=True)
    proc.stdin.close()
    proc.wait()


if __name__ == "__main__":
    main()
