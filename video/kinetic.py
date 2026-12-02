"""Moving-text card styles for song edits (MOTION = True in edit.py), after the user's "fake love" reference:
words never sit still - they fly in from below, build along a line, stack in two lines, tilt, sit over giant
outlined words, or zoom in from huge. Background stays our burgundy/cream; text is the other colour.

In LYRICS start a line with @mode:  @rise  @line  @two  @spin  @giant  @zoom   (default: line)
  rise   each word flies up from below big; the previous word shrinks up to the top
  line   words build along one centred line, the newest sliding in from the right
  two    two-line stack (last two words on line 2), the word being sung in CAPS, the card slowly grows
  spin   the line sits on a tilted baseline that straightens as it builds
  giant  giant word in the text colour, the same word small in front (background colour, outlined)
  zoom   each word zooms in from huge with blur, replacing the last
"""
import math
from PIL import Image, ImageDraw

W, H = 1920, 1080


def _c(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _e(x):
    x = _c(x)
    return 1 - (1 - x) ** 3


def _centered(T, paste, font, layer, text, kind, size, cx, cy, color, alpha=1.0, blur=0, smear=0):
    f = font(kind, size)
    l, t, r, b = f.getbbox(text)
    paste(layer, text, kind, size, color, cx - (l + r) / 2, cy - (t + b) / 2, alpha=alpha, blur=blur, smear=smear)


def _fit(font, kind, text, base, maxw, maxh=10 ** 6):
    f = font(kind, base)
    l, t, r, b = f.getbbox(text)
    return max(24, int(base * min(1.0, maxw / max(1, r - l), maxh / max(1, b - t))))


def draw(layer, mode, words, times, T, st, en, fg, bgc, font, paste):
    """Draw one card on layer at time T. Returns an extra zoom factor for the whole layer."""
    n = sum(1 for t in times if T >= t)
    if n == 0:
        return 1.0
    cur = n - 1
    since = T - times[cur]
    prog = _c((T - st) / max(0.3, en - st))
    put = lambda *a, **k: _centered(T, paste, font, layer, *a, **k)

    if mode == "rise":
        w = words[cur]
        p = _e(since / 0.16)
        size = _fit(font, "cond", w, 300, W * 0.8)
        put(w, "cond", size, W / 2, H * 1.05 + (H * 0.47 - H * 1.05) * p, fg, alpha=_c(p * 1.5), blur=(1 - p) * 14)
        if cur >= 1:  # previous word moves up and shrinks
            q = _e(since / 0.18)
            pw = words[cur - 1]
            ps = _fit(font, "cond", pw, 300, W * 0.8)
            put(pw, "cond", max(24, int(ps * (1 - 0.68 * q))), W / 2, H * 0.47 + (H * 0.17 - H * 0.47) * q, fg,
                alpha=1 - 0.35 * q, blur=(1 - q) * 6 * (q > 0.05))
        return 1 + 0.03 * prog

    if mode == "giant":
        w = words[cur]
        p = _e(since / 0.12)
        big = w.upper()
        gs = _fit(font, "punch", big, 900, W * 0.96, H * 0.86)
        f = font("punch", gs)
        l, t, r, b = f.getbbox(big)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste(g, big, "punch", gs, fg, W / 2 - (l + r) / 2, H * 0.47 - (t + b) / 2, alpha=1.0, blur=(1 - p) * 6)
        sc = 1.25 - 0.25 * p
        if sc > 1.001:
            inv = 1 / sc
            g = g.transform((W, H), Image.AFFINE, (inv, 0, W / 2 * (1 - inv), 0, inv, H * 0.47 * (1 - inv)), Image.BILINEAR)
        layer.alpha_composite(g)
        fs = font("cond", 190)
        ImageDraw.Draw(layer).text((W / 2, H * 0.47), w, font=fs, fill=bgc + (255,),
                                   stroke_width=6, stroke_fill=fg + (255,), anchor="mm")
        return 1 + 0.02 * _c(since / 1.5)

    if mode == "zoom":
        w = words[cur]
        p = _e(since / 0.17)
        size = _fit(font, "cond", w, 330, W * 0.82)
        sc = 2.4 - 1.4 * p
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _centered(T, paste, font, g, w, "cond", size, W / 2, H * 0.47, fg, alpha=_c(0.35 + p), blur=(1 - p) * 16)
        if cur >= 1 and since < 0.12:  # the last word blows past the camera
            q = since / 0.12
            _centered(T, paste, font, g, words[cur - 1], "cond", _fit(font, "cond", words[cur - 1], 330, W * 0.82),
                      W / 2, H * 0.47, fg, alpha=0.6 * (1 - q), blur=6 + 14 * q)
        if sc > 1.001:
            inv = 1 / sc
            g = g.transform((W, H), Image.AFFINE, (inv, 0, W / 2 * (1 - inv), 0, inv, H * 0.47 * (1 - inv)), Image.BILINEAR)
        layer.alpha_composite(g)
        return 1 + 0.025 * _c(since / 1.5)

    if mode == "two":
        split = max(1, len(words) - 2) if len(words) >= 4 else max(1, (len(words) + 1) // 2)
        lines = [list(range(0, split)), list(range(split, len(words)))]
        size = 200
        f = font("cond", size)
        sp = f.getlength(" ")
        for li, idxs in enumerate(lines):
            shown = [i for i in idxs if i < n]
            if not shown:
                continue
            texts = [words[i].upper() if i == cur else words[i] for i in shown]
            tw = sum(f.getlength(t) for t in texts) + sp * (len(texts) - 1)
            x = W / 2 - tw / 2
            y = H * 0.47 + (li - 0.5) * size * 1.08
            for i, t in zip(shown, texts):
                a = _e((T - times[i]) / 0.12)
                l, tt, r, b = f.getbbox(t)
                paste(layer, t, "cond", size, fg, x, y - (tt + b) / 2 + (1 - a) * 18, alpha=a, blur=(1 - a) * 8)
                x += f.getlength(t) + sp
        return 1 + 0.18 * prog

    # line / spin: one centred line that builds, newest word sliding in
    text_words = words[:n]
    full = " ".join(words)
    size = _fit(font, "cond", full, 250 if mode == "line" else 230, W * 0.9)
    f = font("cond", size)
    sp = f.getlength(" ")
    tw = sum(f.getlength(w) for w in text_words) + sp * (len(text_words) - 1)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if mode == "spin" else layer
    x = W / 2 - tw / 2
    for i, w in enumerate(text_words):
        a = _e((T - times[i]) / 0.14)
        l, t, r, b = f.getbbox(w)
        paste(g, w, "cond", size, fg, x + (1 - a) * 70, H * 0.47 - (t + b) / 2, alpha=a, blur=(1 - a) * 4, smear=(1 - a) * 18)
        x += f.getlength(w) + sp
    if mode == "spin":
        ang = 34 * (1 - _e(prog * 1.3))  # tilted, straightening out
        g = g.rotate(ang, resample=Image.BICUBIC, center=(W / 2, H * 0.47))
        layer.alpha_composite(g)
    return 1 + 0.04 * prog
