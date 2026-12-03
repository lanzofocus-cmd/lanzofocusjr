"""TaleBros "The Ocean That Disappeared": record every voice line with free local Kokoro voices.
Writes vo/<id>.wav (24 kHz mono, trimmed) and vo/durations.json.
Narrator = am_onyx (deep, cinematic); Rex = am_michael, Theo = bm_george, Jax = am_puck."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N = "am_onyx"
LINES = {
    "n1":    (N,            0.92, "One morning, the ocean disappeared... and everyone thought it was a miracle."),
    "rex1":  ("am_michael", 1.08, "LOOK! WE CAN WALK ON THE OCEAN!"),
    "theo1": ("bm_george",  0.95, "Wait. This isn't normal."),
    "n2":    (N,            0.97, "Theo remembered something he'd learned: when the sea suddenly pulls far away from shore, it can be a natural warning sign."),
    "theo2": ("bm_george",  1.08, "GUYS! WE NEED TO GET TO HIGH GROUND!"),
    "n3":    (N,            0.92, "Because the ocean hadn't disappeared."),
    "n4":    (N,            0.85, "It was coming back."),
    "jax1":  ("am_puck",    1.0,  "I'm never going to the beach again."),
    "rex2":  ("am_michael", 1.0,  "You said that last time."),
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
