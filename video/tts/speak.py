#!/usr/bin/env python3
"""Free local voiceover with Kokoro (open source, runs offline, no credits).

Usage: python3 tts/speak.py projects/<name> [voice] [speed] [natural]
  natural = phrase-by-phrase delivery (tts/perform.py) + narrator mastering (tts/master.py). The house voice is
  "af_alloy:0.65,af_heart:0.35" (blends are written name:weight,name:weight) at speed ~1.25-1.4 for Shorts.
  voice "me" = the user's own copied voice, English only: setup at the top of tts/me.py.
Voices each entry of LINES in <project>/scenes.py separately, joins them with pauses, and writes
<project>/voiceover.mp3 and <project>/timings.json (exact line timings, so make_timings.py is not needed).

Model files (download once, ~350 MB):
  curl -L -o tts/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
  curl -L -o tts/voices-v1.0.bin  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
  pip install kokoro-onnx soundfile
"""
import importlib.util, json, os, subprocess, sys
import numpy as np
import soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perform, master

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
proj = sys.argv[1]
voice = sys.argv[2] if len(sys.argv) > 2 else "af_heart"
speed = float(sys.argv[3]) if len(sys.argv) > 3 else 0.92
NATURAL = len(sys.argv) > 4 and sys.argv[4] == "natural"
INTRO = 3.0  # overridden by INTRO in scenes.py (vertical Shorts start the voice at 0)

spec = importlib.util.spec_from_file_location("scenes", os.path.join(proj, "scenes.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
lines = getattr(mod, "SPOKEN", mod.LINES)
INTRO = getattr(mod, "INTRO", INTRO)
SILENT = getattr(mod, "SILENT_SECONDS", 3.2)

if voice == "me":   # the user's own voice (tts/me.py)
    from me import Me
    k = Me()
else:
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(HERE, "kokoro-v1.0.onnx"), os.path.join(HERE, "voices-v1.0.bin"))
lang = "en-gb" if voice.startswith("b") else "en-us"
sr = 24000
audio, segs, t = [], [], 0.0
for i, line in enumerate(lines):
    line = line.replace("**", "")
    if not line.strip():  # silent scene (e.g. a closing card with no voiceover)
        s = np.zeros(int(SILENT * sr), dtype=np.float32)
        segs.append([round(INTRO + t, 3), round(INTRO + t + len(s) / sr, 3)])
        audio.append(s)
        t += len(s) / sr
        continue
    act = getattr(mod, "ACT", {}).get(i)   # optional directed delivery: [(text, speed x, pitch, gain, pause after)]
    if act:
        chunks = []
        for text, sx, pitch, gain, gap_after in act:
            s, sr = k.create(text, voice=perform.get_voice(k, voice), speed=speed * sx / (1 + pitch), lang=lang)
            s = perform._shift(perform._trim(s, sr), pitch)
            chunks += [(s * gain).astype(s.dtype), np.zeros(int(gap_after * sr), dtype=s.dtype)]
        s = np.concatenate(chunks)
        segs.append([round(INTRO + t, 3), round(INTRO + t + len(s) / sr, 3)])
        audio.append(s)
        t += len(s) / sr
        if i + 1 < len(lines):
            gap = getattr(mod, "PAUSES", {}).get(i, 0.5)
            audio.append(np.zeros(int(gap * sr), dtype=s.dtype))
            t += gap
        continue
    parts, rest = [], line   # optional MIDPAUSE = {line: [(text the pause follows, seconds)]}
    for mark, secs in getattr(mod, "MIDPAUSE", {}).get(i, []):
        head, _, rest = rest.partition(mark)
        parts.append((head + mark, secs))
    parts.append((rest.strip(), 0))
    chunks = []
    for text, secs in parts:
        if NATURAL:
            s, sr = perform.perform(k, text, voice, speed, lang)
        else:
            s, sr = k.create(text, voice=perform.get_voice(k, voice), speed=speed, lang=lang)
        # trim leading/trailing near-silence
        idx = np.where(np.abs(s) > 0.01)[0]
        if len(idx):
            s = s[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
        chunks += [s, np.zeros(int(secs * sr), dtype=s.dtype)]
    s = np.concatenate(chunks)
    segs.append([round(INTRO + t, 3), round(INTRO + t + len(s) / sr, 3)])
    audio.append(s)
    t += len(s) / sr
    if i + 1 < len(lines):
        trailing = line.rstrip().endswith(("…", "..."))
        gap = 0.75 if trailing else 0.5
        gap = getattr(mod, "PAUSES", {}).get(i, gap)  # optional per-line pause (seconds after line i)
        audio.append(np.zeros(int(gap * sr), dtype=s.dtype))
        t += gap
wav = os.path.join(proj, "voiceover.wav")
track = np.concatenate(audio)
if getattr(mod, "ACT", None):   # keep the loud/soft contrast: fixed gain, light compression, a limiter (no auto-levelling)
    track = track * (0.8 / max(1e-6, float(np.percentile(np.abs(track), 99.7))))
sf.write(wav, track, sr)
if getattr(mod, "ACT", None):
    chain = master.CHAIN.split(",loudnorm")[0].replace("ratio=2.6", "ratio=1.7").replace("makeup=3", "makeup=1.5")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-af", chain + ",alimiter=limit=0.9:level=false", "-b:a", "192k", os.path.join(proj, "voiceover.mp3")], check=True)
elif NATURAL:
    master.master(wav, os.path.join(proj, "voiceover.mp3"))
else:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-b:a", "160k", os.path.join(proj, "voiceover.mp3")], check=True)
os.remove(wav)
if voice == "me":   # the user asked for their voice a little louder: one fixed gain to -13 LUFS, then a limiter
    mp3 = os.path.join(proj, "voiceover.mp3"); tmp = os.path.join(proj, "voiceover.loud.mp3")
    log = subprocess.run(["ffmpeg", "-nostats", "-i", mp3, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    now = float([l.split()[1] for l in log.splitlines() if l.strip().startswith("I:")][-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", f"volume={-13 - now:.2f}dB,alimiter=limit=0.84:level=false",
                    "-b:a", "192k", tmp], check=True)
    os.replace(tmp, mp3)
json.dump({"intro": INTRO, "segments": segs, "end": round(INTRO + t + 2.8, 2)},
          open(os.path.join(proj, "timings.json"), "w"), indent=1)
for l, sg in zip(lines, segs):
    print(f"{sg[0]:6.2f}-{sg[1]:6.2f}  {l}")
