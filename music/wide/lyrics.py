#!/usr/bin/env python3
"""Auto-transcribe a song's vocals into word-timed lyrics (lyrics.json) with faster-whisper.

  pip install faster-whisper            (first time; the model downloads from huggingface)
  python3 wide/lyrics.py projects/<name> [model]     default model: small

Writes projects/<name>/lyrics.json: [{"start", "end", "words": [[start, end, text], ...]}, ...] in video time.
Edit the file by hand to fix misheard words; render_wide.py uses it when present (else floating notes).
Instrumentals give no lines (low-confidence / no-speech segments are dropped).
"""
import json, os, re, subprocess, sys
import numpy as np
from faster_whisper import WhisperModel

JUNK = re.compile(r'(thank you|thanks for watching|subscribe|amara\.org|♪|\.\.\.$)', re.I)
CENSOR = {'fuck': 'f**k', 'fucking': 'f**king', 'fucked': 'f**ked', 'shit': 'sh*t', 'bitch': 'b*tch', 'bitches': 'b*tches',
          'dick': 'd**k', 'pussy': 'p***y', 'nigga': 'n***a', 'niggas': 'n***as', 'cum': 'c*m'}


def clean(w):
    core = re.sub(r'[^\w\']', '', w).lower()
    if core in CENSOR:
        return re.sub(re.escape(re.sub(r'[^\w\']', '', w)), CENSOR[core], w, flags=re.I)
    return w


def main():
    proj = sys.argv[1].rstrip('/')
    cfg = json.load(open(os.path.join(proj, 'config.json')))
    st, ln = float(cfg.get('musicStart', 0)), float(cfg['duration'])
    audio = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(st), '-t', str(ln), '-i', os.path.join(proj, cfg['music']),
                                          '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    model = WhisperModel(sys.argv[2] if len(sys.argv) > 2 else 'small', device='cpu', compute_type='int8', cpu_threads=4)
    segs, info = model.transcribe(audio, word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                                  language=cfg.get('lyricsLang'))
    lines = []
    for s in segs:
        words = []
        for w in (s.words or []):                       # glue sub-word pieces ("some" + "body") back together
            if not w.word.strip(): continue
            if words and not w.word.startswith(' ') and not words[-1].word.endswith(('-', ',')):
                words[-1] = type('Wd', (), dict(word=words[-1].word + w.word.strip(), start=words[-1].start, end=w.end))()
            else:
                words.append(w)
        if not words or s.avg_logprob < -1.0 or s.no_speech_prob > 0.85 or JUNK.search(s.text):
            print('drop', f'{s.start:.1f}', s.text.strip(), f'{s.avg_logprob:.2f}', f'{s.no_speech_prob:.2f}')
            continue
        # split long segments into lines of at most 7 words, breaking at pauses when possible
        cur = []
        for i, w in enumerate(words):
            cur.append([round(w.start, 3), round(w.end, 3), clean(w.word.strip())])
            gap = words[i + 1].start - w.end if i + 1 < len(words) else 9
            if len(cur) >= 7 or (len(cur) >= 3 and gap > 0.45) or i + 1 == len(words):
                lines.append(dict(start=cur[0][0], end=cur[-1][1], words=cur)); cur = []
    # drop exact repeats of a hallucinated line that fill silence
    out = [l for i, l in enumerate(lines) if not (i and ' '.join(w[2] for w in l['words']) == ' '.join(w[2] for w in lines[i - 1]['words'])
                                                     and l['start'] - lines[i - 1]['end'] > 3)]
    json.dump(out, open(os.path.join(proj, 'lyrics.json'), 'w'), indent=1, ensure_ascii=False)
    print(f'{os.path.basename(proj)}: {len(out)} lines ({info.language})')
    for l in out: print(f"  {l['start']:6.2f}  {' '.join(w[2] for w in l['words'])}")


if __name__ == '__main__':
    main()
