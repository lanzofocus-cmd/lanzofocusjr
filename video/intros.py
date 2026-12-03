"""Attention-grabbing intros for song edits (first ~1.5 s, before the lyrics take over).

INTRO = "sparkle" | "scribble" in edit.py (the user only wants these two; others were removed on request).
The intro runs from 0 until the first lyric (or INTRO_DUR seconds). Use PREROLL to give it room before the vocals.

  sparkle     4-point sparkle grows and spins until it fills the frame (purple reference)
  scribble    the skull intro from the user's reference video itself (assets/intro_skull_src.mp4), recoloured
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
BURG = (0x4B, 0x0D, 0x0D)
CREAM = (0xF5, 0xDC, 0xAB)


def ease_in(x):
    x = max(0.0, min(1.0, x))
    return x ** 2.6


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def star_pts(cx, cy, r, rot=0.0, inner=0.45, n=5):
    pts = []
    for i in range(n * 2):
        a = rot - math.pi / 2 + i * math.pi / n
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def sparkle_pts(cx, cy, r, rot=0.0, n=48):
    """4-point sparkle with concave sides (astroid-like)."""
    pts = []
    for i in range(n * 4):
        t = i / (n * 4) * 2 * math.pi
        x, y = math.cos(t) ** 3, math.sin(t) ** 3
        xr = x * math.cos(rot) - y * math.sin(rot)
        yr = x * math.sin(rot) + y * math.cos(rot)
        pts.append((cx + r * xr, cy + r * yr))
    return pts


# ------------------------------------------------------------------ the user's skull clip, recoloured
SKULL_SRC = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),
                                       "assets", "intro_skull_src.mp4")
_CLIP = []


def skull_clip(T, d):
    """The skull intro from the user's reference video (41 frames, 1.37 s, watermark cropped off), recoloured:
    black -> Deep Burgundy, white -> Warm Cream. Extra intro time is a dark lead-in before it."""
    if not _CLIP:
        import subprocess
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SKULL_SRC, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             capture_output=True, check=True).stdout
        _CLIP.extend(np.frombuffer(raw, np.uint8).reshape(-1, H, W))
    n = len(_CLIP)
    dur = n / 30
    t = T - max(0.0, d - dur) if d >= dur else T * dur / d
    i = int(min(n - 1, max(0, t * 30)))
    v = np.clip((_CLIP[i].astype(np.float32) - 30) / 215, 0, 1)[..., None]
    rgb = np.array(BURG, np.float32) + (np.array(CREAM, np.float32) - np.array(BURG, np.float32)) * v
    return Image.fromarray(rgb.astype(np.uint8), "RGB").convert("RGBA")


def _load_clip():
    if not _CLIP:
        import subprocess
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SKULL_SRC, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             capture_output=True, check=True).stdout
        _CLIP.extend(np.frombuffer(raw, np.uint8).reshape(-1, H, W))
    return _CLIP


SKULL_FIRST, SKULL_LAST, SKULL_SPEED = 3, 37, 1.4  # through the end of the dive (37 = swallowed)
SKULL_END_HOLD = 0.15  # seconds the finished (swallowed) frame stays before the next lyric


def skull_phase(t, d):
    """Fractional frame index of the skull clip at time t of a window d long. The bright part of the clip
    (frames 3..34, no dark lead-in, no fade-out tail) is stretched or squeezed to fill the window exactly, so it
    never holds on a frame and always cuts on the bite."""
    first, last = SKULL_FIRST, SKULL_LAST
    hold = min(SKULL_END_HOLD, d * 0.2)          # finish a moment early: the swallow lands before the cut
    p = min(1.0, max(0.0, t / (d - hold)))
    return first + p * (last - first), p


_NORM = {}


def _frame_v(i):
    """0..1 stroke brightness of clip frame i, levelled so every frame peaks at full brightness (the source
    alternates bright/dim frames and dims at the end, which read as flicker and a fade-out)."""
    if i not in _NORM:
        f = _load_clip()[i].astype(np.float32)
        hi = max(120.0, float(np.percentile(f, 99.5)))
        _NORM[i] = np.clip((f - 30) / (hi - 30), 0, 1)
        if len(_NORM) > 12:
            _NORM.pop(next(iter(_NORM)))
    return _NORM[i]


def skull_value(fi):
    """Stroke brightness at fractional frame fi, blending neighbouring frames for smooth motion."""
    i0 = int(fi)
    i1 = min(len(_load_clip()) - 1, i0 + 1)
    w = fi - i0
    v = _frame_v(i0) if w < 0.02 else _frame_v(i0) * (1 - w) + _frame_v(i1) * w
    return v[..., None]


# ------------------------------------------------------------------ intros
def frame(name, T, d, mod, font_fn, beats):
    """Full RGBA frame for intro `name` at time T (0..d). Returns (image, fg colour)."""
    p = T / d
    title = getattr(mod, "TITLE", "").upper().split() or ["LISTEN"]
    if name == "sparkle":
        im = Image.new("RGBA", (W, H), BURG + (255,))
        r = 10 + 2300 * ease_in(p)  # corners covered exactly at the end of the intro (no blank hold)
        ImageDraw.Draw(im).polygon(sparkle_pts(W / 2, H / 2, r, rot=p * 1.6), fill=CREAM + (255,))
        return im, BURG
    if name in ("scribble", "skull"):
        return skull_clip(T, d), BURG
    raise ValueError(f"unknown intro {name!r}: use one of {NAMES}")


NAMES = ["sparkle", "scribble"]
