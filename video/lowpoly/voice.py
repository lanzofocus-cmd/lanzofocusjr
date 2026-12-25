#!/usr/bin/env python3
"""Voices, mouth movement, word times and soundtrack for a low-poly story.
Usage: python3 lowpoly/voice.py projects/<name>   (reads story.json, writes audio.wav + data.json)
Needs the Kokoro files listed in tts/speak.py; `pip install faster-whisper` gives exact caption times (else estimated).
story.json: voices, lines (who, gap or at, phrases [[text, pause after]]), end or tail, moods [[line, mood]],
sfx (at/from/to = [line, phrase, seconds]). All music and sounds are made here."""
import json, os, re, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); TTS = os.path.join(os.path.dirname(HERE), "tts")
sys.path.insert(0, TTS)
import perform
from kokoro_onnx import Kokoro
try:
    from faster_whisper import WhisperModel
    WH = WhisperModel("base.en", device="cpu", compute_type="int8")
except Exception as e:
    WH = None; print("caption times are estimated:", e)

proj = sys.argv[1]; story = json.load(open(os.path.join(proj, "story.json")))
SR, FPS = 24000, 30
k = Kokoro(f"{TTS}/kokoro-v1.0.onnx", f"{TTS}/voices-v1.0.bin")
norm = lambda w: re.sub(r"[^a-z']", "", w.lower())


def word_times(s, text):
    ws = text.split(); w = np.array([len(x.strip(".,?!")) + 1.5 for x in ws]); est = np.concatenate([[0], np.cumsum(w / w.sum())])[:-1] * len(s) / SR
    if WH is None or len(ws) < 3: return est
    a = np.interp(np.arange(0, len(s), 1.5), np.arange(len(s)), s).astype(np.float32)
    got = [x for g in WH.transcribe(np.pad(a, (4800, 8000)), word_timestamps=True, language="en")[0] for x in g.words]
    if [norm(x.word) for x in got] != [norm(x) for x in ws]: return est
    t = np.array([max(0, x.start - .3) for x in got]); t[0] = 0
    return np.maximum.accumulate(t)


def eleven(spec, text, speed, tone=None):
    """ElevenLabs voice, uses plan credits: "eleven:<voice id>[:<model>]" in story.json. With eleven_v4, speed is ignored and tone
    ("gently", from the voice entry's third value or the phrase's) directs the reading. Cached in <project>/voice_cache, so each line is paid for once."""
    import hashlib, subprocess, urllib.request
    vid, _, model = spec.partition(":"); d = os.path.join(proj, "voice_cache"); os.makedirs(d, exist_ok=True)
    if model: said, st = (f"[{tone}] " if tone else "") + text, {"stability": .5}
    else: model, said, st = "eleven_multilingual_v2", text, {"stability": .5, "similarity_boost": .8, "style": .15, "speed": speed}
    f = os.path.join(d, hashlib.sha1(f"{vid}|{model}|{said}|{speed}".encode()).hexdigest()[:16] + ".mp3")
    if not os.path.exists(f):
        rq = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128", json.dumps({"text": said, "model_id": model, "voice_settings": st}).encode(), {"Content-Type": "application/json", "xi-api-key": "set-by-proxy"})
        data = urllib.request.urlopen(rq, timeout=90).read(); open(f, "wb").write(data)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def clone(ref, texts):
    """Copy of a recorded voice ("clone:<file in the project>" in story.json): free and local, see clone.py (venv /tmp/cbv: pip install chatterbox-tts faster-whisper soundfile "setuptools<81")."""
    import hashlib, subprocess
    ref, d = os.path.join(proj, ref), os.path.join(proj, "voice_cache"); path = lambda x: os.path.join(d, hashlib.sha1(f"{ref}|{x}".encode()).hexdigest()[:16] + ".wav")
    todo = [x for x in texts if not os.path.exists(path(x))]
    for i in range(len(texts) - 1):  # one-word phrases are said together with the next phrase
        x, y = texts[i:i + 2]
        if x in todo and len(x.split()) == 1: todo = [f"{x}|{y}" if z == x else z for z in todo if z != y]
    if todo: subprocess.run([os.environ.get("CBPY", "/tmp/cbv/bin/python"), os.path.join(HERE, "clone.py"), ref, d, *todo], check=True)
    return {x: sf.read(path(x), dtype="float32")[0] for x in texts}


