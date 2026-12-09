"""TaleBros #16 "The Ancient Computer Hidden Underwater" (Antikythera, 1901): narrator only (Kokoro am_fenrir, high-energy style).
Writes vo/<id>.wav and vo/durations.json."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N = "am_fenrir"
R, T_, J = "am_michael", "bm_george", "am_puck"
# punctuation here is for delivery only (captions keep the exact script wording). Bro lines are short reactions, no facts.
LINES = {
    "h":  (N, 1.08, "Divers discovered a machine from ancient Greece... that looked like something from the future!"),
    "n1": (N, 1.06, "In 1901, divers exploring an ancient shipwreck near a Greek island found something extraordinary!"),
    "j1": (J, 1.00, "Guys... why is it so dark down here?"),
    "t1": (T_, 1.00, "Because we're underwater, Jax."),
    "j2": (J, 1.05, "Right. Obviously."),
    "r1": (R, 1.00, "Keep moving. There's something down here."),
    "n2": (N, 1.06, "Among the wreckage was a corroded object... covered in strange gears."),
    "j3": (J, 1.00, "Is that... a clock?"),
    "t2": (T_, 1.00, "It's way too old to be a clock."),
    "r2": (R, 1.00, "Bag it. We're taking it up."),
    "n3": (N, 1.04, "Scientists eventually discovered that it was an ancient mechanism, used to calculate astronomical cycles!"),
    "t3": (T_, 1.00, "These gears... they're all connected."),
    "j4": (J, 1.00, "Connected to what?"),
    "r3": (R, 1.00, "Only one way to find out."),
    "n4": (N, 1.04, "It could help predict celestial events... including eclipses!"),
    "j5": (J, 1.00, "Okay. That is actually insane."),
    "t4": (T_, 1.00, "Whoever built this was a genius."),
    "r4": (R, 1.00, "Told you. Something was down there."),
    "n5": (N, 0.98, "It became known as the Antikythera Mechanism... one of the most extraordinary machines ever discovered from the ancient world."),
    "j6": (J, 1.00, "So... can it predict lunch?"),
    "t5": (T_, 1.00, "No, Jax."),
}
PREFIX_N4 = "It could help predict celestial events... including"      # length = onset of "eclipses"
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
p4, sr4 = k.create(PREFIX_N4, voice=N, speed=1.04, lang="en-us")
idx = np.where(np.abs(p4) > 0.01)[0]
dur["n4_onset"] = round((idx[-1] - idx[0]) / sr4, 3)
print("n4 'eclipses' onset ~", dur["n4_onset"])
json.dump(dur, open(os.path.join(HERE, "vo", "durations.json"), "w"), indent=1)
print("total", round(sum(dur.values()), 2))
