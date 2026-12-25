"""The user's own voice (Chatterbox Turbo, free, local, English only), used by speak.py when the voice is "me".

Needs a separate environment (Chatterbox pins its own versions), outside the repository:
  uv venv /tmp/cb && uv pip install -p /tmp/cb/bin/python setuptools soundfile faster-whisper \\
      "chatterbox-tts @ git+https://github.com/resemble-ai/chatterbox"
The reference recording is personal and this repository is public: tts/my_voice.wav is gitignored, never commit it.
Get it from the user's Google Drive ("New recording 39.m4a", via the Drive connector), then:
  ffmpeg -i <download> -ac 1 -ar 24000 tts/my_voice.wav
  /tmp/cb/bin/python tts/speak.py projects/<name> me 1.0

Chatterbox sometimes drops, repeats or adds words, so every phrase is transcribed and retried until the words match.
"""
import difflib, os, re, subprocess
import numpy as np
import torch
from chatterbox.tts_turbo import ChatterboxTurboTTS
from faster_whisper import WhisperModel

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "my_voice.wav")
TRIES = 4


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


class Me:
    def __init__(self):
        if not os.path.exists(REF):
            raise SystemExit("tts/my_voice.wav is missing: see the top of tts/me.py")
        self.tts = ChatterboxTurboTTS.from_pretrained(device="cpu")
        self.tts.prepare_conditionals(REF, norm_loudness=False)   # True crashes on a dtype mismatch
        self.ear = WhisperModel("base.en", device="cpu", compute_type="int8")

    def _heard(self, s, sr):
        x = np.interp(np.arange(0, len(s), sr / 16000), np.arange(len(s)), s).astype(np.float32)
        pad = np.zeros(4800, np.float32)
        return " ".join(q.text for q in self.ear.transcribe(np.concatenate([pad, x, pad]), beam_size=5)[0]).strip()

    def create(self, text, voice=None, speed=1.0, lang="en-us"):
        """Same call as Kokoro.create: returns (float32 samples, sample rate)."""
        sr, best = self.tts.sr, (-1, None, "")
        for i in range(TRIES):
            torch.manual_seed(7 + i)
            s = self.tts.generate(text, norm_loudness=False).squeeze().cpu().numpy().astype(np.float32)
            heard = self._heard(s, sr)
            score = difflib.SequenceMatcher(None, _norm(text), _norm(heard)).ratio()
            if score > best[0]:
                best = (score, s, heard)
            if score > .97:
                break
        score, s, heard = best
        if score < .9:   # numbers written as words also land here ("sixty-five" heard as "65"): read the line and judge
            print(f"  CHECK BY EAR ({score:.2f}): {text!r} was heard as {heard!r}")
        if abs(speed - 1) > .01:
            p = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af",
                                f"atempo={min(2, max(.5, speed)):.4f}", "-f", "f32le", "-"], input=s.tobytes(), capture_output=True, check=True)
            s = np.frombuffer(p.stdout, np.float32).copy()
        return s, sr
