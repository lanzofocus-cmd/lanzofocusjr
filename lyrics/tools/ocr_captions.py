"""Read the lyric captions off a reference video (OCR) and rebuild the sung word order from them.

usage: python3 tools/ocr_captions.py <video.mp4> <out.txt>
Each frame's caption text (all caption boxes, top->bottom) is a window onto the lyric sequence; windows are merged
by their best word overlap with the tail of what is already built (growing captions, scrolling lyric players and
plain caption changes all work). Writes the merged words on one line to <out.txt> and the raw per-frame text to
<out>.frames.json. The text may hold a few words that are not sung inside the clip (lines shown before/after):
auto_spec --text-file trims those by alignment score.
"""
import sys, subprocess, re, tempfile, glob, json
from rapidocr_onnxruntime import RapidOCR

src, out = sys.argv[1], sys.argv[2]
SPLIT = "nosplit" not in sys.argv[3:]          # English: re-split words OCR ran together (wordninja)
CONF = float(next((a[5:] for a in sys.argv[3:] if a.startswith("conf=")), "0.85"))
JUNK = re.compile(r"tiktok|@|discover|creators|windows|media player|favorites|showcase|^file$|^view$|^play$|"
                  r"^help$|^go$|lyrics|^\W*$|^-?\d+[:.]\d+", re.I)
ocr = RapidOCR()
d = tempfile.mkdtemp()
subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=3,scale='min(iw,1600)':-2", f"{d}/f%04d.png"], check=True)
frames = []
for f in sorted(glob.glob(f"{d}/f*.png")):
    res, _ = ocr(f)
    items = [r for r in (res or []) if float(r[2]) > CONF and not JUNK.search(r[1])]
    # reading order: group boxes whose vertical centres are within half a box height, then left->right
    cy = lambda r: sum(p[1] for p in r[0]) / 4
    hh = lambda r: abs(r[0][3][1] - r[0][0][1]) or 10
    items.sort(key=cy)
    rows = []
    for r in items:
        if rows and abs(cy(r) - cy(rows[-1][-1])) < hh(r) / 2:
            rows[-1].append(r)
        else:
            rows.append([r])
    txt = " ".join(r[1] for row in rows for r in sorted(row, key=lambda r: r[0][0][0]))
    txt = re.sub(r"\s+", " ", txt).strip()
    if SPLIT:
        import wordninja
        out_w = []
        for w in txt.split():
            core = re.sub(r"[^A-Za-z']", "", w)
            parts = wordninja.split(core) if len(core) > 7 else [w]
            if len(parts) > 1 and "'" not in core:
                out_w += parts
            else:
                out_w.append(w)
        txt = " ".join(out_w)
    frames.append(txt)
json.dump(frames, open(out + ".frames.json", "w"), indent=0, ensure_ascii=False)


def key(w):
    return re.sub(r"[^\w]", "", w.lower())


def sim(a, b):
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    # cheap fuzzy: shared prefix / length (OCR slips are usually single letters)
    n = sum(1 for x, y in zip(a, b) if x == y)
    return n / max(len(a), len(b))


import difflib
seq = []          # merged words (original spelling)
for fr in frames:
    W = [w for w in fr.split() if key(w)]
    if not W:
        continue
    K = [key(w) for w in W]
    t0 = max(0, len(seq) - 60)
    S = [key(w) for w in seq[t0:]]
    sm = difflib.SequenceMatcher(None, S, K, autojunk=False)
    blocks = [m for m in sm.get_matching_blocks() if m.size]
    matched = sum(m.size for m in blocks)
    if not blocks or matched < max(2, 0.4 * min(len(K), 6)):
        seq += W                       # new caption text
        continue
    a, b, n = blocks[-1]
    if a + n >= len(S) - 2:            # window runs past the end of what we have: append the new tail
        seq += W[b + n:]
    # else: the window sits inside what we already have
open(out, "w").write(" ".join(seq) + "\n")
print(len(frames), "frames ->", len(seq), "words")

# second reading for growing / one-caption-at-a-time styles: keep each caption at its fullest form
norm = lambda s: re.sub(r"[^\w' ]", "", s.lower()).strip()
caps = []
for i, c in enumerate(frames):
    if not c:
        continue
    nxt = next((x for x in frames[i + 1:] if x), "")
    if nxt and norm(nxt).startswith(norm(c)) and norm(nxt) != norm(c):
        continue
    if caps and norm(caps[-1]) == norm(c):
        continue
    caps.append(c)
open(out + ".grow.txt", "w").write(" ".join(caps) + "\n")
print("growing-caption reading:", len(" ".join(caps).split()), "words")
