#!/usr/bin/env python3
"""Song lyric edits (the song-edit account): the song is the soundtrack, the lyrics hit on every sung word/beat.

Project: video/projects/e<nn>_<slug>/edit.py + the song file. Usage: python3 songedit.py projects/e01_slug
  STYLE = "burgundy" | "mono"      FONT = "sans" | "serif"     HANDLE = "@lanzowavvvv_"   (end card)
  SONG = "song.m4a"                CLIP = (start_s, end_s)    (part of the song to use; default whole file)
  OUTPUT = "E01_Title.mp4"
  LYRICS = '''
  [0:12.40] if you love me right / *WE* *FOR* *LIFE*
  on and on and on and on
  ! were talking body
  ~
  '''
Markup per line: "/" new card, *WORD* full-screen punch word, a line starting with "!" = every word is a punch word,
"~" = instrumental break (notes card). Optional [m:ss.xx] at the start of a line = when that line starts in the SONG
(LRC timestamps from a synced-lyrics site work as-is). Lines without one are placed automatically by aligning the
words' syllables to the vocal onsets found in the audio; word hits are snapped to the beat grid when close.
Whisper (faster-whisper, model in tts/whisper/) is used for word timings when it is installed and downloaded.
"""
import importlib.util, json, math, os, re, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import typo  # noqa: E402

SR, NFFT, HOP = 22050, 1024, 256
DT = HOP / SR


