# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.2
END_CARD = 14.94
END_TITLE = 'Love Nwantiti - CKay'
INTRO = None
BEATS = [0.12, 0.7, 1.23, 1.79, 2.32, 2.9, 3.48, 4.06, 4.6, 5.15, 5.71, 6.25, 6.8, 7.29, 7.78, 8.31, 8.92, 9.45, 10.03, 10.57, 11.12, 11.68, 12.24, 12.79, 13.4, 13.93, 14.49, 15.0, 15.53]

SCREENS = [
    {'kind': 'phrase', 'words': [(0.45, 'you'), (0.6, 'are'), (0.79, 'like'), (1.02, 'the')]},
    {'kind': 'big', 't': 1.18, 'word': 'OXYGEN'},
    {'kind': 'phrase', 'words': [(1.74, 'I'), (1.9, 'need'), (2.24, 'to')]},
    {'kind': 'big', 't': 2.5, 'word': [(2.5, 'SU'), (2.7, 'SUU'), (2.9, 'SUURVIVE')]},
    {'kind': 'phrase', 'words': [(3.49, "I'll"), (3.81, 'be')]},
    {'kind': 'big', 't': 4.23, 'word': [(4.23, 'HO'), (4.43, 'HOO'), (4.63, 'HOOO'), (4.83, 'HOOOO'), (5.03, 'HOOOONEST')]},
    {'kind': 'phrase', 'words': [(5.7, 'your'), (6.26, 'loving'), (6.8, 'dey'), (7.17, [(7.17, 'to'), (7.5, 'too'), (7.88, 'tori')])]},
    {'kind': 'big', 't': 8.35, 'word': 'ME'},
    {'kind': 'phrase', 'words': [(8.85, [(8.85, "I'm")]), (9.77, 'so')]},
    {'kind': 'big', 't': 10.33, 'word': 'OBSESSED'},
    {'kind': 'phrase', 'words': [(11.56, 'I'), (11.7, 'want'), (12.13, 'to'), (12.72, 'chop'), (13.2, 'your')]},
    {'kind': 'big', 't': 13.76, 'word': [(13.76, 'NKWO'), (13.96, 'NKWOO'), (14.16, 'NKWOOO'), (14.36, 'NKWOOOBI')]},
]
HANDLES = [(4.0, 4), (8.57, 8), (13.45, 11)]

# kick colour flips (tools/kicks.py)
DROP = 0.0
KICKS = [0.435, 0.819, 1.178, 1.927, 2.136, 2.688, 3.431, 3.814, 4.174, 4.928, 5.671, 6.42, 6.798, 7.163, 7.918, 8.133, 8.655, 9.404, 9.793, 10.159, 10.902, 11.656, 12.394, 12.783, 13.148, 13.891, 14.112, 14.634]
AUDIO_CUT = 15.100
