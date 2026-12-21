#!/usr/bin/env python3
"""Expressive voiceover with Chatterbox. Usage: LF_VERTICAL=1 python3 tts/speak_cb.py projects/<name> [exaggeration]
Needs the venv /tmp/cbv (pip install chatterbox-tts soundfile). Writes voiceover.mp3 + timings.json like speak.py."""
import importlib.util, json, os, subprocess, sys
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import master
proj = sys.argv[1]; exa = float(sys.argv[2]) if len(sys.argv) > 2 else 0.65
spec = importlib.util.spec_from_file_location("scenes", os.path.join(proj, "scenes.py")); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
lines = getattr(mod, "SPOKEN", mod.LINES); INTRO = getattr(mod, "INTRO", 3.0); SILENT = getattr(mod, "SILENT_SECONDS", 3.2)
SENT_GAP = float(os.environ.get('CBGAP', 0.34))
work = "/tmp/cb_" + os.path.basename(proj.rstrip("/")); os.makedirs(work, exist_ok=True)
json.dump({"lines": lines, "exaggeration": exa, "cfg": float(os.environ.get("CBCFG", 0.2)), "prompt": os.environ.get("CBPROMPT") or None}, open(work + "/spec.json", "w"))
if not os.path.exists(work + "/meta.json"):
    subprocess.run([os.environ.get("CBPY", "/tmp/cbv/bin/python"), os.path.join(HERE, "cb_synth.py"), work + "/spec.json", work], check=True)
sr = json.load(open(work + "/meta.json"))["sr"]
audio, segs, t = [], [], 0.0
for i, line in enumerate(lines):
    if not line.strip():
        s = np.zeros(int(SILENT * sr), dtype=np.float32)
    else:
        parts = []
        for j in range(json.load(open(f"{work}/n_{i}.json"))):
            x, _ = sf.read(f"{work}/line_{i}_{j}.wav", dtype="float32"); x = x.mean(1) if x.ndim > 1 else x
            idx = np.where(np.abs(x) > 0.01)[0]
            if len(idx): x = x[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
            if parts: parts.append(np.zeros(int(SENT_GAP * sr), dtype=np.float32))
            parts.append(x)
        s = np.concatenate(parts)
        tempo = float(os.environ.get('CBTEMPO', 1.0))
        if tempo != 1.0:
            sf.write('/tmp/_t.wav', s, sr); subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/_t.wav','-filter:a',f'atempo={tempo}','/tmp/_t2.wav'], check=True); s, _ = sf.read('/tmp/_t2.wav', dtype='float32')
    segs.append([round(INTRO + t, 3), round(INTRO + t + len(s) / sr, 3)]); audio.append(s); t += len(s) / sr
    if i + 1 < len(lines):
        gap = getattr(mod, "PAUSES", {}).get(i, 0.75 if line.rstrip().endswith(("…", "...")) else 0.5)
        audio.append(np.zeros(int(gap * sr), dtype=np.float32)); t += gap
wav = os.path.join(proj, "voiceover.wav"); sf.write(wav, np.concatenate(audio), sr)
master.master(wav, os.path.join(proj, "voiceover.mp3")); os.remove(wav)
json.dump({"intro": INTRO, "segments": segs, "end": round(INTRO + t + 2.8, 2)}, open(os.path.join(proj, "timings.json"), "w"), indent=1)
for l, sg in zip(lines, segs): print(f"{sg[0]:6.2f}-{sg[1]:6.2f}  {l}")
