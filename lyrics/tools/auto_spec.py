"""Build a lyric-edit spec straight from the audio (the lyric text never has to be typed by hand).

usage: python3 tools/auto_spec.py <project_dir> --intro star|skull|none [--title "Song - Artist"]
       [--prompt-file words.txt]

<project_dir> must hold audio.wav, vocals.wav and (optional) no_vocals.wav.
Steps: Whisper large-v3 word timestamps -> per-line wav2vec2 forced alignment (refines starts) -> each word
snapped to the latest backtracked vocal onset in [t-0.09, t+0.012] (never later) -> screens: each sung line is a
phrase screen, its last word becomes a BIG word (Anton) when the line has 3+ words; long lines are split.
Swears are censored with an asterisk. Writes <project_dir>/spec.py and words.json (for checking).
"""
import sys, os, json, re, argparse
import numpy as np
import librosa

ap = argparse.ArgumentParser()
ap.add_argument("proj")
ap.add_argument("--intro", default="none")
ap.add_argument("--title", default="")
ap.add_argument("--prompt-file", default=None)
ap.add_argument("--max-words", type=int, default=8)
ap.add_argument("--lang", default="en")
ap.add_argument("--reuse", action="store_true")
ap.add_argument("--anchor-whisper", action="store_true",
                help="text mode: per-line alignment inside Whisper word windows (can slip by a word; off by default)")
ap.add_argument("--from-t", type=float, default=0.0, help="text mode: singing starts after this time")
ap.add_argument("--text-file", default=None, help="word list from ocr_captions.py: align it instead of Whisper")
args = ap.parse_args()
P = os.path.abspath(args.proj)
VOC = os.path.join(P, "vocals.wav")
AUD = os.path.join(P, "audio.wav")

SWEARS = {"fuck": "f*ck", "fucking": "f*cking", "fuckin'": "f*ckin'", "shit": "sh*t", "bitch": "b*tch",
          "bitches": "b*tches", "damn": "d*mn", "ass": "a*s", "nigga": "n*gga", "niggas": "n*ggas",
          "pussy": "p*ssy", "dick": "d*ck", "hoe": "h*e", "hoes": "h*es"}


def censor(w):
    core = re.sub(r"[^\w'*]", "", w.lower())
    if core in SWEARS:
        rep = SWEARS[core]
        return rep if w[:1].islower() else rep.capitalize()
    return w


WJ = os.path.join(P, "words.json")
a16, _ = librosa.load(VOC, sr=16000)
if args.reuse and os.path.exists(WJ):
    lines = json.load(open(WJ))
    y, sr = librosa.load(VOC, sr=22050)