CLONED = {w: clone(v[0][6:], [p[0] for l in story["lines"] if l["who"] == w for p in l["phrases"]]) for w, v in story["voices"].items() if v[0].startswith("clone:")}
clips, out, t = [], [], 0.0
for ln in story["lines"]:
    t = ln.get("at", t + ln.get("gap", 0.4)); start = t; words, ph = [], []
    name, speed, *tone = story["voices"][ln["who"]]
    for text, pause, *own in ln["phrases"]:
        if ln["who"] in CLONED: s = CLONED[ln["who"]][text]
        elif name.startswith("eleven:"): s = eleven(name[7:], text, speed, *(own or tone))
        else: s, _ = k.create(text, voice=perform.get_voice(k, name), speed=speed, lang="en-gb" if name.startswith("b") else "en-us")
        s = perform._trim(s, SR); s = s / np.sqrt(np.mean(s[np.abs(s) > .02] ** 2)) * .13; s = np.tanh(s * 1.2) / 1.2
        f = np.linspace(0, 1, 120); s[:120] *= f; s[-120:] *= f[::-1]
        clips.append((t, s)); ph.append(round(t, 3)); words += [[x, round(t + float(o), 3)] for x, o in zip(text.split(), word_times(s, text))]
        t += len(s) / SR + pause
    t -= ln["phrases"][-1][1]
    out.append({"who": ln["who"], "start": round(start, 3), "end": round(t, 3), "phrases": ph, "words": words, "verse": bool(ln.get("verse"))})
END = story.get("end") or round((out[-1]["end"] + story["tail"]) * FPS) / FPS
N = int(END * SR); voice = np.zeros(N)
for a, s in clips: i = int(a * SR); voice[i:i + len(s)] += s
F = int(round(END * FPS)); hop = SR // FPS
env = np.array([np.sqrt(np.mean(voice[i * hop:(i + 1) * hop] ** 2)) for i in range(F)])
env = np.clip(env / np.percentile(env[env > .01], 90), 0, 1) ** .8
json.dump({"end": END, "place": story.get("place"), "lines": out, "mouth": [round(float(x), 3) for x in env]}, open(os.path.join(proj, "data.json"), "w"))

# ---- soundtrack ----
rng = np.random.default_rng(4); T = np.arange(N) / SR; bus = np.zeros((2, N)); fx = np.zeros((2, N))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def at(r): return END if r == "end" else out[r[0]]["phrases"][r[1]] + r[2]
def put(dst, a, s, g, pan=0.0):
    i = int(max(0, a) * SR); s = s[:max(0, N - i)]; dst[0, i:i + len(s)] += s * g * (1 - max(0, pan)); dst[1, i:i + len(s)] += s * g * (1 + min(0, pan))
def tt(d): return np.arange(int(d * SR)) / SR
def smooth(x, n): return np.convolve(x, np.ones(n) / n, "same")
def pad(m, d):
    q = tt(d); e = np.clip(q / 1.3, 0, 1) * np.clip((d - q) / 1.5, 0, 1)
    return e * sum(np.sin(2 * np.pi * hz(m) * r * q) * g for r, g in ((.998, .5), (1.002, .5), (2, .16), (3, .04)))
def pluck(m, d=2.6): q = tt(d); return np.sin(2 * np.pi * hz(m) * q + .5 * np.sin(4 * np.pi * hz(m) * q) * np.exp(-q * 5)) * np.exp(-q * 1.9) * np.clip(q / .008, 0, 1)
SETS = {"warm": ([[45, 57, 60, 64], [41, 57, 60, 65], [48, 55, 60, 64], [43, 55, 59, 62]], .034, .05, 0),
        "desert": ([[38, 50, 57, 62], [41, 53, 57, 60], [36, 48, 55, 60], [38, 50, 57, 65]], .036, .035, 0),
        "verse": ([[41, 53, 60, 65, 69], [43, 55, 62, 67, 71], [48, 55, 64, 67, 72], [48, 55, 64, 67, 76]], .042, .06, 12),
        "night": ([[48, 55, 60, 64], [41, 53, 60, 65], [45, 52, 60, 64], [43, 55, 59, 62]], .030, .06, 12)}
