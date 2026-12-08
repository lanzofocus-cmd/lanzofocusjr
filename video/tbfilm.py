"""Shared plumbing for TaleBros shorts (9:16): voice lines + lip sync, keyframed camera, narrator captions,
end card, parallel rendering, contact sheets and audio helpers. Each episode's film.py supplies the
scenes (frame drawing), the timeline and its own sound design.
"""
import json, math, os, subprocess, sys, tempfile
from multiprocessing import Pool

import cairo
import numpy as np
import soundfile as sf

import talebros as tb
from talebros import rgb, back_out, ease, INK

W, H, FPS, SR = 1080, 1920, 30, 44100
ROOT = os.path.dirname(os.path.abspath(__file__))


def seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a)))


class Voices:
    """Voice lines recorded by the episode's voices.py (vo/<id>.wav + vo/durations.json)."""

    def __init__(self, here, starts, speakers):
        self.here, self.start, self.speaker = here, starts, speakers
        self.dur = json.load(open(os.path.join(here, "vo", "durations.json")))
        self.env = {}
        for k in starts:
            a, sr = sf.read(os.path.join(here, "vo", k + ".wav"), dtype="float32")
            hop = sr // FPS
            rms = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a), hop)])
            self.env[k] = np.clip(rms / (rms.max() + 1e-6) * 1.4, 0, 1)

    def talk(self, who, t):
        for k, sp in self.speaker.items():
            if sp == who and self.start[k] <= t < self.start[k] + self.dur[k]:
                e = self.env[k]
                return float(e[min(int((t - self.start[k]) * FPS), len(e) - 1)])
        return 0.0

    def track(self, n):
        voice = np.zeros(n, np.float32)
        for k, t0 in self.start.items():
            a = load(os.path.join(self.here, "vo", k + ".wav"))
            s = voice[int(t0 * SR):int(t0 * SR) + len(a)]
            s += a[:len(s)] * (1.0 if k.startswith("n") else 1.08)
        return voice


def keyed_camera(keys, t, shakes=()):
    """keys: [(t, cx, cy, zoom)], eased between keys; a repeated t is a hard cut.
    shakes: [(t0, dur, amplitude)] decaying screen shakes."""
    for i in range(len(keys) - 1):
        a, b = keys[i], keys[i + 1]
        if a[0] <= t < b[0]:
            u = ease((t - a[0]) / (b[0] - a[0]))
            cx, cy, z = (a[j] + (b[j] - a[j]) * u for j in (1, 2, 3))
            break
    else:
        cx, cy, z = keys[-1][1:]
    sh = 0.0
    for t0, d, amp in shakes:
        if t0 <= t < t0 + d:
            sh = max(sh, amp * (1 - (t - t0) / d))
    sx = sh * math.sin(t * 91.0) * math.cos(t * 13.0)
    sy = sh * math.cos(t * 77.0)
    return cx + sx / z, cy + sy / z, z


def to_screen(cam, x, y):
    cx, cy, z = cam
    return (x - cx) * z + W / 2, (y - cy) * z + H / 2


def apply_camera(c, cam):
    cx, cy, z = cam
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-cx, -cy)


def narr_caption(c, text, t0, d, t, hot=(), until=1e9, size=76, y=215, pop_s=2.5):
    """Narrator line revealed word by word at the top of the frame; words in `hot` turn yellow."""
    if not (t0 - 0.1 <= t < min(until, t0 + d + 0.6)):
        return
    words = text.upper().split()
    lines = tb.wrap(c, words, size, 940)
    total = sum(len(w) for w in words)
    acc, starts = 0, []
    for w in words:
        starts.append(t0 + d * 0.95 * acc / total)
        acc += len(w)
    n = 0
    for line in lines:
        widths = [tb.text_size(c, w + " ", size)[0] for w in line]
        x = W / 2 - (sum(widths) - tb.text_size(c, " ", size)[0]) / 2
        for w, ww in zip(line, widths):
            st = starts[n]
            n += 1
            if t >= st:
                pop = max(0.01, back_out((t - st) / 0.18, pop_s))
                col = rgb("#ffd23a") if w.strip(".,!?").startswith(tuple(hot)) else (1, 1, 1)
                c.save()
                c.translate(x + ww / 2, y - 28)
                c.scale(pop, pop)
                tb.outlined_text(c, w, 0, 28, size, col, INK, 16)
                c.restore()
            x += ww
        y += size * 1.13


def bubbles(c, t, cam, P, voices, text, size=64):
    for k, who in voices.speaker.items():
        t0, d = voices.start[k], voices.dur[k]
        if t0 - 0.05 <= t < t0 + d + 0.6 and who in P:
            hx, hy = tb.to_world(P[who], (0, -480))
            sx, sy = to_screen(cam, hx, hy)
            tb.speech_bubble(c, text[k], sx, sy, 1 if sx < W / 2 else -1, (t - t0 + 0.05) / 0.25,
                             size=size, maxw=620, above=110)


def end_card(c, t, t_logo):
    if t < t_logo:
        return
    k = (t - t_logo) / 0.45
    c.set_source_rgba(0, 0, 0, 0.45 * min(1, k))
    c.paint()
    tb.ribbon(c, "TaleBros", W / 2, 760, rgb("#d8322a"), 132, k)
    if t > t_logo + 0.35:
        tb.outlined_text(c, "3 BROS. INFINITE STORIES.", W / 2, 930, 60, rgb("#ffd23a"), INK, 12)