elif args.text_file:
    # ---------- 1b. align the reference's caption words over the whole vocal ----------
    import torch, unicodedata
    import torchaudio.functional as F
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    from transformers.utils import logging
    logging.set_verbosity_error()
    name = "facebook/wav2vec2-large-960h-lv60-self"
    proc = Wav2Vec2Processor.from_pretrained(name)
    mdl = Wav2Vec2ForCTC.from_pretrained(name).eval()
    vocab = proc.tokenizer.get_vocab()
    tl = [l.split() for l in open(args.text_file).read().splitlines() if l.strip()]
    words = [w for l in tl for w in l]
    lstart = set()
    n = 0
    for l in tl:
        if len(tl) > 1:
            lstart.add(n)
        n += len(l)

    def clean(w):
        w = unicodedata.normalize("NFKD", w)
        return re.sub(r"[^A-Z]", "", w.upper().replace("'", ""))

    off = args.from_t
    a_al = a16[int(off * 16000):]
    with torch.inference_mode():
        lp = torch.log_softmax(mdl(torch.tensor(a_al)[None]).logits, -1)
    r = len(a_al) / 16000 / lp.shape[1]

    def align(ws):
        seq, idx = [], []
        for i, w in enumerate(ws):
            t = clean(w)
            if not t:
                continue
            if seq:
                seq.append(vocab["|"]); idx.append(-1)
            for c in t:
                seq.append(vocab[c]); idx.append(i)
        al, sc = F.forced_align(lp, torch.tensor([seq]), blank=vocab["<pad>"])
        spans = F.merge_tokens(al[0], sc[0].exp())
        out = {}
        for sp, ii in zip(spans, idx):
            if ii < 0:
                continue
            o = out.setdefault(ii, dict(s=off + sp.start * r, e=off + sp.end * r, p=[]))
            o["e"] = off + sp.end * r
            o["p"].append(float(sp.score))
        for o in out.values():
            o["p"] = float(np.mean(o["p"]))
        return out

    # the text file must hold only what is sung inside the clip (check it: render it with an image, trim by hand)
    if not args.anchor_whisper:
        # whole-clip alignment (checked best on real songs); check words in silence with the vocal level afterwards
        off = args.from_t
        res = align(words)
        print("caption words", len(words), "low-score", sum(1 for v in res.values() if v["p"] < 0.05))
    else:
        # word anchors from Whisper (prompted with the caption text), matched to the caption words
        from faster_whisper import WhisperModel
        import difflib
        wm = WhisperModel("large-v3", device="cpu", compute_type="int8")
        segs, _ = wm.transcribe(a16, word_timestamps=True, language=args.lang, vad_filter=False,
                                condition_on_previous_text=False, initial_prompt=" ".join(words))
        ww = [dict(k=clean(w.word), s=w.start, e=w.end) for sg in segs for w in sg.words if clean(w.word)]
        ck = [clean(w) for w in words]
        sm = difflib.SequenceMatcher(None, ck, [x["k"] for x in ww], autojunk=False)
        anc = {}
        for blk in sm.get_matching_blocks():
            for j in range(blk.size):
                anc[blk.a + j] = ww[blk.b + j]
        # fuzzy matches inside replaced stretches of equal length
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "replace" and i2 - i1 == j2 - j1:
                for j in range(i2 - i1):
                    anc[i1 + j] = ww[j1 + j]
        if args.from_t:
            anc = {i: v for i, v in anc.items() if v["s"] >= args.from_t - 0.1}
        print("caption words", len(words), "whisper words", len(ww), "anchored", len(anc))
        # anchor times for every word (interpolated between anchors)
        known = sorted(anc)
        est = {}
        for i in range(len(words)):
            if i in anc:
                est[i] = (anc[i]["s"], anc[i]["e"])
                continue
            lft = max([k for k in known if k < i], default=None)
            rgt = min([k for k in known if k > i], default=None)
            if lft is not None and rgt is not None:
                f = (i - lft) / (rgt - lft)
                t0 = anc[lft]["e"] + f * (anc[rgt]["s"] - anc[lft]["e"])
            elif lft is not None:
                t0 = anc[lft]["e"] + 0.25 * (i - lft)
            else:
                t0 = max(args.from_t, anc[rgt]["s"] - 0.25 * (rgt - i)) if rgt is not None else args.from_t
            est[i] = (t0, t0 + 0.2)
        # per caption line: forced alignment inside the line's own window
        bounds = sorted(lstart | {0}) + [len(words)]
        full = a16
        res = {}
        for li in range(len(bounds) - 1):
            i0, i1 = bounds[li], bounds[li + 1]
            wa = max(0.0, est[i0][0] - 0.4)
            wb = min(len(full) / 16000, est[i1 - 1][1] + 0.4)
            if i1 < len(words):
                wb = min(wb, est[i1][0] + 0.1)
            seg = full[int(wa * 16000):int(wb * 16000)]
            ok = False
            if len(seg) > 3200:
                with torch.inference_mode():
                    lp = torch.log_softmax(mdl(torch.tensor(seg)[None]).logits, -1)
                r = len(seg) / 16000 / lp.shape[1]
                off = wa
                try:
                    rr = align(words[i0:i1])
                    ps = [v["p"] for v in rr.values()]
                    ok = len(rr) == sum(1 for w in words[i0:i1] if clean(w)) and np.mean(ps) >= 0.15
                except Exception:
                    ok = False
            for k in range(i0, i1):
                fa = rr.get(k - i0) if ok else None
                ws, we = est[k]
                if fa is not None and (k not in anc or abs(fa["s"] - ws) < 0.35):
                    st = min(fa["s"], ws + 0.05) if k in anc else fa["s"]
                    res[k] = dict(s=st, e=max(fa["e"], st + 0.05))
                else:
                    res[k] = dict(s=ws, e=we)
            print(f"line {li}: {'fa' if ok else 'whisper'} {wa:.2f}-{wb:.2f}")
    line = []
    for i, w in enumerate(words):
        if i in res:
            line.append(dict(w=w, s=res[i]["s"], e=res[i]["e"], fa=res[i]["s"], ls=i in lstart))
    lines = [line]
    y, sr = librosa.load(VOC, sr=22050)
    on = librosa.onset.onset_detect(y=y, sr=sr, hop_length=128, backtrack=True, units="time", delta=0.04)
    rv = librosa.feature.rms(y=y, hop_length=256)[0]
    rv = rv / rv.max()
    rvt = librosa.frames_to_time(np.arange(len(rv)), sr=sr, hop_length=256)
    lvl = lambda a, b: rv[(rvt >= a) & (rvt < b)]
    for l in lines:
        prev = -1.0
        for x in l:
            t = x["s"]
            c = [o for o in on if t - 0.09 <= o <= t + 0.012]
            tt = float(max(c)) if c else float(t)
            # a word that starts after a rest: the aligner often lands late on a soft onset; pull it back to where
            # the voice actually comes in (quiet before, voiced all the way to the aligned time)
            for o in sorted(o for o in on if tt - 0.45 <= o < tt - 0.05 and o > prev + 0.15):
                before, during = lvl(o - 0.15, o - 0.06), lvl(o + 0.03, tt)
                if len(before) and len(during) and before.max() < 0.12 and during.min() > 0.12:
                    tt = float(o)
                    break
            x["t"] = round(tt, 2)
            prev = x["t"]
        for i in range(1, len(l)):
            if l[i]["t"] <= l[i - 1]["t"] + 0.04:
                l[i]["t"] = round(l[i - 1]["t"] + 0.05, 2)
    json.dump(lines, open(WJ, "w"), indent=1)
