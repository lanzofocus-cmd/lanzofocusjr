# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 19.88
END_CARD = 17.61
END_TITLE = 'Perfect - Ed Sheeran'
INTRO = {'kind': 'star', 'end': 0.49}
BEATS = [0.23, 1.0, 1.9, 2.86, 3.81, 4.76, 5.71, 6.66, 7.62, 8.54, 9.5, 10.45, 11.4, 12.33, 13.28, 14.23, 15.19, 16.14, 17.07, 17.86]

SCREENS = [
    {'kind': 'phrase', 'words': [(0.69, 'oh,'), (0.86, [(0.86, 'li'), (1.02, 'lii'), (1.18, 'liii'), (1.34, "liiistenin'")]), (1.85, 'to'), (2.44, 'our'), (2.79, 'favourite')]},
    {'kind': 'big', 't': 3.43, 'word': 'SONG'},
    {'kind': 'phrase', 'words': [(4.08, 'I'), (4.37, 'have'), (4.68, [(4.68, 'faith')]), (5.38, 'in'), (5.63, 'what'), (6.27, 'I')]},
    {'kind': 'big', 't': 6.59, 'word': 'SEE'},
    {'kind': 'phrase', 'words': [(7.51, 'now'), (7.86, 'I'), (8.16, 'know'), (8.67, 'I'), (9.07, 'have')]},
    {'kind': 'big', 't': 9.43, 'word': 'MET'},
    {'kind': 'phrase', 'words': [(10.09, 'an'), (10.61, [(10.61, 'angel')]), (11.93, 'in')]},
    {'kind': 'big', 't': 12.33, 'word': [(12.33, 'PE'), (12.53, 'PEE'), (12.73, 'PEERSON')]},
    {'kind': 'phrase', 'words': [(13.28, 'and'), (13.9, [(13.9, 'she'), (14.06, 'shee'), (14.22, 'sheee'), (14.38, 'sheeee'), (14.54, 'sheeee')])]},
    {'kind': 'big', 't': 15.14, 'word': 'LOOKS'},
    {'kind': 'big', 't': 16.08, 'word': [(16.08, 'PER'), (16.3, 'PEER'), (16.52, 'PEEERFECT')]},
]
HANDLES = [(3.08, 0), (12.11, 6), (14.25, 8)]
AUDIO_CUT = 17.790

# kick colour flips (tools/kicks.py)
DROP = 0.5
KICKS = [0.621, 0.935, 2.827, 4.406, 6.618, 7.906, 8.197, 8.516, 10.408, 11.987, 12.237, 13.88, 14.199, 15.778, 16.091]
