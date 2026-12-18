#!/usr/bin/env python3
"""Replace auto-transcribed lyrics with corrected text, keeping whisper's timings.

  python3 wide/fixlyrics.py projects/<name> lines.txt

lines.txt: one lyric line per row, exactly as it should appear. Optional "@12.3 " prefix forces a line's start.
Each corrected word is matched to whisper's words (difflib on lowercase letters); unmatched words are
interpolated between their matched neighbours. Writes lyrics.json with "manual": true (renderer keeps the lines).
The original whisper output is kept as lyrics_auto.json.
"""
import difflib, json, os, re, shutil, sys


def norm(w): return re.sub(r"[^a-z0-9]", '', w.lower())


def main():
    proj, txt = sys.argv[1].rstrip('/'), sys.argv[2]
    lj = os.path.join(proj, 'lyrics.json'); aj = os.path.join(proj, 'lyrics_auto.json')
    if not os.path.exists(aj): shutil.copy(lj, aj)
    auto = json.load(open(aj))
    aw = [w for l in auto['lines'] for w in l['words']]
    rows = []
    for raw in open(txt, encoding='utf8'):
        raw = raw.strip()
        if not raw: continue
        force = None
        m = re.match(r'@([\d.]+)\s+(.*)', raw)
        if m: force, raw = float(m.group(1)), m.group(2)
        rows.append((force, raw.split()))
    cw = [(r, w) for r, (_, ws) in enumerate(rows) for w in ws]
    sm = difflib.SequenceMatcher(None, [norm(w) for _, w in cw], [norm(w[0]) for w in aw], autojunk=False)
    t = [None] * len(cw)
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): t[a + k] = (aw[b + k][1], aw[b + k][2])
    for r, (force, ws) in enumerate(rows):                 # forced line starts
        if force is not None:
            i = next(i for i, (rr, _) in enumerate(cw) if rr == r)
            if t[i] is None or abs(t[i][0] - force) > 0.3: t[i] = (force, force + 0.3)
    known = [i for i, v in enumerate(t) if v]
    if not known: sys.exit('no words matched: check the text / add @times')
    for i in range(len(t)):                                # interpolate the gaps
        if t[i]: continue
        lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
        if lo is None: s = t[hi][0] - 0.35 * (hi - i)
        elif hi is None: s = t[lo][1] + 0.35 * (i - lo - 1)
        else: s = t[lo][1] + (t[hi][0] - t[lo][1]) * (i - lo) / (hi - lo)
        t[i] = (s, s + 0.3)
    lines = []
    for r in range(len(rows)):
        ws = [[w, round(t[i][0], 2), round(t[i][1], 2)] for i, (rr, w) in enumerate(cw) if rr == r]
        lines.append(dict(start=ws[0][1], end=ws[-1][2], words=ws))
    json.dump(dict(manual=True, lines=lines), open(lj, 'w'), indent=1, ensure_ascii=False)
    matched = sum(1 for a, b, n in sm.get_matching_blocks() for _ in range(n))
    print(f'{proj}: {len(lines)} lines, {matched}/{len(cw)} words matched to timings')
    for l in lines: print(f"  {l['start']:6.2f} {' '.join(w[0] for w in l['words'])}")


if __name__ == '__main__':
    main()