else:
    # ---------- 1. Whisper ----------
    from faster_whisper import WhisperModel
    wm = WhisperModel("large-v3", device="cpu", compute_type="int8")
    a16, _ = librosa.load(VOC, sr=16000)
    prompt = open(args.prompt_file).read().strip() if args.prompt_file else None
    segs, _ = wm.transcribe(a16, word_timestamps=True, language=args.lang,
                            vad_filter=False, condition_on_previous_text=False, initial_prompt=prompt)
    lines = []
    for s in segs:
        ws = [dict(w=w.word.strip(), s=w.start, e=w.end) for w in s.words if w.word.strip()]
        if ws:
            lines.append(ws)

    # drop hallucinated outro lines ("thank you for watching")
    lines = [l for l in lines if not re.search(r"thank you|for watching|subscribe", " ".join(x["w"] for x in l).lower())]

    # ---------- 2. forced alignment per line ----------
    import torch
    import torchaudio.functional as F
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    from transformers.utils import logging
    logging.set_verbosity_error()
    name = "facebook/wav2vec2-large-960h-lv60-self"
    proc = Wav2Vec2Processor.from_pretrained(name)
    mdl = Wav2Vec2ForCTC.from_pretrained(name).eval()
    vocab = proc.tokenizer.get_vocab()


    def clean(w):
        return re.sub(r"[^A-Z]", "", w.upper().replace("'", ""))


    for l in lines:
        a = max(0.0, l[0]["s"] - 0.35)
        b = min(len(a16) / 16000, l[-1]["e"] + 0.35)
        wav = a16[int(a * 16000):int(b * 16000)]
        toks = [clean(x["w"]) for x in l]
        if len(wav) < 1600 or not any(toks):
            continue
        with torch.inference_mode():
            lp = torch.log_softmax(mdl(torch.tensor(wav)[None]).logits, -1)
        seq, idx = [], []
        for i, t in enumerate(toks):
            if not t:
                continue
            if seq:
                seq.append(vocab["|"]); idx.append(-1)
            for c in t:
                seq.append(vocab[c]); idx.append(i)
        if len(seq) >= lp.shape[1]:
            continue
        try:
            al, sc = F.forced_align(lp, torch.tensor([seq]), blank=vocab["<pad>"])
        except Exception:
            continue
        r = len(wav) / 16000 / lp.shape[1]
        spans = F.merge_tokens(al[0], sc[0].exp())
        st = {}
        for sp, ii in zip(spans, idx):
            if ii >= 0:
                st.setdefault(ii, a + sp.start * r)
        for i, x in enumerate(l):
            if i in st:
                x["fa"] = st[i]

    # ---------- 3. snap to onsets ----------
    y, sr = librosa.load(VOC, sr=22050)
    on = librosa.onset.onset_detect(y=y, sr=sr, hop_length=128, backtrack=True, units="time", delta=0.04)
    for l in lines:
        for x in l:
            t = x.get("fa", x["s"])
            # never later than either estimate
            t = min(t, x["s"] + 0.05) if "fa" in x and abs(x["fa"] - x["s"]) < 0.25 else t
            c = [o for o in on if t - 0.09 <= o <= t + 0.012]
            x["t"] = round(float(max(c)) if c else float(t), 2)
        for i in range(1, len(l)):                       # keep order, >= 0.05 apart
            if l[i]["t"] <= l[i - 1]["t"] + 0.04:
                l[i]["t"] = round(l[i - 1]["t"] + 0.05, 2)

    json.dump(lines, open(WJ, "w"), indent=1)
