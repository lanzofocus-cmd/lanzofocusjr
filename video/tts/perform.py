"""Natural-sounding delivery on top of Kokoro (free, local).

Kokoro reads a whole line with one flat energy. This splits each line into sentences and phrases, voices every
phrase separately (so each gets its own pitch contour), then varies speed and pitch a little and joins the phrases
with natural pauses:
  - the first phrase of a sentence starts a touch faster, the last one lands slower;
  - questions and very short sentences slow down slightly;
  - tiny, deterministic speed/pitch jitter per phrase so it never sounds metronomic;
  - pauses: comma 0.07 s, dash/colon 0.14 s, ellipsis 0.28 s, sentence end 0.2 s.
Voices can be blended: voice="af_alloy:0.7,af_heart:0.3".
"""
import re, zlib
import numpy as np

_style_cache = {}


def get_voice(k, voice):
    if ":" not in voice and "," not in voice:
        return voice
    if voice not in _style_cache:
        parts = [p.split(":") for p in voice.split(",")]
        tot = sum(float(w) for _, w in parts)
        _style_cache[voice] = sum(float(w) / tot * k.get_voice_style(n) for n, w in parts)
    return _style_cache[voice]


def _trim(s, sr):
    idx = np.where(np.abs(s) > 0.012)[0]
    if len(idx):
        s = s[max(0, idx[0] - int(0.02 * sr)): idx[-1] + int(0.05 * sr)]
    return s


def _shift(s, pct):
    """Pitch (and a little duration) shift by resampling; |pct| is a couple of percent."""
    n = len(s)
    m = int(n / (1 + pct))
    return np.interp(np.linspace(0, n - 1, m), np.arange(n), s).astype(s.dtype)


def split_phrases(sentence):
    parts = re.split(r"(?<=[,;:—])\s+|(?<=—)", sentence)
    return [p.strip() for p in parts if p.strip()]


def perform(k, text, voice="af_alloy", speed=1.0, lang="en-us", jitter=0.03):
    v = get_voice(k, voice)
    sentences = re.split(r"(?<=[.?!…])\s+", text.strip().replace("...", "…"))
    out, sr = [], 24000
    for si, sent in enumerate(sentences):
        phrases = split_phrases(sent)
        n = len(phrases)
        for pi, ph in enumerate(phrases):
            seed = zlib.crc32(ph.encode()) % 1000 / 1000.0
            sp = speed
            if n > 1 and pi == 0:
                sp *= 1.04
            if pi == n - 1:
                sp *= 0.94 if n > 1 else 0.97
                if sent.rstrip().endswith("?"):
                    sp *= 0.96
            if len(sent.split()) <= 4:
                sp *= 0.95
            sp *= 1 + jitter * (seed * 2 - 1)
            s, sr = k.create(ph, voice=v, speed=sp, lang=lang)
            s = _trim(s, sr)
            s = _shift(s, 0.018 * (seed * 2 - 1))
            out.append(s)
            if pi < n - 1:
                last = ph.rstrip()[-1]
                gap = 0.14 if last in "—:" else 0.07
                out.append(np.zeros(int(gap * sr), dtype=s.dtype))
        if si < len(sentences) - 1:
            gap = 0.28 if sent.rstrip().endswith("…") else 0.2
            out.append(np.zeros(int(gap * sr), dtype=out[-1].dtype))
    return np.concatenate(out), sr
