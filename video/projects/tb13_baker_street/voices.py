"""TaleBros #13 "The Bank Robbery Through a Tunnel" (Baker Street, London, 1971): narrator only (Kokoro am_onyx).
Writes vo/<id>.wav and vo/durations.json."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N = "am_onyx"
LINES = {
    "h":  (N, 1.00, "These criminals robbed a bank without ever entering through its front door."),
    "n1": (N, 1.00, "In London, a group of criminals had a plan that sounded straight out of a Sherlock Holmes story."),
    "n2": (N, 1.00, "They rented a nearby shop. And underneath it, they created a secret tunnel leading into a bank vault."),
    "n3": (N, 1.00, "By the time anyone realized what was happening, the gang had emptied hundreds of safe-deposit boxes."),
    "n4": (N, 0.97, "But someone had been listening to their conversations over a radio... and alerted the police."),
    "n5": (N, 0.95, "The robbery became one of Britain's most famous bank heists."),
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
