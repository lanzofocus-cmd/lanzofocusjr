"""Swap the bottom-right watermark on an already rendered video, without re-rendering it.

Usage: python3 tools_rewatermark.py in.mp4 out.mp4 [OLD_TEXT]   (OLD_TEXT defaults to "@lanzofocusjr")

render.py blends the watermark as white text at alpha 150 (font(26)) over the finished frame. This re-creates the
old text's exact alpha mask, un-blends it and blends the current render.WATERMARK in its place:
    frame = (out - white * a_old) / (1 - a_old);   new = frame * (1 - a_new) + white * a_new
The maths runs on the decoded YUV planes (luma per pixel, chroma per 2x2 block, white = Y 235 / UV 128), so there
is no RGB round trip. When the new text is the start of the old one ("@lanzofocus" in "@lanzofocusjr") it stays
exactly where those letters already were, so only the removed letters' pixels change. Audio is copied as is.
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


def main():
    src, dst = sys.argv[1], sys.argv[2]
    old = sys.argv[3] if len(sys.argv) > 3 else "@lanzofocusjr"
    new = render.WATERMARK
    a_old = wm_alpha(old, W - 60, "rm")                       # how every video up to Dec 2026 was drawn
    a_new = wm_alpha(new, render.WATERMARK_X, "lm")           # how render.py draws it now
    ys, xs = np.nonzero(np.abs(a_old - a_new) > 1e-6)
    if not len(ys):
        sys.exit("old and new watermark are identical")
    y0, y1 = (ys.min() - 4) // 2 * 2, (ys.max() + 6) // 2 * 2
    x0, x1 = (xs.min() - 4) // 2 * 2, (xs.max() + 6) // 2 * 2
    ao, an = a_old[y0:y1, x0:x1], a_new[y0:y1, x0:x1]

    def blocks(a):        # chroma sees the mean alpha of each 2x2 luma block
        return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).mean(axis=(1, 3))
    aoc, anc = blocks(ao), blocks(an)

    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height,r_frame_rate,pix_fmt", "-of", "csv=p=0", src], capture_output=True, text=True)
    w, h, pix, fps = probe.stdout.strip().split(",")[:4]
    assert (int(w), int(h)) == (W, H) and pix == "yuv420p", f"{src}: expected {W}x{H} yuv420p, got {w}x{h} {pix}"
    # safety: the old text must really be there (running this twice would punch the removed letters out as holes)
    gone = (a_old - a_new) > 0.45                      # pixels that only the old text covers strongly
    near = np.zeros_like(gone)
    near[max(0, ys.min() - 8):ys.max() + 9, max(0, xs.min() - 8):xs.max() + 9] = True
    near &= (a_old < 0.01) & (a_new < 0.01)
    sample = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "select='lt(n,90)'", "-vsync", "0",
                             "-frames:v", "90", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    nf = len(sample) // (W * H)
    lift = [np.frombuffer(sample[k * W * H:(k + 1) * W * H], dtype=np.uint8).reshape(H, W) for k in range(nf)]
    lift = np.median([fr[gone].mean() - fr[near].mean() for fr in lift])
    if lift < 25:
        sys.exit(f"{src}: no '{old}' watermark found (text lift {lift:.0f}); left unchanged")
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
        U = f[ny:ny + nc].reshape(H // 2, W // 2)
        V = f[ny + nc:].reshape(H // 2, W // 2)
        reg = Y[y0:y1, x0:x1].astype(np.float64)
        sc = np.clip((reg - 235.0 * ao) / (1.0 - ao), 16, 235)
        Y[y0:y1, x0:x1] = np.clip(sc * (1.0 - an) + 235.0 * an + 0.5, 0, 255).astype(np.uint8)
        for P in (U, V):
            reg = P[y0 // 2:y1 // 2, x0 // 2:x1 // 2].astype(np.float64)
            sc = np.clip((reg - 128.0 * aoc) / (1.0 - aoc), 16, 240)
            P[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = np.clip(sc * (1.0 - anc) + 128.0 * anc + 0.5, 0, 255).astype(np.uint8)
        enc.stdin.write(f.tobytes())
        frames += 1
    enc.stdin.close()
    if enc.wait() != 0 or dec.wait() != 0:
        sys.exit(f"ffmpeg failed on {src}")
    print(f"{dst}: {frames} frames")


if __name__ == "__main__":
    main()