moods = [(max(0, out[l]["start"] - .5) if l else 0, m) for l, m in story.get("moods", [[0, "warm"]])] + [(END, None)]
for (a, m), (b, _) in zip(moods, moods[1:]):
    chords, gp, gm, up = SETS[m]; c, j = a, 0; step = max(2.4, (b - a) / max(1, round((b - a) / 4.6)))
    while c < b - .5:
        ch = chords[j % len(chords)]
        for n in ch: put(bus, c - .5, pad(n, step + 1.6), gp)
        for i, n in enumerate([1, 2, 3, 2]): put(bus, c + i * step / 4, pluck(ch[n] + 12 + (up if i % 2 else 0) * .0), gm * (.8 if i else 1), .35 * (-1) ** i)
        c += step; j += 1
for s in story.get("sfx", []):
    ty = s["type"]
    if "from" in s:
        a, b = at(s["from"]), at(s["to"]); d = b - a; q = tt(d); e = np.clip(q / .6, 0, 1) * np.clip((d - q) / .6, 0, 1); n = rng.normal(size=len(q))
        if ty == "wind": put(fx, a, (smooth(n, 50) - smooth(n, 500)) * e * (.6 + .4 * np.sin(q * 1.3)), .22)
        if ty == "crickets": put(fx, a, np.sin(2 * np.pi * 4300 * q) * (np.sin(2 * np.pi * 27 * q) > 0) * (np.sin(2 * np.pi * .9 * q) > .1) * e, .006, .4); put(fx, a, np.sin(2 * np.pi * 3700 * q) * (np.sin(2 * np.pi * 23 * q) > 0) * (np.sin(2 * np.pi * .63 * q + 2) > .3) * e, .005, -.5)
        if ty == "fire":
            c = np.zeros(len(q))
            for i in rng.integers(0, max(1, len(q) - 400), int(d * 9)): c[i:i + 300] += rng.normal(size=300) * np.exp(-np.arange(300) / 45) * rng.uniform(.2, 1)
            put(fx, a, (c * .05 + smooth(n, 90) * .10) * e, 1)
        continue
    a = at(s["at"])
    if ty == "shimmer":
        for i, m in enumerate((76, 79, 83, 86, 91)): put(fx, a + i * .11, pluck(m, 3), .035, .5 * (-1) ** i)
    if ty == "bell":
        for i, m in enumerate((72, 76, 79, 84)): put(fx, a + i * .16, pluck(m, 3), .06)
    if ty == "page": q = tt(.55); n = rng.normal(size=len(q)); put(fx, a, (n - smooth(n, 6)) * np.sin(np.pi * q / .55) ** 2 * (.5 + .5 * np.sin(q * 60)), .045)
    if ty == "tap": q = tt(.2); put(fx, a, np.sin(2 * np.pi * 150 * q) * np.exp(-q * 40) + .3 * rng.normal(size=len(q)) * np.exp(-q * 160), .22)
    if ty == "click": q = tt(.06); put(fx, a, rng.normal(size=len(q)) * np.exp(-q * 300), .12)
talk = smooth(np.abs(voice), 7200); duck = 1 - .5 * np.clip(talk / .035, 0, 1); fade = np.clip(T / .4, 0, 1) * np.clip((END - T) / 1.4, 0, 1)
mix = (voice * 1.5 + (bus * duck * .8 + fx) * fade).T; mix *= .89 / np.abs(mix).max()
sf.write(os.path.join(proj, "audio.wav"), mix, SR)
for i, l in enumerate(out): print(i, l["who"], l["start"], l["end"], l["phrases"], " ".join(w[0] for w in l["words"]))
print("end", END)
