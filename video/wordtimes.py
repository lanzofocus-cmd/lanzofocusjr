"""Per-line word start times for captions: aligns the script words to the whisper words (words.json)."""
import json, os, re, difflib


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def line_word_times(proj, lines, segments, intro):
    """returns [[(word, t_rel_to_scene_start), ...] per line] or None if words.json is missing.
    segments: timings.json segments (video time, already include intro)."""
    p = os.path.join(proj, "words.json")
    if not os.path.exists(p):
        return None
    wh = json.load(open(p))
    script = [(li, w) for li, ln in enumerate(lines) for w in ln.split()]
    a = [_norm(w) for _, w in script]
    b = [_norm(x["w"]) for x in wh]
    start = [None] * len(script)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                start[i1 + k] = wh[j1 + k]["s"] + intro
    # interpolate the gaps between matched words
    known = [i for i, s in enumerate(start) if s is not None]
    if not known:
        return None
    for i in range(len(start)):
        if start[i] is None:
            lo = max([k for k in known if k < i], default=None)
            hi = min([k for k in known if k > i], default=None)
            if lo is None:
                start[i] = start[hi] - 0.25 * (hi - i)
            elif hi is None:
                start[i] = start[lo] + 0.3 * (i - lo)
            else:
                start[i] = start[lo] + (start[hi] - start[lo]) * (i - lo) / (hi - lo)
    out = [[] for _ in lines]
    for (li, w), s in zip(script, start):
        out[li].append((w, s))
    # relative to each scene's start
    res = []
    for li, ws in enumerate(out):
        st = segments[li][0] if li < len(segments) else 0
        res.append([(w, max(0.0, s - st)) for w, s in ws])
    return res
