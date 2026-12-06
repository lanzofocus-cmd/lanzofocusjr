"""realign.py eNN : re-time the pins of p/eNN/edit.py from the full-clip Whisper words (wd3.txt) by sequence alignment."""
import re, sys, difflib
n = sys.argv[1]
txt = open('/tmp/claude-0/b12/wd3.txt').read()
blk = txt.split("== %s\n" % n)[1].split("== e")[0]
W = [(float(t), re.sub(r"[^a-z0-9]", "", w.lower())) for t, w in re.findall(r"\{([\d.]+)\}(\S+)", blk) if re.sub(r"[^a-z0-9]", "", w.lower())]
path = f'/tmp/claude-0/b12/p/{n}/edit.py'
s = open(path).read(); head, body, tail = s.split("'''")
toks = re.findall(r"\{[\d.]+\}\S+|\S+", body)
words = []   # (index in toks, normalized word)
for i, t in enumerate(toks):
    m = re.match(r"\{[\d.]+\}(\S+)", t)
    if m: words.append((i, re.sub(r"[^a-z0-9]", "", m.group(1).lower())))
sm = difflib.SequenceMatcher(None, [w for _, w in words], [w for _, w in W], autojunk=False)
new = {}
for blk_ in sm.get_matching_blocks():
    for k in range(blk_.size): new[blk_.a + k] = W[blk_.b + k][0]
# interpolate unmatched between matched neighbours
ts = [new.get(k) for k in range(len(words))]
for k in range(len(words)):
    if ts[k] is None:
        l = max([j for j in range(k) if ts[j] is not None], default=None)
        r = min([j for j in range(k + 1, len(words)) if ts[j] is not None], default=None)
        lt = ts[l] if l is not None else None; rt = ts[r] if r is not None else None
        if lt is not None and rt is not None: ts[k] = lt + (rt - lt) * (k - l) / (r - l)
        elif lt is not None: ts[k] = lt + 0.3 * (k - l)
        elif rt is not None: ts[k] = rt - 0.3 * (r - k)
print(n, "matched", len(new), "of", len(words))
out = list(toks)
for (i, w), t in zip(words, ts):
    out[i] = re.sub(r"\{[\d.]+\}", "{%.2f}" % t, toks[i])
# rebuild body line by line preserving line breaks
res = []; it = iter(out)
for line in body.split("\n"):
    k = len(re.findall(r"\{[\d.]+\}\S+|\S+", line))
    res.append(" ".join(next(it) for _ in range(k)))
open(path, 'w').write(head + "'''" + "\n".join(res) + "'''" + tail)
