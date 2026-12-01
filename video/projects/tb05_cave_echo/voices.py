"""TaleBros #5 "Why the cave answers back": record every voice line with free local Kokoro voices.
Writes vo/<id>.wav (24 kHz mono, trimmed) and vo/durations.json.
Narrator = af_heart; Rex = am_michael, Theo = bm_george, Jax = am_puck. Echo words (e_*) are recorded
separately and turned into cave echoes in film.py's mix."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
LINES = {
    "n1":    ("af_heart",   0.98, "Jax shouted into a cave... and the cave shouted back."),
    "jax1":  ("am_puck",    0.9,  "HELLO!"),
    "jax2":  ("am_puck",    1.0,  "Uh... who's copying me?"),
    "rex1":  ("am_michael", 1.0,  "WHO'S THERE?!"),
    "rex2":  ("am_michael", 1.1,  "Stop copying me!"),
    "rex3":  ("am_michael", 1.1,  "I said STOP!"),
    "theo1": ("bm_george",  1.08, "It's not another person."),
    "theo2": ("bm_george",  1.08, "Sound waves bounce off the walls, and come back to us."),
    "theo3": ("bm_george",  1.05, "That's called an echo."),
    "jax3":  ("am_puck",    0.92, "So... it copies everything?"),
    "jax4":  ("am_puck",    1.0,  "I am the smartest bro!"),
    "n2":    ("af_heart",   0.98, "The cave wasn't judging him. We were."),
    # echo words
    "e_hello": ("am_puck",    0.9, "Hello!"),
    "e_there": ("am_michael", 1.0, "there!"),
    "e_copy":  ("am_michael", 1.1, "copying me!"),
    "e_stop":  ("am_michael", 1.1, "stop!"),
    "e_smart": ("am_puck",    0.85, "Smart..."),
    "e_bro":   ("am_puck",    0.85, "bro..."),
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
