"""Read the lyric captions off a reference video (OCR) so they can steer the transcription.

usage: python3 tools/ocr_captions.py <video.mp4> <out.txt>
Writes the caption text in order (growing captions collapsed to their longest form), one line per caption.
"""
import sys, subprocess, re, tempfile, os, glob
from rapidocr_onnxruntime import RapidOCR

src, out = sys.argv[1], sys.argv[2]
JUNK = re.compile(r"tiktok|@|discover|creators|windows|media player|favorites|showcase|^file$|^view$|^play$|"
                  r"^help$|^go$|lyrics|^\W*$", re.I)
ocr = RapidOCR()
d = tempfile.mkdtemp()
subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=3,scale=960:-1", f"{d}/f%04d.png"], check=True)
caps = []
for f in sorted(glob.glob(f"{d}/f*.png")):
    res, _ = ocr(f)
    if not res:
        caps.append("")
        continue
    # sort boxes top->bottom, left->right; keep caption-like text
    items = sorted(res, key=lambda r: (round(r[0][0][1] / 30), r[0][0][0]))
    txt = " ".join(r[1] for r in items if float(r[2]) > 0.6 and not JUNK.search(r[1]))
    caps.append(re.sub(r"\s+", " ", txt).strip())
# collapse growing captions: keep a caption when the next one does not extend it
lines = []
for i, c in enumerate(caps):
    if not c:
        continue
    nxt = next((x for x in caps[i + 1:] if x), "")
    norm = lambda s: re.sub(r"[^a-z' ]", "", s.lower())
    if nxt and norm(nxt).startswith(norm(c)):
        continue
    if lines and norm(lines[-1]) == norm(c):
        continue
    lines.append(c)
open(out, "w").write("\n".join(lines) + "\n")
print(len(lines), "caption lines")
