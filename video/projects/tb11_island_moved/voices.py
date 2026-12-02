"""TaleBros "The Island That Moved" (adventure): record every voice line with free local Kokoro voices.
Writes vo/<id>.wav (24 kHz mono, trimmed) and vo/durations.json.
Narrator = am_onyx (deep, cinematic, asked for by the user for this episode); Rex = am_michael,
Theo = bm_george, Jax = am_puck."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N = "am_onyx"
LINES = {
    "n1":    (N,            0.92, "Every morning, this island appeared in a different place. And nobody knew why."),
    "n2":    (N,            0.95, "So Rex, Theo, and Jax decided to find it... before it disappeared again."),
    "jax1":  ("am_puck",    1.05, "LAND! FINALLY!"),
    "n3":    (N,            0.95, "But when they arrived, they noticed something strange. The trees were moving... even though there was no wind."),
    "jax2":  ("am_puck",    0.98, "Guys... why is that tree looking at me?"),
    "n4":    (N,            0.95, "Theo discovered an ancient symbol carved into the ground. It wasn't a map. It was a countdown."),
    "theo1": ("bm_george",  1.0,  "We need to leave. Now."),
    "n5":    (N,            0.92, "Because the island wasn't moving across the ocean..."),
    "n6":    (N,            0.85, "It was alive."),
    "jax3":  ("am_puck",    1.08, "I'm NOT staying for breakfast!"),
    "n7":    (N,            0.92, "And suddenly, finding the island... wasn't their biggest problem."),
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
