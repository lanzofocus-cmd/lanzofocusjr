"""Chatterbox (free, local, expressive) synthesis. Run with the venv python: python cb_synth.py spec.json out_dir
spec.json = {"lines": [...], "exaggeration": 0.7, "cfg": 0.4}. Writes out_dir/line_<i>.wav"""
import json, sys, os
import perth
class _W:
    def apply_watermark(self, w, sample_rate=None): return w
perth.PerthImplicitWatermarker = _W
import torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS
spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
m = ChatterboxTTS.from_pretrained(device="cpu")
for i, line in enumerate(spec["lines"]):
    if not line.strip():
        continue
    torch.manual_seed(7 + i)
    import re
    sents = [x for x in re.split(r"(?<=[.?!])\s+", line.replace("**", "").strip()) if x]
    for j, sn in enumerate(sents):
        torch.manual_seed(7 + i * 31 + j)
        w = m.generate(sn, audio_prompt_path=spec.get('prompt'), exaggeration=spec.get("exaggeration", 0.65), cfg_weight=spec.get("cfg", 0.2), temperature=spec.get("temp", 0.8))
        ta.save(os.path.join(out, f"line_{i}_{j}.wav"), w, m.sr)
    json.dump(len(sents), open(os.path.join(out, f"n_{i}.json"), "w"))
    print("line", i, len(sents), flush=True)
json.dump({"sr": m.sr}, open(os.path.join(out, "meta.json"), "w"))