# vocal end from RMS
rms = librosa.feature.rms(y=y, hop_length=512)[0]
rt = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=512)
thr = max(rms) * 0.06
voiced = rt[rms > thr]
vend = float(voiced[-1]) if len(voiced) else lines[-1][-1]["e"]

# ---------- 4. screens ----------
KEEP_CAPS = {"i", "i'm", "i'll", "i've", "i'd"}


def tidy(w):
    w = re.sub(r"[.!;:\"]+$", "", w)
    w = re.sub(r"^[\"]+", "", w)
    return w if w.lower().strip(",?") in KEEP_CAPS else w.lower()


VOW = "aeiouyAEIOUY"


def held(word, n):
    """Progressive held-word build: Lo -> Loo -> Looove style (n extra vowels)."""
    core = re.sub(r"[,?]+$", "", word)
    tail = word[len(core):]
    m = re.search(r"[aeiouyAEIOUY]+", core)
    if not m or n < 1 or m.end() - m.start() > 1 or len(core) <= 2 or m.start() == 0:
        return [core + tail]
    v0, v1 = m.start(), m.end()
    vch = core[v1 - 1]
    head = core[:v1]
    steps = [head]
    for k in range(1, n + 1):
        steps.append(head + vch * k)
    steps.append(head + vch * n + core[v1:] + tail)
    return steps


flat = [dict(t=x["t"], e=x["e"], w=censor(x["w"]), ls=x.get("ls", False)) for l in lines for x in l]
HAS_LS = any(x["ls"] for x in flat)
for i, x in enumerate(flat):
    x["nxt"] = flat[i + 1]["t"] if i + 1 < len(flat) else vend
    x["hold"] = x["nxt"] - x["t"]
if args.text_file:
    # CTC spans are short: take a word's end from the vocal level (first quiet frame before the next word)
    quiet = rms < max(rms) * 0.12
    for x in flat:
        k0, k1 = np.searchsorted(rt, x["t"] + 0.12), np.searchsorted(rt, x["nxt"])
        q = np.nonzero(quiet[k0:k1])[0]
        x["e"] = float(rt[k0 + q[0]]) if len(q) else x["nxt"]
# lines: break at sung pauses (gap after a word's end) or a sentence end with a small gap
groups, cur = [], []
for i, x in enumerate(flat):
    cur.append(x)
    gap = x["nxt"] - x["e"]
    endp = bool(re.search(r"[.?!]$", x["w"]))
    nx = flat[i + 1]["w"] if i + 1 < len(flat) else ""
    if HAS_LS:      # the text file has one caption line per line: break exactly there
        capbreak = i + 1 < len(flat) and flat[i + 1]["ls"]
    else:
        capbreak = bool(args.text_file) and nx[:1].isupper() and nx.lower().strip(",?") not in KEEP_CAPS and len(cur) >= 2
    if HAS_LS:
        gap = 0.0      # caption lines decide the screens; pauses inside a line only make the last word BIG
    if i + 1 == len(flat) or capbreak or gap > 0.45 or (endp and gap > 0.12) or (x["hold"] > 0.9 and len(cur) >= 3) \
            or len(cur) >= args.max_words:
        groups.append(cur); cur = []

