import re, sys, json, statistics
proj, wfile, sec = sys.argv[1], sys.argv[2], sys.argv[3]
LIM = 0.45
blk = [b for b in open(wfile).read().split("=== ") if b.startswith(sec + "\n")][0].strip().splitlines()[1:]
lines_d = []
for l in blk:
    if l.startswith("matched"): continue
    lines_d.append([None if t.endswith("?") else float(re.search(r"[+-]\d+\.\d+$", t).group()) for t in l.split()[1:]])
path = proj + "/edit.py"; src = open(path + ".pre").read()
ns = {}; exec(src.split("LYRICS")[0], ns)
clip0 = ns["CLIP"][0]; pre = (ns["PREROLL"][1] - ns["PREROLL"][0]) if "PREROLL" in ns else 0.0
cards = json.load(open(proj + "/cards.json"))["cards"]
shown = [t - pre + clip0 for c in sorted(cards, key=lambda c: c[3]) if c[0] in "pxb" for w, t in zip(c[1], c[2])]
head, body, tail = src.split("'''")
isword = lambda t: re.sub(r"\{=?[\d.]+\}|\*|/|!", "", t) not in ("", "~") and not t.startswith("[")
out = []; li = 0; k = 0
for line in body.split("\n"):
    toks = line.split()
    if not any(isword(t) for t in toks):
        out.append(line); continue
    ds = lines_d[li]; li += 1
    good = [d for d in ds if d is not None and abs(d) <= LIM]
    med = statistics.median(good) if len(good) >= 2 else 0.0
    j = 0; new = []; prev = -1
    for t in toks:
        if isword(t):
            d = ds[j]; s = shown[k]; j += 1; k += 1
            if t == "¦":
                prev = -1; new.append(t); continue
            sh = d if (d is not None and abs(d) <= LIM) else med
            v = s - sh
            if v < prev + 0.05: v = prev + 0.05
            prev = v
            t = re.sub(r"\{=?[\d.]+\}", "{=%.2f}" % v, t) if "{" in t else ("{=%.2f}" % v) + t
        new.append(t)
    out.append(" ".join(new))
open(path, "w").write(head + "'''" + "\n".join(out) + "'''" + tail)
print(sec, li, len(lines_d), k, len(shown))
