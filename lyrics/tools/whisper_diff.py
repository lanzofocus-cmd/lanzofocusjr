"""Spot words the edit is missing or has wrong: Whisper (large-v3) on vocals.wav vs words.json.

usage: python3 tools/whisper_diff.py <project_dir>
Prints only index ranges and times (no lyrics) of the places where Whisper hears words the
edit does not have, or vice versa, so they can be checked against the audio and published lyrics.
"""
import sys, os, json, re, difflib
from faster_whisper import WhisperModel

P = sys.argv[1]
w = json.load(open(os.path.join(P, "words.json")))
L = w if isinstance(w[0], dict) else w[0]
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("in'", "ing"))
ed = [norm(x["w"]) for x in L]
import librosa
audio, _ = librosa.load(os.path.join(P, "vocals.wav"), sr=16000)
m = WhisperModel("large-v3", compute_type="int8")
segs, _ = m.transcribe(audio, word_timestamps=True, language=sys.argv[2] if len(sys.argv) > 2 else None)
wh = [(norm(x.word), x.start) for s in segs for x in s.words]
sm = difflib.SequenceMatcher(None, ed, [a for a, _ in wh], autojunk=False)
out = []
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        continue
    # ignore splits/joins (on to / onto) and tiny filler differences
    if "".join(ed[i1:i2]) == "".join(a for a, _ in wh[j1:j2]):
        continue
    t = L[i1]["t"] if i1 < len(L) else L[-1]["t"]
    out.append(dict(op=op, edit_idx=[i1, i2], whisper_n=j2 - j1, t=round(t, 2)))
for o in out:
    print(o)
json.dump(out, open(os.path.join(P, "whisper_diff.json"), "w"))
print(len(out), "spots to listen to")
