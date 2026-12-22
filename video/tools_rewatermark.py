"""Swap the bottom-right watermark on an already rendered video, without re-rendering it.

Usage: python3 tools_rewatermark.py in.mp4 out.mp4 [--old TEXT] [--fixup]
  --old TEXT  the handle burnt into in.mp4 (default "@lanzofocusjr"); it is replaced by render.WATERMARK
  --fixup     in.mp4 was already swapped by the first, plain version of this tool (Dec 22 2026), which left a faint
              ghost of the removed letters; clean that area up the same way
  --force     skip the check that the expected text is really there (it samples frames across the video and can
              misjudge a video whose bottom-right corner is bright nearly all the time)

render.py blends the watermark as white text at alpha 150 (font(26)) over the finished frame, so the scene under
it can be recovered from the old text's exact alpha mask:  scene = (out - white * a) / (1 - a). Under the text
that division also multiplies the video's compression noise by up to 2.4x, which leaves a faint ghost of the
removed letters. So inside the removed letters (plus a 4 px margin, which holds the encoder's ringing) the scene is
rebuilt from its surroundings, and the recovered detail is only added back where it is clearly bigger than that
noise (a smooth shrink, so real edges crossing the text survive). The maths runs on the decoded YUV planes (luma
per pixel, chroma per 2x2 block); the new text sits exactly where its letters already were, so everything outside
the removed letters keeps its original pixel values. Audio is copied as is.
"""
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

import render
from render import W, H, font


def wm_alpha(text, x, anchor):
    lay = Image.new("RGBA", (W, H))
    ImageDraw.Draw(lay).text((x, render.WATERMARK_Y), text, font=font(26, False), fill=(255, 255, 255, 150), anchor=anchor)
    return np.asarray(lay.getchannel("A"), dtype=np.float64) / 255.0


def blur(x, s):
    r = int(np.ceil(3 * s))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    p = np.pad(x, r, mode="edge")
    p = sum(k[i] * p[:, i:i + p.shape[1] - 2 * r] for i in range(2 * r + 1))
    return sum(k[i] * p[i:i + p.shape[0] - 2 * r, :] for i in range(2 * r + 1))


def dilate(m, n):
    for _ in range(n):
        p = np.pad(m, 1)
        m = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


class Plane:
    """The swap for one YUV plane's crop: ao/an = old/new text alpha, white = that plane's value for white."""

    def __init__(self, ao, an, white, lo, hi, s, r, t0, fixup):
        self.a_in = an if fixup else ao            # the text that is in the picture now
        self.an, self.white, self.lo, self.hi, self.s = an, white, lo, hi, s
        self.zone = dilate(ao > an + 1e-3, r)      # removed letters + margin: rebuilt
        self.conf = (1 - np.maximum(ao, an)) ** 2 * ~self.zone   # trust in the recovered scene outside the zone
        self.norm = np.maximum(blur(self.conf, s), 1e-6)
        self.tau2 = (t0 / (1 - ao)) ** 2           # the noise level the recovery amplified there

    def apply(self, P):
        U = (P - self.white * self.a_in) / (1 - self.a_in)
        base = blur(self.conf * U, self.s) / self.norm
        d = U - base
        F = np.where(self.zone, base + d * d * d / (d * d + self.tau2), U)
        F = np.clip(F, self.lo, self.hi)
        return np.clip(F * (1 - self.an) + self.white * self.an + 0.5, 0, 255).astype(np.uint8)


