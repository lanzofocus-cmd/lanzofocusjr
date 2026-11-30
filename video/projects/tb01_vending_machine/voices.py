"""Record every voice line of this TaleBros short with free local Kokoro voices.
Writes vo/<id>.wav (24 kHz mono, trimmed) and vo/durations.json.
Narrator = af_heart (channel rule); Rex = am_michael, Theo = bm_george, Jax = am_puck."""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
LINES = {
    "n1":    ("af_heart",   0.95, "Three bros found a vending machine that can give you anything."),
    "rex1":  ("am_michael", 1.0,  "Watch this."),
    "jax1":  ("am_puck",    1.1,  "We're rich!"),
    "theo1": ("bm_george",  1.0,  "Whatever you do... don't press that."),
    "jax2":  ("am_puck",    1.05, "Already did."),
    "theo2": ("bm_george",  1.0,  "Jax!"),
    "n2":    ("af_heart",   0.95, "They got unlimited money. Unfortunately... they also got unlimited problems."),
}
k = Kokoro(os.path.join(TTS, "kokoro-v1.0.onnx"), os.path.join(TTS, "voices-v1.0.bin"))
os.makedirs(os.path.join(HERE, "vo"), exist_ok=True)
dur = {}
for key, (voice, speed, text) in LINES.items():
    s, sr = k.create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
    idx = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.06 * sr)]
    sf.write(os.path.join(HERE, "vo", key + ".wav"), s, sr)
    dur[key] = round(len(s) / sr, 3)
    print(f"{key:6s} {dur[key]:5.2f}s  {text}")
json.dump(dur, open(os.path.join(HERE, "vo", "durations.json"), "w"), indent=1)
