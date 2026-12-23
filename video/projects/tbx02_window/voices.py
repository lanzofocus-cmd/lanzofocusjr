"""TaleBros "The Tiny Hole in Your Airplane Window": narrator am_fenrir (high energy), bros + one grandma extra."""
import json, os
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(HERE, "..", "..", "tts")
N, R, T_, J, G = "am_fenrir", "am_michael", "bm_george", "am_puck", "bf_emma"
LINES = {
    "a1":  (N, 1.10, "Mid-flight, Jax found a hole in the airplane window."),
    "a2":  (N, 1.08, "His eyes went wide."),
    "j1":  (J, 1.10, "We're gonna get sucked out!"),
    "a3":  (N, 1.10, "The whole row panicked."),
    "r1":  (R, 1.08, "Everybody stay calm!"),
    "a4":  (N, 1.05, "But here's the crazy part."),
    "a5":  (N, 1.10, "Way up here, the air outside is so thin, that the cabin pushes on this one little window with hundreds of pounds of force."),
    "a6":  (N, 1.08, "And someone drilled that hole on purpose."),
    "j2":  (J, 1.06, "On PURPOSE?!"),
    "t1":  (T_, 1.04, "Wait. Look closer."),
    "a7":  (N, 1.08, "That window isn't one window. It's three."),
    "a8":  (N, 1.08, "An outer pane, a middle pane, and the thin plastic one you can actually touch."),
    "a9":  (N, 1.08, "The hole is in the middle one."),
    "a10": (N, 1.10, "It lets cabin air slip into the gap, so the whole push lands on the outer pane. The strongest one."),
    "r2":  (R, 1.0, "And if that one cracks?"),
    "a11": (N, 1.08, "Then the middle pane takes over!"),
    "j3":  (J, 1.10, "But it has a HOLE in it!"),
    "a12": (N, 1.08, "A tiny one. The air can only creep out, and the plane keeps pumping more in."),
    "a13": (N, 1.08, "It even helps stop your window from fogging up."),
    "a14": (N, 1.05, "So the most dangerous thing on that window..."),
    "a15": (N, 1.0, "was Jax's gum."),
    "g1":  (G, 0.98, "Not on MY window, young man."),
}
k = Kokoro(os.path.join(TTS, "kokoro-v1.0.onnx"), os.path.join(TTS, "voices-v1.0.bin"))
os.makedirs(os.path.join(HERE, "vo"), exist_ok=True)
dur = {}
for key, (voice, speed, text) in LINES.items():
    s, sr = k.create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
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
json.dump(dur, open(os.path.join(HERE, "vo", "durations.json"), "w"), indent=1)
print("total", round(sum(dur.values()), 2))
