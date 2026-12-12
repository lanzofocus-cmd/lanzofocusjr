"""Extract the skull-intro alpha (cream-ness per pixel) from the E190 reference, ASTRE logo removed.

Full 1920x1080, motion-interpolated from 30 to 120 fps (ffmpeg minterpolate) so the intro stays smooth when it is
stretched over a long gap before the first word. Writes assets/skull_intro_mask.mp4 (grayscale, near-lossless);
render_lyric.py reads it and blends neighbouring frames for any length.
"""
import subprocess, sys, numpy as np
src = sys.argv[1] if len(sys.argv) > 1 else "../video/assets/lyric_intros/skull_intro_ref.mp4"
out = sys.argv[2] if len(sys.argv) > 2 else "assets/skull_intro_mask.mp4"
W, H = 1920, 1080
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-vf",
                        f"scale={W}:{H}:flags=lanczos,minterpolate=fps=120:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
                        "-r", "120", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "6",
                        "-pix_fmt", "gray", out], stdin=subprocess.PIPE)
y0, y1, x0, x1 = 940, 1056, 770, 1150          # ASTRE logo box (full res)
k = np.linspace(0, 1, y1 - y0)[:, None]
n = 0
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    b = np.frombuffer(buf, np.uint8).reshape(H, W, 3)[..., 2].astype(np.float32)
    m = np.clip((b - 12) / 150, 0, 1)
    m = np.clip((m - 0.08) / 0.86, 0, 1)        # drop the faint halo and the lighter background centre
    top, bot = m[y0 - 1, x0:x1], m[y1, x0:x1]
    m[y0:y1, x0:x1] = top[None] * (1 - k) + bot[None] * k   # vertical fill across the logo box
    enc.stdin.write((m * 255 + 0.5).astype(np.uint8).tobytes())
    n += 1
enc.stdin.close(); enc.wait(); dec.wait()
print(n, "frames ->", out)
