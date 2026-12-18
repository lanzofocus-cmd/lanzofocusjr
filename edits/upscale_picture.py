"""Make the user's pictures square (1:1) and AI-upscale them (Real-ESRGAN x4plus, CPU).

Usage: python3 -I edits/upscale_picture.py OUT_DIR SIZE image1.jpg [image2.jpg ...]
  SIZE = output side in px (e.g. 2160). Writes OUT_DIR/<name>_1x1_<SIZE>.jpg (quality 96, 4:4:4).

Squaring: square-ish pictures (<4 % off) are centre-cropped. Pictures on a plain background (white/black
paper, flat colour) are framed around their content and the background is extended, so nothing is cut.
Other pictures (photos) are centre-cropped. Then Real-ESRGAN x4 (removes blur and JPEG blocks), Lanczos to SIZE, and finish() (texture back, clean bg).
The model downloads itself into edits/models/ (gitignored).
"""
import os
import sys
import time
import urllib.request

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "realesrgan_x4plus.onnx")
URL = "https://huggingface.co/julienkay/Real-ESRGAN-onnx/resolve/main/onnx/RealESRGAN_x4plus.onnx"
TILE, PAD = 256, 16


def plain_border(a):
    """Background colour if the picture's border is one flat colour, else None."""
    b = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    med = np.median(b, axis=0)
    if np.mean(np.abs(b - med).max(axis=1) < 18) > 0.97:
        return med
    return None


def make_square(img):
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w = a.shape[:2]
    if abs(w - h) / max(w, h) < 0.04:
        s = min(w, h)
        x, y = (w - s) // 2, (h - s) // 2
        return img.crop((x, y, x + s, y + s)), "centre crop"
    bg = plain_border(a)
    if bg is None:
        s = min(w, h)
        x, y = (w - s) // 2, (h - s) // 2
        return img.crop((x, y, x + s, y + s)), "centre crop (photo)"
    ys, xs = np.where(np.abs(a - bg).max(axis=2) > 40)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    s = int(np.clip(max(x1 - x0, y1 - y0) * 1.16, min(w, h), max(w, h)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    left, top = int(round(cx - s / 2)), int(round(cy - s / 2))
    out = Image.new("RGB", (s, s), tuple(int(v) for v in bg))
    out.paste(img.convert("RGB"), (-left, -top))
    return out, "framed on content, background extended"


def upscale(sess, img):
    a = np.asarray(img).astype(np.float32).transpose(2, 0, 1) / 255
    _, h, w = a.shape
    out = np.zeros((3, h * 4, w * 4), np.float32)
    for y in range(0, h, TILE):
        for x in range(0, w, TILE):
            y0, x0 = max(0, y - PAD), max(0, x - PAD)
            y1, x1 = min(h, y + TILE + PAD), min(w, x + TILE + PAD)
            r = sess.run(None, {"input": a[None, :, y0:y1, x0:x1]})[0][0]
            ty, tx = (y - y0) * 4, (x - x0) * 4
            th, tw = (min(h, y + TILE) - y) * 4, (min(w, x + TILE) - x) * 4
            out[:, y * 4:y * 4 + th, x * 4:x * 4 + tw] = r[:, ty:ty + th, tx:tx + tw]
    return Image.fromarray((np.clip(out, 0, 1).transpose(1, 2, 0) * 255 + 0.5).astype(np.uint8))


def finish(sq, esr, S):
    """Bring back the original's real texture (paper grain, walls) where the AI smoothed it, keep letters clean;
    plain black/white backgrounds get cleaned instead; black-and-white pictures lose compression colour specks."""
    o = np.asarray(sq.convert("RGB")).astype(np.float32)
    bgc = plain_border(o)
    esr = np.asarray(esr).astype(np.float32)
    if bgc is None and sq.width >= 600:
        lan = np.asarray(sq.convert("RGB").resize((S, S), Image.LANCZOS)).astype(np.float32)
        g = np.asarray(Image.fromarray(esr.mean(axis=2).astype(np.uint8)).filter(ImageFilter.FIND_EDGES)).astype(np.float32)
        m = Image.fromarray(((g > 40) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))
        m = np.asarray(m).astype(np.float32)[..., None] / 255
        tex = lan - np.asarray(Image.fromarray(lan.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
        rng = np.random.default_rng(1)
        grain = np.asarray(Image.fromarray(rng.normal(128, 40, (S, S)).clip(0, 255).astype(np.uint8))
                           .filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)[..., None] - 128
        res = esr * m + (esr + tex * 1.5 + grain * 0.2) * (1 - m)
    else:
        res = esr
        if bgc is not None and bgc.mean() < 40:
            res = (res - 14) * 255 / 241
        elif bgc is not None and bgc.mean() > 215:
            res = res * 255 / 243
    if np.mean((o.max(axis=2) - o.min(axis=2)) > 25) < 0.0005:
        res = res.mean(axis=2, keepdims=True).repeat(3, axis=2)
    return Image.fromarray(res.clip(0, 255).astype(np.uint8))


def main():
    out_dir, size, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    if not os.path.exists(MODEL):
        os.makedirs(os.path.dirname(MODEL), exist_ok=True)
        urllib.request.urlretrieve(URL, MODEL)
    so = ort.SessionOptions()
    so.intra_op_num_threads = os.cpu_count()
    sess = ort.InferenceSession(MODEL, so, providers=["CPUExecutionProvider"])
    for k, f in enumerate(files, 1):
        t0 = time.time()
        img = Image.open(f)
        sq, how = make_square(img)
        small = sq.resize((size // 2, size // 2), Image.LANCZOS) if sq.width > size // 2 else sq  # keep the AI pass fast
        big = finish(sq, upscale(sess, small.convert("RGB")).resize((size, size), Image.LANCZOS), size)
        name = os.path.splitext(os.path.basename(f))[0]
        dst = os.path.join(out_dir, f"{k:02d}_{name}_1x1_{size}.jpg")
        big.save(dst, quality=96, subsampling=0)
        print(f"{dst}  {img.width}x{img.height} -> {size}x{size} ({how}) {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