if args.text_file and not HAS_LS:
    # a caption line never starts lowercase: glue such a group's first words back onto the line before
    merged = []
    for g in groups:
        if merged and g[0]["w"][:1].islower():
            k = next((i for i, x in enumerate(g) if x["w"][:1].isupper() and x["w"].lower() not in KEEP_CAPS), len(g))
            if len(merged[-1]) + k <= args.max_words + 2:
                merged[-1] = merged[-1] + g[:k]
                g = g[k:]
        if g:
            merged.append(g)
    groups = merged


def mkwords(g):
    out = []
    for x in g:
        w = tidy(x["w"])
        n = int(min(3, (x["hold"] - 0.45) / 0.22)) if x["hold"] > 0.67 else 0
        if n:
            st = held(w, n)
            dt = min(0.16, (x["hold"] - 0.1) / (len(st)))
            out.append((x["t"], [(round(x["t"] + k * dt, 2), s_) for k, s_ in enumerate(st)]))
        else:
            out.append((x["t"], w))
    return out


SMALL = {"just", "the", "a", "an", "my", "in", "and", "with", "to", "of", "on", "up", "i", "you", "it", "but", "for",
         "at", "your", "me", "we", "is", "so", "or", "be", "that", "this", "y", "de", "la", "el", "que", "en", "mi", "tu"}
screens = []
for g in groups:
    last = g[-1]
    if len(g) >= 2 and last["hold"] >= 0.4 and tidy(last["w"]).strip(",?'") not in SMALL:
        screens.append(dict(kind="phrase", words=mkwords(g[:-1])))
        w = re.sub(r"[.,!;:\"]+$", "", last["w"]).upper()
        n = int(min(3, (last["hold"] - 0.5) / 0.25)) if last["hold"] > 0.75 else 0
        st = held(w, n)
        if len(st) > 1:
            dt = min(0.2, (last["hold"] - 0.15) / len(st))
            screens.append(dict(kind="big", t=last["t"], word=[(round(last["t"] + k * dt, 2), s_) for k, s_ in enumerate(st)]))
        else:
            screens.append(dict(kind="big", t=last["t"], word=w))
    else:
        screens.append(dict(kind="phrase", words=mkwords(g)))


def start(sc):
    return sc["t"] if sc["kind"] == "big" else sc["words"][0][0]


# handles: up to 3 phrase screens with >= 0.25 s between their last word and the next screen
cands = []
for i, sc in enumerate(screens[:-1]):
    if sc["kind"] == "phrase":
        gap = start(screens[i + 1]) - sc["words"][-1][0]
        if gap >= 0.35:
            cands.append((i, sc["words"][-1][0] + min(0.35, gap * 0.45)))
pick = []
if cands:
    for q in (0.15, 0.5, 0.85):
        c = cands[min(len(cands) - 1, int(q * len(cands)))]
        if c not in pick:
            pick.append(c)

dur = librosa.get_duration(path=AUD)
first = start(screens[0])
intro = None
if args.intro != "none" and first >= 0.45:
    intro = dict(kind=args.intro, end=round(first - 0.2, 2))
end_card = round(max(vend + 0.1, start(screens[-1]) + 0.6), 2)
END = round(max(17.2, min(dur, end_card + 3.0)), 2)

beats = []
nv = os.path.join(P, "no_vocals.wav")
if os.path.exists(nv):
    yb, _ = librosa.load(nv, sr=22050)
    tp, b = librosa.beat.beat_track(y=yb, sr=22050)
    bt = librosa.frames_to_time(b, sr=22050)
    step = 2 if float(np.atleast_1d(tp)[0]) > 140 else 1
    beats = [round(float(x), 2) for x in bt[::step]]


L = ["# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).",
     "import os", "HERE = os.path.dirname(os.path.abspath(__file__))", 'AUDIO = os.path.join(HERE, "audio.wav")',
     f"END = {END}", f"END_CARD = {end_card}", f"END_TITLE = {args.title!r}", f"INTRO = {intro!r}",
     f"BEATS = {beats!r}", "", "SCREENS = ["]
for sc in screens:
    L.append(f"    {sc!r},")
L.append("]")
L.append(f"HANDLES = {[(round(t, 2), i) for i, t in pick]!r}")
open(os.path.join(P, "spec.py"), "w").write("\n".join(L) + "\n")
print(f"screens={len(screens)} first={first:.2f} vocal_end={vend:.2f} END={END} intro={intro} handles={pick}")
