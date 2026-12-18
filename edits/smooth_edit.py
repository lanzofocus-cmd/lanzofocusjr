#!/usr/bin/env python3
"""AI-smooth an exported edit: RIFE frame interpolation to a constant frame rate, then a clean,
sharp, high-bitrate encode for TikTok/Reels.

usage: python3 -I edits/smooth_edit.py input.mp4 output.mp4 [fps=60] [model.onnx]
Works on variable-frame-rate exports (mixed 24/30/60 fps): every output frame is placed at its exact
time between the two real source frames around it. Hard cuts and flashes are never blended.
Motion blur (on by default, MBLUR=0 to turn off): every frame is averaged with a second AI sub-frame
half a frame later, like a 180-degree camera shutter. Still parts stay sharp.
Needs: pip install onnxruntime numpy; the RIFE 4.9 model (~21 MB) downloads itself on first run.
Speed (4-core CPU, no GPU): ~2.3 s per AI frame, so ~45 min for a 13-20 s clip at 1280x1280.
"""
import json, os, subprocess, sys, time
import numpy as np
import onnxruntime as ort

src, dst = sys.argv[1], sys.argv[2]
FPS = int(sys.argv[3]) if len(sys.argv) > 3 else 60
MODEL = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "rife49.onnx")
MODEL_URL = "https://huggingface.co/yuvraj108c/rife-onnx/resolve/main/rife49_ensemble_True_scale_1_sim.onnx"
if not os.path.exists(MODEL):
    os.makedirs(os.path.dirname(MODEL), exist_ok=True)
    print("downloading RIFE model ->", MODEL, flush=True)
    subprocess.run(["curl", "-sSfL", "-o", MODEL, MODEL_URL], check=True)
CUT = 42.0      # mean abs diff (0-255, 64x64 grey) above which two frames are a cut: no blending
SAME = 0.6      # below this the frames are identical (a hold): just repeat

info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                           "stream=width,height:frame=best_effort_timestamp_time,duration_time",
                                           "-of", "json", src]))
w, h = info["streams"][0]["width"], info["streams"][0]["height"]
pts = np.array([float(f["best_effort_timestamp_time"]) for f in info["frames"]])
pts -= pts[0]
last_dur = float(info["frames"][-1].get("duration_time") or 1 / 30)
total = pts[-1] + last_dur

raw = subprocess.run(["ffmpeg", "-v", "quiet", "-i", src, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     stdout=subprocess.PIPE, check=True).stdout
frames = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
n = min(len(frames), len(pts))
frames, pts = frames[:n], pts[:n]
print(f"{n} source frames, {w}x{h}, {total:.2f}s -> {FPS} fps", flush=True)

# small grey thumbnails for cut/hold detection
thumbs = frames[:, :: max(1, h // 64), :: max(1, w // 64)].mean(3)
diff = np.abs(np.diff(thumbs, axis=0)).mean((1, 2))

opt = ort.SessionOptions()
opt.intra_op_num_threads = os.cpu_count() or 4
sess = ort.InferenceSession(MODEL, opt, providers=["CPUExecutionProvider"])
ph, pw = (h + 31) // 32 * 32, (w + 31) // 32 * 32  # RIFE needs multiples of 32


def tensor(img):
    x = img.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
    return np.pad(x, ((0, 0), (0, 0), (0, ph - h), (0, pw - w)), mode="edge")


cache = {}


def t_of(i):
    if i not in cache:
        if len(cache) > 6:
            cache.clear()
        cache[i] = tensor(frames[i])
    return cache[i]


# encode: light deblock of the source compression, contrast-adaptive sharpening, high-bitrate x264
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                        "-i", src, "-map", "0:v", "-map", "1:a?",
                        "-vf", "deblock=filter=weak:block=8,cas=strength=0.45,format=yuv420p",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "11", "-tune", "animation", "-profile:v", "high",
                        "-g", str(FPS * 2), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)

MBLUR = os.environ.get("MBLUR", "1") != "0"  # 180-degree shutter motion blur from a 2nd AI sub-frame
MB_FAST = float(os.environ.get("MB_FAST", "0.03"))  # share of pixels that moved -> more blur sub-frames
MB_MAX = 6
DEBUG = os.environ.get("DEBUG") == "1"
nout = int(round(total * FPS))
made, t0 = 0, time.time()


def frame_at(t):
    """(float32 HxWx3 image in 0-1, index of the source frame shown/left of t)."""
    global made
    i = int(np.searchsorted(pts, t + 1e-4, side="right") - 1)
    i = max(0, min(i, n - 1))
    if i == n - 1 or abs(t - pts[i]) < 1e-3:
        return frames[i].astype(np.float32) / 255, i
    j = i + 1
    s = (t - pts[i]) / (pts[j] - pts[i])
    if diff[i] < SAME:
        return frames[i].astype(np.float32) / 255, i
    if diff[i] > CUT:  # a cut or flash: show the nearest real frame, never a ghosted blend
        return (frames[i] if s < 0.5 else frames[j]).astype(np.float32) / 255, i
    y = sess.run(None, {"img0": t_of(i), "img1": t_of(j), "timestep": np.array([s], np.float32)})[0]
    made += 1
    return np.clip(y[0, :, :h, :w].transpose(1, 2, 0), 0, 1), i


def crosses_cut(t0_, t1_):
    a = int(np.searchsorted(pts, t0_ + 1e-4, side="right") - 1)
    b = int(np.searchsorted(pts, t1_ + 1e-4, side="right") - 1)
    return any(diff[k] > CUT for k in range(max(0, a), min(b + 1, n - 1)))


for k in range(nout):
    t = k / FPS
    img, i = frame_at(t)
    if MBLUR and k < nout - 1 and not crosses_cut(t, t + 0.5 / FPS):
        img2, _ = frame_at(t + 0.5 / FPS)
        # fast motion (shakes, whips): two samples would show as a double image, so fill the shutter with
        # more AI sub-frames until it reads as one smooth streak
        m = float(np.abs(img[::4, ::4] - img2[::4, ::4]).max(axis=2).__gt__(0.12).mean())
        nsub = 2 if m < MB_FAST else min(MB_MAX, 2 + int(np.ceil((m - MB_FAST) / MB_FAST * 2)) + 1)
        if DEBUG:
            print(f"{k} motion {m:.4f} samples {nsub}", flush=True)
        if nsub == 2:
            img = (img + img2) * 0.5
        else:
            acc = img + img2
            for q in range(1, nsub - 1):
                acc += frame_at(t + 0.5 / FPS * q / (nsub - 1))[0]
            img = acc / nsub
    out = (img * 255 + 0.5).astype(np.uint8)
    enc.stdin.write(np.ascontiguousarray(out).tobytes())
    if k % 60 == 0:
        print(f"{k}/{nout} frames ({made} AI-generated, {time.time() - t0:.0f}s)", flush=True)
enc.stdin.close()
enc.wait()
print("done:", dst, f"{made} AI frames", flush=True)
