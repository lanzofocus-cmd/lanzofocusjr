"""Free local copy of a recorded voice (Chatterbox). Called by voice.py: /tmp/cbv/bin/python clone.py reference.wav cache_dir "phrase" ...
Makes several takes of each phrase, keeps the one with the right words that sounds most like the recording."""
import hashlib, os, re, sys
import numpy as np, librosa, perth, soundfile as sf, torch
class _W:
    def apply_watermark(self, w, sample_rate=None): return w
if perth.PerthImplicitWatermarker is None: perth.PerthImplicitWatermarker = _W
from chatterbox.tts import ChatterboxTTS
from faster_whisper import WhisperModel
ref, out, phrases = sys.argv[1], sys.argv[2], sys.argv[3:]; TAKES = int(os.environ.get("TAKES", 3))
os.makedirs(out, exist_ok=True); m = ChatterboxTTS.from_pretrained(device="cpu"); wh = WhisperModel("base.en", device="cpu", compute_type="int8")
emb = lambda x: (lambda e: e / np.linalg.norm(e))(m.ve.embeds_from_wavs([x], sample_rate=16000, as_spk=True))
R = emb(librosa.load(ref, sr=16000)[0]); norm = lambda s: re.sub(r"[^a-z ]", "", s.lower()).split()
m.prepare_conditionals(ref, exaggeration=.55)
save = lambda text, w: sf.write(os.path.join(out, hashlib.sha1(f"{ref}|{text}".encode()).hexdigest()[:16] + ".wav"), w, m.sr)
for item in phrases:
    # "Jesus...|why am I tired?": a one-word phrase is garbled on its own, so it is said with the next one and cut at the pause
    parts = item.split("|"); text = " ".join(parts); best = None; n0 = len(parts[0].split())
    for k in range(TAKES):
        torch.manual_seed(11 + k); w = m.generate(text, exaggeration=.55, cfg_weight=.4, temperature=.7).squeeze().numpy()
        a = librosa.resample(w, orig_sr=m.sr, target_sr=16000)
        ws = [x for s in wh.transcribe(np.pad(a, (4800, 8000)), language="en", word_timestamps=True)[0] for x in s.words]; heard = "".join(x.word for x in ws)
        ok = norm(heard) == norm(text); score = float(emb(a) @ R) + ok; cut = None
        if len(parts) > 1 and ok:
            on = np.argmax(np.abs(w) > .06 * np.abs(w).max()) / m.sr; lo = max(on + .15, ws[n0 - 1].end - .4); hi = max(lo + .1, ws[n0].start - .3 + .2); h = m.sr // 50
            q = np.arange(int(lo * m.sr), int(hi * m.sr), h // 4); cut = int(q[np.argmin([np.mean(w[i:i + h] ** 2) for i in q])]) + h // 2
        print(f"{text!r} take {k}: {len(w) / m.sr:.2f}s like {score - ok:.2f} cut {cut and round(cut / m.sr, 2)} heard {heard!r}", flush=True)
        if best is None or score > best[0]: best = (score, w, cut)
    if best[0] < 1: sys.exit(f"no take said the right words: {text!r}")
    if len(parts) > 1: save(parts[0], best[1][:best[2]]); save(parts[1], best[1][best[2]:])
    else: save(text, best[1])
