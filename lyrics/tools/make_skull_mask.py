"""Build the skull-intro mask from the E190 reference: clean, crisp, high frame rate.

The reference is a compressed 30 fps TikTok clip. For each frame:
  * take the cream-ness (blue channel), fill the ASTRE logo box,
  * denoise (median + edge-preserving bilateral) so compression blotches vanish,
  * cut a crisp shape at the mid level at 2x resolution, downsampled for clean anti-aliased edges,
  * drop specks and pin-holes smaller than MIN_AREA px.
In-between frames (x8 -> 240 fps) come from DIS optical flow on the soft maps and are re-cut, so they are as
sharp as the real frames (no ghosting, unlike ffmpeg minterpolate or frame blending).

usage: python3 tools/make_skull_mask.py [src.mp4] [out.mp4]   -> assets/skull_intro_mask.mp4 (gray, 240 fps)
"""
import subprocess, sys
import numpy as np, cv2

src = sys.argv[1] if len(sys.argv) > 1 else "../video/assets/lyric_intros/skull_intro_ref.mp4"
out = sys.argv[2] if len(sys.argv) > 2 else "assets/skull_intro_mask.mp4"
W, H, UP = 1920, 1080, 8
SS = 2                                          # cut the shape at 2x resolution, then downsample
MIN_AREA = 40 * 4                               # at 2x resolution
y0, y1, x0, x1 = 940, 1056, 770, 1150          # ASTRE logo box (full res)

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={W}:{H}:flags=lanczos",
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
k = np.linspace(0, 1, y1 - y0)[:, None]


def soft(fr):
    b = fr[..., 2].astype(np.float32)
    m = np.clip((b - 12) / 150, 0, 1)
    m = np.clip((m - 0.08) / 0.86, 0, 1)
    top, bot = m[y0 - 1, x0:x1], m[y1, x0:x1]
    m[y0:y1, x0:x1] = top[None] * (1 - k) + bot[None] * k
    u = (m * 255).astype(np.uint8)
    u = cv2.medianBlur(u, 5)
    u = cv2.bilateralFilter(u, 7, 30, 3)
    return u.astype(np.float32) / 255


def clean_bin(b):
    """Remove small islands and small holes from a boolean mask."""
    for val in (1, 0):
        src_ = (b == val).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(src_, connectivity=8)
        small = np.zeros(n, bool)
        small[1:] = st[1:, cv2.CC_STAT_AREA] < MIN_AREA
        b = np.where(small[lab], 1 - val, b).astype(np.uint8)
    return b


def crisp(s):
    s = cv2.resize(s, (W * SS, H * SS), interpolation=cv2.INTER_CUBIC)
    s = cv2.GaussianBlur(s, (0, 0), 1.0 * SS)          # smooth the contour before cutting
    b = clean_bin((s > 0.5).astype(np.uint8))
    a = cv2.resize(b.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)   # supersampled anti-aliasing
    return np.clip(a, 0, 1)


S = [soft(f) for f in frames]
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}",
                        "-r", str(30 * UP), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "4",
                        "-pix_fmt", "gray", out], stdin=subprocess.PIPE)
n = 0
for i in range(len(S)):
    enc.stdin.write((crisp(S[i]) * 255 + 0.5).astype(np.uint8).tobytes()); n += 1
    if i + 1 == len(S):
        break
    A, B = (S[i] * 255).astype(np.uint8), (S[i + 1] * 255).astype(np.uint8)
    fab = dis.calc(A, B, None)
    fba = dis.calc(B, A, None)
    for j in range(1, UP):
        a = j / UP
        wa = cv2.remap(S[i], gx + a * fba[..., 0], gy + a * fba[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        wb = cv2.remap(S[i + 1], gx + (1 - a) * fab[..., 0], gy + (1 - a) * fab[..., 1], cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)
        enc.stdin.write((crisp((1 - a) * wa + a * wb) * 255 + 0.5).astype(np.uint8).tobytes()); n += 1
enc.stdin.close(); enc.wait()
print(len(S), "source frames ->", n, "frames ->", out)
