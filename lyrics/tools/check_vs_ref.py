"""Cross-check an edit against its reference video's captions (read by ocr_captions.py).

usage: python3 tools/check_vs_ref.py <project_dir> [--offset S]
Needs <project_dir>/words.json (from auto_spec) and <project_dir>/captions.txt.frames.json (3 fps OCR of the
reference). --offset: reference time minus edit time (e.g. 9.2 when the edit's audio was trimmed by 9.2 s).

Reports, without printing any lyric text:
  * timing: for every word, when the reference first shows it vs. when the edit shows it (flags > 0.35 s apart)
  * spelling: edit words whose closest reference word differs (index, similarity) -> render the list as an image
Writes <project_dir>/check.json with the details.
"""
import sys, json, re, difflib, argparse

ap = argparse.ArgumentParser()
ap.add_argument("proj")
ap.add_argument("--offset", type=float, default=0.0)
ap.add_argument("--fps", type=float, default=3.0)
a = ap.parse_args()
P = a.proj
words = [x for l in json.load(open(f"{P}/words.json")) for x in l]
frames = json.load(open(f"{P}/captions.txt.frames.json"))
key = lambda w: re.sub(r"[^\w']", "", w.lower()).replace("’", "'")

# reference vocabulary (all OCR tokens, with counts) for spelling checks
vocab = {}
for f in frames:
    for w in f.split():
        k = key(w)
        if k:
            vocab[k] = vocab.get(k, 0) + 1

# first appearance: for each word in order, the first frame (not before the previous word's) that shows it
ft = [(fi / a.fps - a.offset, [key(w) for w in f.split() if key(w)]) for fi, f in enumerate(frames)]
first, tprev = {}, -99.0
for j, x in enumerate(words):
    k = key(x["w"])
    for t, toks in ft:
        if t < tprev - 1e-6 or not toks:
            continue
        if t > tprev + 8 and tprev > -99:
            break
        if any(difflib.SequenceMatcher(None, k, y).ratio() >= 0.75 for y in toks):
            first[j] = t
            tprev = t
            break
# caption-line styles show a whole line at once: only the first word of each line is a timing check there
ls = [i for i, x in enumerate(words) if x.get("ls")]
if ls:
    first = {i: t for i, t in first.items() if i in ls}
timing = []
for i, x in enumerate(words):
    if i in first:
        d = round(x["t"] - first[i], 2)
        timing.append(dict(i=i, edit=x["t"], ref=round(first[i], 2), diff=d, flag=abs(d) > 0.35))

spell = []
for i, x in enumerate(words):
    k = key(x["w"])
    if not k or k in vocab:
        continue
    best = max(vocab, key=lambda v: difflib.SequenceMatcher(None, k, v).ratio() + 0.001 * vocab[v])
    spell.append(dict(i=i, edit=x["w"], ref=best, sim=round(difflib.SequenceMatcher(None, k, best).ratio(), 2)))

json.dump(dict(timing=timing, spelling=spell), open(f"{P}/check.json", "w"), indent=1, ensure_ascii=False)
flags = [t for t in timing if t["flag"]]
print(f"{P}: {len(words)} words, {len(first)} seen in reference, {len(flags)} timing flags, "
      f"{len(spell)} spelling candidates")
print("timing flags (index, edit, ref, diff):", [(t["i"], t["edit"], t["ref"], t["diff"]) for t in flags])
print("spelling (index, similarity):", [(s["i"], s["sim"]) for s in spell])
