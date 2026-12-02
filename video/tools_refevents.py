#!/usr/bin/env python3
"""Read the word timing out of a reference lyric edit.

Usage: python3 tools_refevents.py ref.mp4 out_prefix [end_s]
Prints the times where the picture changes (a word appears / card flips) and writes out_prefix_sheet.png: a frame
just after each change, labelled with its time, so the lyric at each moment can be read off. Stop before the
TikTok outro with end_s.
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ref, pre = sys.argv[1], sys.argv[2]
end = float(sys.argv[3]) if len(sys.argv) > 3 else None
w, h = 160, 90
cmd = ["ffmpeg", "-v", "error"] + (["-t", str(end)] if end else []) + ["-i", ref, "-vf",
       f"fps=30,scale={w}:{h},format=gray", "-f", "rawvideo", "-"]
a = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.uint8).reshape(-1, h, w).astype(np.float32)
# ignore the corners (TikTok logo/handle) and look at text-ish change
a[:, :14, :40] = a[:, 14:15, :40].mean(axis=1, keepdims=True)
a[:, -16:, -40:] = a[:, -17:-16, -40:].mean(axis=1, keepdims=True)
d = np.array([0] + [np.abs(a[i] - a[i - 1]).mean() for i in range(1, len(a))])
base = np.convolve(d, np.ones(15) / 15, mode="same")
SENS = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
ev = [i for i in range(2, len(d) - 2) if d[i] == d[i - 2:i + 3].max() and d[i] > max(1.2 * SENS, 1.8 * SENS * base[i])]
ev = [i for k, i in enumerate(ev) if k == 0 or i - ev[k - 1] >= 3]
times = [round(i / 30, 2) for i in ev]
print(len(times), "events:", " ".join(f"{t:.2f}" for t in times))
# sheet of frames 3 frames after each event
fw = int(os.environ.get("FW", "300"))
frames = []
for t in times:
    crop = os.environ.get("CROP", "")  # e.g. CROP=iw*0.8:ih*0.4:iw*0.1:ih*0.3 to zoom on small text
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t + 0.12:.2f}", "-i", ref, "-frames:v", "1", "-vf",
                          (f"crop={crop}," if crop else "") + f"scale={fw}:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    fh = len(raw) // (fw * 3)
    im = Image.frombytes("RGB", (fw, fh), raw[:fw * fh * 3])
    ImageDraw.Draw(im).text((4, 2), f"{t:.2f}", fill=(255, 0, 0), font=ImageFont.load_default(18))
    frames.append(im)
cols = int(os.environ.get("COLS", "8"))
fh = frames[0].height if frames else 1
sheet = Image.new("RGB", (cols * fw, ((len(frames) + cols - 1) // cols) * fh))
for k, im in enumerate(frames):
    sheet.paste(im, ((k % cols) * fw, (k // cols) * fh))
sheet.save(pre + "_sheet.png")
