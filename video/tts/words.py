#!/usr/bin/env python3
"""Word-level timestamps for a project's voiceover (faster-whisper, free, local).
Usage: /tmp/cbv/bin/python tts/words.py projects/<name>   -> writes <name>/words.json  (times in voiceover seconds, no intro offset)"""
import sys, json, os
from faster_whisper import WhisperModel
proj = sys.argv[1]
m = WhisperModel("base.en", device="cpu", compute_type="int8")
import subprocess, numpy as np
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(proj, "voiceover.mp3"), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
audio = np.frombuffer(raw, np.float32)
segs, _ = m.transcribe(audio, word_timestamps=True, language="en", beam_size=5)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(os.path.join(proj, "words.json"), "w"), indent=0)
print(len(words), "words")