def vignette(c, strength=0.5):
    rg = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75)
    rg.add_color_stop_rgba(0, 0, 0, 0, 0)
    rg.add_color_stop_rgba(1, 0, 0, 0, strength)
    c.set_source(rg)
    c.paint()


def flash(c, t, t0, d=0.25, a=0.6, col=(1, 1, 1)):
    if t0 <= t < t0 + d:
        c.set_source_rgba(*col, a * (1 - (t - t0) / d))
        c.paint()


# ------------------------------------------------------------------ audio helpers
def load(path):
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(SR), "-ac", "1", tmp.name], check=True)
        a, _ = sf.read(tmp.name, dtype="float32")
    return a


def tt(d):
    return np.arange(int(d * SR)) / SR


class Sfx:
    """Tiny synth for cartoon sound effects, mixed into one mono track."""

    def __init__(self, n, seed=2):
        self.out = np.zeros(n, np.float32)
        self.rng = np.random.default_rng(seed)

    def put(self, t0, sig, g=1.0):
        a = int(t0 * SR)
        s = self.out[a:a + len(sig)]
        s += np.asarray(sig[:len(s)], np.float32) * g

    def noise(self, d):
        return self.rng.standard_normal(int(d * SR)).astype(np.float32)

    @staticmethod
    def lp(x, k):
        return np.convolve(x, np.ones(k) / k, mode="same").astype(np.float32)

    def whoosh(self, t0, d=0.4, g=0.25):
        self.put(t0, self.lp(self.noise(d), 20) * np.sin(np.pi * tt(d) / d), g)

    def boom(self, t0, g=0.9, f0=60):
        x = tt(1.2)
        self.put(t0, np.sin(2 * np.pi * (f0 - 25 * x) * x) * np.exp(-x * 3), g)
        self.put(t0, self.lp(self.noise(0.4), 8) * np.exp(-tt(0.4) * 9), g * 0.5)

    def thud(self, t0, g=0.8):
        self.put(t0, self.lp(self.noise(0.25), 25) * np.exp(-tt(0.25) * 14), g)
        x = tt(0.3)
        self.put(t0, np.sin(2 * np.pi * (90 - 40 * x) * x) * np.exp(-x * 12), g * 0.8)

    def pop(self, t0, g=0.4):
        x = tt(0.15)
        self.put(t0, np.sin(2 * np.pi * (500 + 1800 * x) * x) * np.exp(-x * 25), g)

    def bell(self, t0, f=1318.5, g=0.2, d=0.9):
        x = tt(d)
        self.put(t0, np.sin(2 * np.pi * f * x) * np.exp(-x * 4), g)

    def logo(self, t0):
        self.whoosh(t0 - 0.2, 0.5, 0.3)
        self.bell(t0 + 0.1, 1318, 0.15, 0.8)


def duck_curve(voice, depth=0.6):
    act = np.convolve((np.abs(voice) > 0.02).astype(np.float32), np.ones(int(0.25 * SR)) / (0.25 * SR), "same")
    return 1.0 - depth * np.clip(act * 3, 0, 1)


def song_at(path, n, drop_in_song, drop_at):
    """Music placed so the song's `drop_in_song` second lands at video time `drop_at`."""
    song = load(path)
    out = np.zeros(n, np.float32)
    off = int((drop_in_song - drop_at) * SR)
    if off >= 0:
        seg_ = song[off:off + n]
        out[:len(seg_)] = seg_
    else:
        seg_ = song[:n + off]
        out[-off:-off + len(seg_)] = seg_
    return out


def master(x):
    return np.tanh(x * 1.1) * 0.9


# ------------------------------------------------------------------ rendering
def _render_range(args):
    frame_fn, a, b, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(bytes(frame_fn(f / FPS).get_data()))
    p.stdin.close()
    p.wait()
    return path


def main(frame_fn, mix_fn, end, out, argv=None):
    """CLI: no args = full render; --still T out.png; --sheet T1,T2,... out.jpg"""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) > 2 and argv[0] == "--still":
        frame_fn(float(argv[1])).write_to_png(argv[2])
        return
    if len(argv) > 2 and argv[0] == "--sheet":
        from PIL import Image
        ims = []
        for t in [float(x) for x in argv[1].split(",")]:
            s = frame_fn(t)
            im = Image.frombuffer("RGBA", (W, H), bytes(s.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
            ims.append(im.resize((W // 3, H // 3)))
        cols = 4
        sheet = Image.new("RGB", (cols * W // 3, ((len(ims) + cols - 1) // cols) * H // 3))
        for i, im in enumerate(ims):
            sheet.paste(im, ((i % cols) * W // 3, (i // cols) * H // 3))
        sheet.save(argv[2], quality=85)
        return
    os.makedirs(os.path.dirname(out), exist_ok=True)
    nf = int(end * FPS)
    tmp = tempfile.mkdtemp()
    parts = 4
    ranges = [(frame_fn, nf * i // parts, nf * (i + 1) // parts, os.path.join(tmp, f"p{i}.mp4")) for i in range(parts)]
    with Pool(parts) as pool:
        files = pool.map(_render_range, ranges)
    with open(os.path.join(tmp, "list.txt"), "w") as f:
        for p in files:
            f.write(f"file '{p}'\n")
    wav = os.path.join(tmp, "mix.wav")
    sf.write(wav, mix_fn(), SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"),
                    "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True)
    print("wrote", out)