def load(path, start, end):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)] + (["-t", str(end - start)] if end else []) + \
          ["-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


def median_filter(X, k, axis):
    pad = [(0, 0), (0, 0)]; pad[axis] = (k // 2, k // 2)
    Xp = np.pad(X, pad, mode="edge")
    v = np.lib.stride_tricks.sliding_window_view(Xp, k, axis=axis)
    return np.median(v, axis=-1)


def onset_env(y, lo=150, hi=4000, harmonic=False):
    win = np.hanning(NFFT).astype(np.float32)
    n = 1 + (len(y) - NFFT) // HOP
    fr = np.lib.stride_tricks.as_strided(y, (n, NFFT), (y.strides[0] * HOP, y.strides[0]))
    M = np.abs(np.fft.rfft(fr * win, axis=1)).astype(np.float32)
    if harmonic:  # HPSS: keep the sustained/pitched part (voice), drop drum hits
        Hm = median_filter(M, 17, 0)
        Pm = median_filter(M, 17, 1)
        M = M * (Hm ** 2 / (Hm ** 2 + Pm ** 2 + 1e-9))
    S = np.log1p(30 * M)
    f = np.fft.rfftfreq(NFFT, 1 / SR)
    band = (f >= lo) & (f <= hi)
    flux = np.maximum(0, np.diff(S[:, band], axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(43) / 43, mode="same")  # remove slow loudness changes (~0.5 s)
    return np.maximum(flux, 0)


VOICE = {}


def singing(t0, t1):
    """Fraction of [t0, t1] where the isolated vocals are present (None if no vocal track)."""
    e = VOICE.get("e")
    if e is None or t1 <= t0:
        return None
    a, b = int(t0 / DT), max(int(t0 / DT) + 1, int(t1 / DT))
    return float((e[a:b] > 0.5).mean())  # calibrated on Rocketeer: singing ~0.65-0.8, gaps ~0.3-0.4


def vocal_env(y, lo=200, hi=4000):
    """Onset envelope of the vocals only: REPET-SIM removes the repeating backing track (each frame minus the
    median of its most similar frames >= 1 s away), leaving mostly voice. Used for clips under ~75 s."""
    win = np.hanning(NFFT).astype(np.float32)
    n = 1 + (len(y) - NFFT) // HOP
    fr = np.lib.stride_tricks.as_strided(y, (n, NFFT), (y.strides[0] * HOP, y.strides[0]))
    X = np.abs(np.fft.rfft(fr * win, axis=1)).astype(np.float32)
    f = np.fft.rfftfreq(NFFT, 1 / SR)
    F = X[:, f < 5000]
    F = F / (np.linalg.norm(F, axis=1, keepdims=True) + 1e-9)
    sim = F @ F.T
    mind = int(1.0 / DT)
    for i in range(n):
        sim[i, max(0, i - mind):i + mind] = -1
    nn = np.argpartition(-sim, 24, axis=1)[:, :24]
    del sim
    B = np.minimum(np.median(X[nn], axis=1), X)
    lin = np.maximum(X - B, 0)
    sing = lin[:, (f >= 150) & (f <= 2000)].sum(axis=1)
    sing = np.convolve(sing, np.ones(9) / 9, mode="same")  # ~0.1 s smoothing
    VOICE["e"] = sing / (np.percentile(sing, 90) + 1e-9)  # >~0.5 = someone is singing
    V = np.log1p(30 * lin)
    band = (f >= lo) & (f <= hi)
    flux = np.concatenate([[0], np.maximum(0, np.diff(V[:, band], axis=0)).sum(axis=1)])
    flux -= np.convolve(flux, np.ones(43) / 43, mode="same")
    return np.maximum(flux, 0)


def peaks(env, wait=0.09, k=1.0):
    w = int(wait / DT)
    thr = np.convolve(env, np.ones(9) / 9, mode="same") + k * env.std() * 0.5
    out = []
    for i in range(1, len(env) - 1):
        a, b = max(0, i - w), min(len(env), i + w + 1)
        if env[i] == env[a:b].max() and env[i] > thr[i]:
            if not out or i - out[-1] >= w:
                out.append(i)
    return np.array(out)


def beat_grid(env, length):
    """Tempo by autocorrelation (70-180 BPM) and the phase that lands on the most onset energy."""
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    lags = np.arange(len(ac)) * DT
    ok = (lags >= 60 / 180) & (lags <= 60 / 70)
    period = lags[ok][np.argmax(ac[ok])]
    best, ph = -1, 0.0
    for p in np.arange(0, period, DT):
        idx = (np.arange(p, length, period) / DT).astype(int)
        idx = idx[idx < len(env)]
        sc = env[idx].sum()
        if sc > best:
            best, ph = sc, p
    return list(np.arange(ph, length, period)), 60 / period


def place_line(words, ons, t0, t1, rate=0.27):
    """Anchored line: sing at ~rate s/syllable from t0 (never past 90% of the window), snap to nearby onsets."""
    syl = np.array([typo.syllables(w) for w in words], dtype=float)
    win = (t1 - t0) if t1 else syl.sum() * rate * 1.2
    r = min(rate, 0.9 * win / max(1.0, syl.sum()))
    acc = np.concatenate([[0], np.cumsum(syl)])[:-1]
    tt = list(t0 + acc * r)
    for k, t in enumerate(tt):
        if len(ons):
            j = int(np.argmin(np.abs(ons - t)))
            if abs(ons[j] - t) < 0.09 and (k == 0 or ons[j] > tt[k - 1] + 0.06):
                tt[k] = float(ons[j])
    return tt


def align(words, ons, strength, t0=None, t1=None):
    """Pick one onset per word (monotonic DP): strong onsets, gaps proportional to syllables."""
    syl = np.array([typo.syllables(w) for w in words], dtype=float)
    sel = np.arange(len(ons)) if t0 is None else np.where((ons >= t0 - 0.15) & (ons < (t1 if t1 else 1e9)))[0]
    if len(sel) < len(words):  # too few onsets: spread evenly in the window
        a = t0 if t0 is not None else (ons[0] if len(ons) else 0)
        b = t1 if t1 else a + 0.3 * syl.sum()
        acc = np.concatenate([[0], np.cumsum(syl)])[:-1] / syl.sum()
        return list(a + (b - a) * 0.85 * acc)
    O, S = ons[sel], strength[sel] / (strength[sel].max() + 1e-9)
    best = None
    for sigma in np.linspace(0.16, 0.5, 9):  # seconds per syllable
        N, M = len(words), len(O)
        cost = np.full((N, M), np.inf)
        back = np.zeros((N, M), dtype=int)
        cost[0] = -S + (0 if t0 is None else 4 * np.abs(O - t0))
        for i in range(1, N):
            exp = syl[i - 1] * sigma
            for j in range(i, M):
                lo = max(i - 1, j - 60)
                g = O[j] - O[lo:j]
                pen = ((g - exp) / exp) ** 2
                if words[i - 1][-1] in ",.!?": pen = np.where(g > exp, 0.2 * pen, pen)
                c = cost[i - 1, lo:j] + 0.8 * pen
                k = int(np.argmin(c))
                cost[i, j] = c[k] - S[j]
                back[i, j] = lo + k
        j = int(np.argmin(cost[N - 1]))
        tot = cost[N - 1, j] / N
        if best is None or tot < best[0]:
            path = [j]
            for i in range(N - 1, 0, -1):
                j = back[i, j]; path.append(j)
            best = (tot, [float(O[p]) for p in reversed(path)])
    return best[1]


def whisper_words(path, start, end):
    try:
        from faster_whisper import WhisperModel
        mdir = os.path.join(HERE, "tts", "whisper")
        if not os.path.isdir(mdir):
            return None
        m = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=mdir)
        # decode with ffmpeg ourselves: faster-whisper's own loader clashes with the installed PyAV version
        audio = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f",
                                              "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
        segs, _ = m.transcribe(audio, word_timestamps=True, vad_filter=False, clip_timestamps=[start, end or 1e9])
        return [(w.word.strip().lower(), w.start - start) for s in segs for w in s.words]
    except Exception as ex:  # fall back to onset alignment
        print("whisper unavailable:", ex)
        return None


def main():
    proj = sys.argv[1].rstrip("/")
    spec = importlib.util.spec_from_file_location("edit", os.path.join(proj, "edit.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for k, v in dict(PHRASE_SIZE=120, PHRASE_WIDTH=0.82).items():  # song edits: smaller one-line phrases
        if not hasattr(mod, k):
            setattr(mod, k, v)
    song = os.path.join(proj, mod.SONG)
    start, end = getattr(mod, "CLIP", (0.0, None))
    pre, clip0 = 0.0, start
    if getattr(mod, "PREROLL", None):  # a bit of the song's instrumental played before the clip, for the intro
        a, b = mod.PREROLL
        pre = b - a
        comb = os.path.join(proj, "_audio.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(pre), "-i", song, "-ss", str(start)] +
                       (["-t", str(end - start)] if end else []) + ["-i", song, "-filter_complex",
                       (# PREROLL_INSTRUMENTAL: take the vocals out of the pre-roll (centre cancel, keep the bass)
                        "[0:a]asplit[x][y];[x]pan=stereo|c0=0.5*c0-0.5*c1|c1=0.5*c1-0.5*c0,highpass=f=160,volume=1.6[sd];"
                        "[y]lowpass=f=160[bs];[sd][bs]amix=inputs=2:normalize=0,afade=t=out:st=%.2f:d=0.06[a0];" % (pre - 0.06)
                        if getattr(mod, "PREROLL_INSTRUMENTAL", False) else
                        "[0:a]afade=t=out:st=%.2f:d=0.08[a0];" % (pre - 0.08)) +
                       "[1:a]afade=t=in:d=0.03[a1];[a0][a1]concat=n=2:v=0:a=1",
                       comb], check=True)
        song, start, end = comb, 0.0, None
    y = load(song, start, end)
    length = len(y) / SR
    env = vocal_env(y) if length < 75 else onset_env(y, 180, 3500, harmonic=True)  # vocals-only onsets when feasible
    full = onset_env(y, 30, 8000)
    pk = peaks(env)
    ons, strength = pk * DT, env[pk]
    beats, bpm = beat_grid(full, length)
    if getattr(mod, "BPM", None) and getattr(mod, "BEAT_ANCHOR", None) is not None:
        # measured tempo + one known beat (song time): exact grid; the pre-roll gets its own grid (its song times)
        per = 60.0 / mod.BPM
        def grid(t0, t1, off):  # beats of song span [t0, t1) placed at output offset off
            n0 = int(np.ceil((t0 - mod.BEAT_ANCHOR) / per))
            out_ = []
            t = mod.BEAT_ANCHOR + n0 * per
            while t < t1:
                out_.append(off + t - t0); t += per
            return out_
        beats = (grid(mod.PREROLL[0], mod.PREROLL[1], 0.0) if getattr(mod, "PREROLL", None) else []) + \
            grid(clip0, clip0 + length - pre, pre)
        print(f"beat grid: {mod.BPM} BPM anchored at {mod.BEAT_ANCHOR}, {len(beats)} beats")
    if getattr(mod, "DROP_SONG", None) is not None:  # drop flash + hard pulses here (song time)
        d_out = mod.DROP_SONG - clip0 + pre
        if not getattr(mod, "BPM", None):
            per = beats[1] - beats[0]
            shift = d_out - min(beats, key=lambda b: abs(b - d_out))
            beats = [b + shift for b in beats]
        mod.DROP = d_out
        print(f"drop at {d_out:.2f} s (output)")
    print(f"{length:.1f}s  ~{bpm:.1f} BPM  {len(ons)} vocal-band onsets")
    half = sorted(beats + [b + (beats[1] - beats[0]) / 2 for b in beats])

    # parse lyrics
    rows, row_pins, row_modes = [], [], []
    for raw in mod.LYRICS.strip().splitlines():
        raw = raw.strip()
        if not raw:
            continue
        ts = None
        m = re.match(r"\[(\d+):(\d+(?:\.\d+)?)\]\s*(.*)", raw)
        if m:
            ts = int(m.group(1)) * 60 + float(m.group(2)) - clip0 + pre
            raw = m.group(3)
        mode = None  # "@rise" etc. at the start of a line: moving-text mode for MOTION edits
        if raw.startswith("@"):
            mode, _, raw = raw.partition(" ")
            mode = mode[1:]
        row_modes.append(mode)
        # {t} in front of a word pins it to song time t (seconds), e.g. "{2.33}i {2.70}don't"
        pins = [float(m_.group(2)) - clip0 + pre for m_ in re.finditer(r"\{(=?)([\d.]+)\}", raw)]
        exact_pins = [bool(m_.group(1)) for m_ in re.finditer(r"\{(=?)([\d.]+)\}", raw)]
        has_pin = [bool(re.match(r"\*?\{", tok)) for tok in raw.lstrip("!").replace("/", " ").split()]
        raw = re.sub(r"\{=?[\d.]+\}", "", raw)
        if raw.startswith("!"):
            raw = " ".join(f"*{w.upper()}*" for w in raw[1:].split())
        rows.append((ts, raw))
        row_pins.append((pins, has_pin, exact_pins))

    ww = whisper_words(song, start, end)
    words_all = [(ri, w) for ri, (_, r) in enumerate(rows) if r != "~" for _, ws in typo.parse(r) for w in ws]
    times = {}
    if ww:  # map whisper words onto the lyric words in order
        import difflib
        lyr = [re.sub(r"[^a-z']", "", w.lower()) for _, w in words_all]
        rec = [re.sub(r"[^a-z']", "", w) for w, _ in ww]
        for blk in difflib.SequenceMatcher(None, lyr, rec, autojunk=False).get_matching_blocks():
            for k in range(blk.size):
                times[blk.a + k] = ww[blk.b + k][1]
    # rows with timestamps anchor windows; untimed stretches are aligned between anchors
    anchors = [i for i, (ts, _) in enumerate(rows) if ts is not None]
    flat_t = [None] * len(words_all)
    i = 0
    while i < len(rows):
        j = i + 1
        while j < len(rows) and rows[j][0] is None:
            j += 1
        t0 = rows[i][0]
        t1 = rows[j][0] if j < len(rows) else None
        idx = [k for k, (ri, _) in enumerate(words_all) if i <= ri < j]
        if idx:
            if all(k in times for k in idx):
                tt = [times[k] for k in idx]
            else:
                ws_ = [words_all[k][1] for k in idx]
                if t0 is not None and j == i + 1:  # one timestamped line: sing it from its timestamp
                    tt = place_line(ws_, ons, t0, t1, getattr(mod, "RATE", 0.27))
                else:
                    tt = align(ws_, ons, strength, t0 if anchors else None, t1)
            for k, t in zip(idx, tt):
                flat_t[k] = t
        i = j
    # pinned words keep their exact times (no snapping)
    pinned = set()
    exact = set()
    for ri, (pins, has_pin, ex) in enumerate(row_pins):
        ks = [k for k, (r, _) in enumerate(words_all) if r == ri]
        it = iter(pins)
        if rows[ri][1] == "~":
            continue
        if pins and (len(ks) != len(has_pin) or sum(has_pin) != len(pins)):  # never let pins slide onto the wrong words
            raise SystemExit(f"pin mismatch in lyric line {ri + 1}: {len(ks)} words, {len(has_pin)} tokens, "
                             f"{sum(has_pin)} pinned tokens, {len(pins)} times")
        ie = iter(ex)
        for k, hp in zip(ks, has_pin):
            if hp:
                flat_t[k] = next(it); pinned.add(k)
                if next(ie):
                    exact.add(k)
    # pinned times usually come from a reference edit whose text lags the voice; move each word to where the voice
    # actually starts it (vocal onset up to 0.35 s earlier / 0.06 s later), in order, never two words on one onset
    if getattr(mod, "SNAP_VOICE", True) and pinned:
        pk2 = peaks(env, wait=0.06, k=0.4)
        on2 = pk2 * DT
        prev = -1.0
        moved = []
        for k in sorted(pinned, key=lambda k: flat_t[k]):
            t = flat_t[k]
            if k in exact:
                prev = t
                continue
            c = [o for o in on2 if t - 0.35 <= o <= t + 0.06 and o > prev + 0.07]
            if c:
                o = min(c, key=lambda o: abs(o - (t - 0.08)))
                moved.append(t - o)
                flat_t[k] = float(o)
            prev = flat_t[k]
        if moved:
            print(f"voice snap: {len(moved)}/{len(pinned)} words moved, median {np.median(moved):+.3f}s, "
                  f"max {max(moved):+.2f}s")
    # snap to the beat / half-beat grid when within 70 ms
    for k, t in enumerate(flat_t):
        if k in pinned:
            continue
        b = min(half, key=lambda x: abs(x - t))
        if abs(b - t) < 0.07:
            flat_t[k] = b
    for k in range(1, len(flat_t)):
        if k in pinned:  # pinned words keep their time (stacked "¦" lines can overlap)
            continue
        flat_t[k] = max(flat_t[k], flat_t[k - 1] + 0.07)

    # cards
    cards, k = [], 0
    for ri, (ts, r) in enumerate(rows):
        if r == "~":
            prev = flat_t[k - 1] + 0.6 if k else (ts or 0)
            cards.append(("n", [], [prev], ts if ts is not None else prev))
            continue
        for kind, ws in typo.parse(r):
            tt = flat_t[k:k + len(ws)]
            k += len(ws)
            cards.append((kind, ws, tt, min(tt)))  # a card never appears before its first word is sung
            if row_modes[ri]:
                mod.CARD_MODES = getattr(mod, "CARD_MODES", {})
                mod.CARD_MODES[round(tt[0], 3)] = row_modes[ri]
    cards.sort(key=lambda c: c[3])
    # long gaps between sung words become an instrumental notes card
    out_cards = []
    for c, nxt in zip(cards, cards[1:] + [None]):
        out_cards.append(c)
        if not getattr(mod, "NOTES", True) or c[0] not in "pxb" or nxt is None or nxt[0] == "n":
            continue
        gap0, gap1 = c[2][-1] + 0.45, nxt[3]   # allow the last word ~0.45 s to be sung out
        if gap1 - gap0 < 0.85:
            continue
        frac = singing(gap0, gap1)
        if os.environ.get("DRY"):
            print(f"gap {gap0:.2f}-{gap1:.2f} singing={frac}")
        if frac is None:
            if gap1 - gap0 > 2.2:
                out_cards.append(("n", [], [gap0], gap0))
        elif frac < 0.5:  # mostly nobody singing: music notes from where the voice stops until the next sung word
            # start the notes where the voice actually stops (held notes keep the word up)
            e = VOICE["e"]
            t = gap0
            while t < gap1 - 0.3 and e[min(len(e) - 1, int(t / DT))] > 0.5:
                t += 0.05
            if gap1 - t >= 0.6:
                out_cards.append(("n", [], [t], t))
                print(f"notes {t:.2f}-{gap1:.2f} (singing {frac:.0%})")
    cards = out_cards
    last = max(c[2][-1] for c in cards)
    tail = 0.0  # seconds added after the clip for the "follow for more" card (song audio there is TikTok's outro)
    if getattr(mod, "END_CARD", True):
        cta = getattr(mod, "CTA_DUR", 2.4)
        ft = max(last + 0.9, length - cta)
        fr = singing(ft, length)
        if fr is not None and fr > 0.3:   # still singing at the end of the clip: never cover a lyric
            ft = length
        ft = min(ft, length)
        tail = max(0.0, ft + cta - length)
        tail = max(tail, getattr(mod, "MIN_TOTAL", 0) - length)  # minimum video length: end card stays up longer
        cards.append(("f", [], [ft], ft))
        print(f"CTA at {ft:.2f} (+{tail:.2f}s tail)")
    json.dump({"bpm": bpm, "cards": cards}, open(os.path.join(proj, "cards.json"), "w"), indent=0)

    sk_line = getattr(mod, "SKULL", None)
    if sk_line == 0:  # SKULL = 0: skull intro, ending exactly on the first lyric
        first = min(flat_t)
        sd = getattr(mod, "SKULL_DUR", None)  # skull only in the last SKULL_DUR s before the first lyric
        mod.SKULL_WINDOW = (max(0.0, first - 0.02 - sd) if sd else 0.0, first - 0.02)
        print("skull window", [round(float(x), 2) for x in mod.SKULL_WINDOW])
    elif isinstance(sk_line, int):  # SKULL = n: the skull eats the words right after lyric line n (1-based)
        lines_ = sorted({ri for ri, _ in words_all})
        ri = lines_[sk_line - 1]
        last = max(flat_t[k] for k, (r, _) in enumerate(words_all) if r == ri)
        nxt = min([flat_t[k] for k, (r, _) in enumerate(words_all) if r > ri], default=length - 0.5)
        end = nxt - 0.02
        mod.SKULL_WINDOW = (max(last + getattr(mod, "SKULL_GAP", 0.2), end - 32 / 30 / 1.4), end)  # sped up to fit
        print("skull window", [round(float(x), 2) for x in mod.SKULL_WINDOW])
    if sk_line == "break":  # skull eats the words in the first real break in the singing
        seq = sorted([c for c in cards if c[0] in "pxb"], key=lambda c: c[3])
        for a_, b_ in zip(seq, seq[1:]):
            free = a_[2][-1] + 0.45
            if b_[3] - free >= 0.9:
                end = b_[3] - 0.02
                mod.SKULL_WINDOW = (max(free, end - 41 / 30), end)
                print("skull window", [round(x, 2) for x in mod.SKULL_WINDOW])
                break
    if getattr(mod, "INTRO", None) and not hasattr(mod, "INTRO_DUR"):  # intro runs right up to the first lyric
        first_c = min(c[3] for c in cards if c[0] in "pxb")
        lead = getattr(mod, "INTRO_LEAD", None)  # intro lasts INTRO_LEAD s and ends INTRO_GAP s BEFORE the first lyric
        gap = getattr(mod, "INTRO_GAP", 0.2)     # user: the intro must be over before the first word is sung
        end_t = max(0.6, first_c - gap)
        if lead:
            mod.INTRO_START = max(0.0, end_t - lead)
            mod.INTRO_DUR = end_t - mod.INTRO_START
        else:
            mod.INTRO_DUR = end_t
    # final check: every pinned word is shown exactly at its pin (cards are what gets rendered)
    shown = [t for c in sorted(cards, key=lambda c: c[3]) if c[0] in "pxb" for t in c[2]]
    for k in pinned:
        if not any(abs(t - flat_t[k]) < 1e-6 for t in shown):
            raise SystemExit(f"pinned word {words_all[k][1]!r} is not shown at its pinned time")
    if os.environ.get("DRY"):  # timings only (cards.json), no render
        return
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    silent = os.path.join(proj, "_silent.mp4")
    typo.render(cards, mod, length + tail, beats, getattr(mod, "DROP", -1), silent, flip_beats=getattr(mod, "FLIP_BEATS", 2),
                flip_words=getattr(mod, "FLIP_WORDS", True), fast=True)
    outp = os.path.join(HERE, "output", mod.OUTPUT)
    if tail > 0:  # end card plays over the clip's last bars with the vocals taken out, fading away
        tl = min(length, max(tail, 1.0))
        fc = (f"[1:a]afade=t=in:d=0.03,afade=t=out:st={length - 0.08:.2f}:d=0.08[m];"
              f"[2:a]asplit[x][yb];[x]pan=stereo|c0=0.5*c0-0.5*c1|c1=0.5*c1-0.5*c0,highpass=f=160,volume=1.6[sd];"
              f"[yb]lowpass=f=160[bs];[sd][bs]amix=inputs=2:normalize=0,afade=t=in:d=0.08,"
              f"afade=t=out:st=0.2:d={max(0.5, tail - 0.2):.2f},apad,atrim=0:{tail:.2f}[t];[m][t]concat=n=2:v=0:a=1[a]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-ss", str(start), "-t", str(length), "-i", song,
                        "-ss", str(start + length - tl), "-t", str(tl), "-i", song, "-filter_complex", fc,
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-t", f"{length + tail:.2f}", "-movflags", "+faststart", outp], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-ss", str(start)] + (["-t", str(length)]) +
                       ["-i", song, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-af", f"afade=t=in:d=0.03,afade=t=out:st={max(0, length - 1.2):.2f}:d=1.2",
                        "-shortest", "-movflags", "+faststart", outp], check=True)
    os.remove(silent)
    print(outp)


if __name__ == "__main__":
    main()
