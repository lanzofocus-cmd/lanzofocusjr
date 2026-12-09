"""TaleBros #15 "The Explosion That Flattened a Forest" (Tunguska, Siberia, 1908): narrator only (Kokoro am_onyx).
Writes vo/<id>.wav and vo/durations.json."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N = "am_fenrir"
# punctuation here is for delivery only (captions keep the exact script wording)
LINES = {
    "h":  (N, 1.10, "Something exploded in the sky... and flattened an entire forest, without leaving a crater!"),
    "n1": (N, 1.08, "In 1908, a massive explosion shook a remote part of Siberia!"),
    "n2": (N, 1.10, "The blast knocked down millions of trees... across an enormous area!"),
    "n3": (N, 1.06, "But when scientists eventually investigated, they couldn't find a typical impact crater!"),
    "n4": (N, 1.06, "The leading explanation? A space rock exploded in the atmosphere... before reaching the ground!"),
    "n5": (N, 0.98, "The explosion became known as... the Tunguska event."),
}
PREFIX_N4 = "The leading explanation? A space rock"      # length of this = onset of "exploded"
k = Kokoro(os.path.join(TTS, "kokoro-v1.0.onnx"), os.path.join(TTS, "voices-v1.0.bin"))
os.makedirs(os.path.join(HERE, "vo"), exist_ok=True)
dur = {}
for key, (voice, speed, text) in LINES.items():
    s, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
    idx = np.where(np.abs(s) > 0.01)[0]
    s = s[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.06 * sr)]
    path = os.path.join(HERE, "vo", key + ".wav")
    sf.write(path, s, sr)
    tmp = path + ".fx.wav"
    os.system(f'ffmpeg -y -loglevel error -i "{path}" -af "highpass=f=70,acompressor=threshold=-22dB:ratio=3.5:attack=4:release=90:makeup=4,'
              f'equalizer=f=140:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1:g=3.5,alimiter=limit=0.95" "{tmp}"')
    s, sr = sf.read(tmp)
    os.replace(tmp, path)
    dur[key] = round(len(s) / sr, 3)
    print(f"{key:4s} {dur[key]:5.2f}s  {text}")
p4, sr4 = k.create(PREFIX_N4, voice=N, speed=1.06, lang="en-us")
idx = np.where(np.abs(p4) > 0.01)[0]
dur["n4_exploded"] = round((idx[-1] - idx[0]) / sr4, 3)
print("n4 'exploded' onset ~", dur["n4_exploded"])
json.dump(dur, open(os.path.join(HERE, "vo", "durations.json"), "w"), indent=1)
print("total", round(sum(dur.values()), 2))
