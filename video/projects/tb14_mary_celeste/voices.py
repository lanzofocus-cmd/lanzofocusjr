"""TaleBros #14 "The Ship Without Its Crew" (Mary Celeste, Atlantic, 1872): narrator only (Kokoro am_onyx).
Writes vo/<id>.wav and vo/durations.json."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N = "am_onyx"
LINES = {
    "h":  (N, 1.00, "A ship was discovered sailing across the ocean... but every single person aboard had vanished."),
    "n1": (N, 1.00, "In 1872, another ship spotted a vessel drifting through the Atlantic. Its name was the Mary Celeste."),
    "n2": (N, 0.97, "When sailors boarded it, they found something terrifying. There was nobody there."),
    "n3": (N, 1.00, "Food and belongings remained aboard. But the captain, his family, and the crew were gone."),
    "n4": (N, 0.97, "The ship was still afloat. The lifeboat was missing. And nobody ever discovered exactly what happened."),
    "n5": (N, 0.95, "The Mary Celeste became one of the most famous ghost ships in history."),
}
k = Kokoro(os.path.join(TTS, "kokoro-v1.0.onnx"), os.path.join(TTS, "voices-v1.0.bin"))
os.makedirs(os.path.join(HERE, "vo"), exist_ok=True)
dur = {}
for key, (voice, speed, text) in LINES.items():
    s, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    idx = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.06 * sr)]
    sf.write(os.path.join(HERE, "vo", key + ".wav"), s, sr)
    dur[key] = round(len(s) / sr, 3)
    print(f"{key:4s} {dur[key]:5.2f}s  {text}")
json.dump(dur, open(os.path.join(HERE, "vo", "durations.json"), "w"), indent=1)
print("total", round(sum(dur.values()), 2))