def text_lift(src, masks, ref):
    """For each mask: median, over every 15th frame of the video, of (mean luma on mask) - (mean luma on ref).
    White text at alpha 150 lifts dark pixels by ~100 levels and still by ~20 over a bright background."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", r"select=not(mod(n\,15))", "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    n = len(raw) // (W * H)
    fr = [np.frombuffer(raw[k * W * H:(k + 1) * W * H], dtype=np.uint8).reshape(H, W) for k in range(n)]
    return [float(np.median([f[m].mean() - f[ref].mean() for f in fr])) for m in masks]


def main():
    args = sys.argv[1:]
    fixup = "--fixup" in args
    old = "@lanzofocusjr"
    if "--old" in args:
        i = args.index("--old")
        old = args[i + 1]
        del args[i:i + 2]
    src, dst = [a for a in args if a not in ("--fixup", "--force")]
    new = render.WATERMARK
    a_old = wm_alpha(old, W - 60, "rm")                       # how every video up to Dec 2026 was drawn
    a_new = wm_alpha(new, render.WATERMARK_X, "lm")           # how render.py draws it now
    ys, xs = np.nonzero((a_old > 0) | (a_new > 0))
    m = 18                                                    # room for the margin and the blur around the text
    y0, y1 = (ys.min() - m) // 2 * 2, min(H, (ys.max() + m + 2) // 2 * 2)
    x0, x1 = (xs.min() - m) // 2 * 2, min(W, (xs.max() + m + 2) // 2 * 2)
    ao, an = a_old[y0:y1, x0:x1], a_new[y0:y1, x0:x1]

    # safety: make sure the picture holds the text we think it holds
    gone = (a_old - a_new) > 0.45                             # pixels only the old text covers strongly
    kept = a_new > 0.45
    ref = np.zeros((H, W), bool)
    ref[y0:y1, x0:x1] = ~dilate((ao > 0) | (an > 0), 3)       # background right around the text
    lift_gone, lift_kept = text_lift(src, (gone, kept), ref) if "--force" not in args else (99, 99)
    if fixup and "--force" in args:
        lift_gone = 0
    if lift_kept < 25:
        sys.exit(f"{src}: no watermark found at the bottom right (lift {lift_kept:.0f}); left unchanged")
    if not fixup and lift_gone < 25:
        sys.exit(f"{src}: no '{old}' watermark found (lift {lift_gone:.0f}); left unchanged")
    if fixup and lift_gone > 12:
        sys.exit(f"{src}: still shows '{old}' (lift {lift_gone:.0f}); run without --fixup")

    def blocks(a):        # chroma sees the mean alpha of each 2x2 luma block
        return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean(axis=(1, 3))
    luma = Plane(ao, an, 235.0, 16, 235, 3.0, 4, 5.0, fixup)
    chroma = Plane(blocks(ao), blocks(an), 128.0, 16, 240, 1.5, 2, 4.0, fixup)

    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,r_frame_rate,pix_fmt", "-of", "csv=p=0", src], capture_output=True, text=True)
    w, h, pix, fps = probe.stdout.strip().split(",")[:4]
    assert (int(w), int(h)) == (W, H) and pix == "yuv420p", f"{src}: expected {W}x{H} yuv420p, got {w}x{h} {pix}"
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}",
                            "-r", fps, "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264",
                            "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy",
                            "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    ny, nc = W * H, (W // 2) * (H // 2)
    frames = 0
    while True:
        buf = dec.stdout.read(ny + 2 * nc)
        if len(buf) < ny + 2 * nc:
            break
        f = np.frombuffer(buf, dtype=np.uint8).copy()
        Y = f[:ny].reshape(H, W)
        Y[y0:y1, x0:x1] = luma.apply(Y[y0:y1, x0:x1].astype(np.float64))
        for P in (f[ny:ny + nc].reshape(H // 2, W // 2), f[ny + nc:].reshape(H // 2, W // 2)):
            P[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = chroma.apply(P[y0 // 2:y1 // 2, x0 // 2:x1 // 2].astype(np.float64))
        enc.stdin.write(f.tobytes())
        frames += 1
    enc.stdin.close()
    if enc.wait() != 0 or dec.wait() != 0:
        sys.exit(f"ffmpeg failed on {src}")
    print(f"{dst}: {frames} frames")


if __name__ == "__main__":
    main()
