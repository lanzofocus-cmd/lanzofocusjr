"""TaleBros #7 "The ice that got colder": record every voice line with free local Kokoro voices.
Writes vo/<id>.wav (24 kHz mono, trimmed) and vo/durations.json.
Narrator = af_heart; Rex = am_michael, Theo = bm_george, Jax = am_puck."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
LINES = {
    "n1":    ("af_heart",   0.98, "Theo added salt to ice... and made the mixture even colder."),
    "rex1":  ("am_michael", 1.05, "Just use ice."),
    "jax0":  ("am_puck",    1.08, "Needs salt!"),
    "theo1": ("bm_george",  1.08, "Wait. That's actually..."),
    "jax1":  ("am_puck",    1.05, "I made the ice disappear!"),
    "rex2":  ("am_michael", 1.08, "You ruined the ice!"),
    "theo2": ("bm_george",  1.05, "Salt lowers water's freezing point."),
    "theo3": ("bm_george",  1.08, "The ice melts, but the mixture can become colder."),
    "jax2":  ("am_puck",    1.0,  "Science!"),
    "n2":    ("af_heart",   0.98, "He understood the science. Not the bottle."),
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
