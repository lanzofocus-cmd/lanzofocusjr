"""TaleBros #10 "Why metal feels colder than wood": record every voice line with free local Kokoro voices.
Writes vo/<id>.wav (24 kHz mono, trimmed) and vo/durations.json.
Narrator = af_heart; Rex = am_michael, Theo = bm_george, Jax = am_puck."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
LINES = {
    "n1":    ("af_heart",   0.98, "Rex touched two objects... and accused one of being frozen."),
    "rex1":  ("am_michael", 0.95, "Normal."),
    "rex2":  ("am_michael", 1.08, "Why is this one so cold?!"),
    "jax1":  ("am_puck",    1.05, "The metal is cursed!"),
    "theo1": ("bm_george",  1.02, "They're the same temperature. Metal just transfers heat away from your skin much faster."),
    "jax2":  ("am_puck",    0.98, "There. Problem solved."),
    "n2":    ("af_heart",   0.98, "The railing didn't need it. Jax did."),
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
    print(f"{key:8s} {dur[key]:5.2f}s  {text}")
json.dump(dur, open(os.path.join(HERE, "vo", "durations.json"), "w"), indent=1)
