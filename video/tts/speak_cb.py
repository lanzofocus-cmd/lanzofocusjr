#!/usr/bin/env python3
"""Expressive voiceover with Chatterbox. Usage: LF_VERTICAL=1 python3 tts/speak_cb.py projects/<name> [exaggeration]
Needs the venv /tmp/cbv (pip install chatterbox-tts soundfile). Writes voiceover.mp3 + timings.json like speak.py."""
import importlib.util, json, os, subprocess, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import master
proj = sys.argv[1]; exa = float(sys.argv[2]) if len(sys.argv) > 2 else 0.7
spec = importlib.util.spec_from_file_location("scenes", os.path.join(proj, "scenes.py")); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
lines = getattr(mod, "SPOKEN", mod.LINES); INTRO = getattr(mod, "INTRO", 3.0); SILENT = getattr(mod, "SILENT_SECONDS", 3.2)
work = "/tmp/cb_" + os.path.basename(proj.rstrip("/")); os.makedirs(work, exist_ok=True)
json.dump({"lines": lines, "exaggeration": exa}, open(work + "/spec.json", "w"))
if not os.path.exists(work + "/meta.json"):
    subprocess.run([os.environ.get("CBPY", "/tmp/cbv/bin/python"), os.path.join(HERE, "cb_synth.py"), work + "/spec.json", work], check=True)
sr = json.load(open(work + "/meta.json"))["sr"]
audio, segs, t = [], [], 0.0
for i, line in enumerate(lines):
    if not line.strip():
        s = np.zeros(int(SILENT * sr), dtype=np.float32)
    else:
        s, _ = sf.read(f"{work}/line_{i}.wav", dtype="float32"); s = s.mean(1) if s.ndim > 1 else s
        idx = np.where(np.abs(s) > 0.01)[0]
        if len(idx): s = s[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.1 * sr)]
    segs.append([round(INTRO + t, 3), round(INTRO + t + len(s) / sr, 3)]); audio.append(s); t += len(s) / sr
    if i + 1 < len(lines):
        gap = getattr(mod, "PAUSES", {}).get(i, 0.75 if line.rstrip().endswith(("…", "...")) else 0.5)
        audio.append(np.zeros(int(gap * sr), dtype=np.float32)); t += gap
wav = os.path.join(proj, "voiceover.wav"); sf.write(wav, np.concatenate(audio), sr)
master.master(wav, os.path.join(proj, "voiceover.mp3")); os.remove(wav)
json.dump({"intro": INTRO, "segments": segs, "end": round(INTRO + t + 2.8, 2)}, open(os.path.join(proj, "timings.json"), "w"), indent=1)
for l, sg in zip(lines, segs): print(f"{sg[0]:6.2f}-{sg[1]:6.2f}  {l}")
