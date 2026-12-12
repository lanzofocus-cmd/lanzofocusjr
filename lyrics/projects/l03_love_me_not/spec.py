# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.2
END_CARD = 12.92
END_TITLE = "Love Me Not - Ravyn Lenae"
INTRO = None
BEATS = [0.14, 0.7, 1.23, 1.74, 2.25, 2.79, 3.3, 3.81, 4.34, 4.88, 5.39, 5.92, 6.43, 6.97, 7.48, 7.99, 8.5, 9.06, 9.57, 10.08, 10.59, 11.12, 11.63, 12.07, 12.54, 12.98]

SCREENS = [
    {'kind': 'phrase', 'words': [(0.06, [(0.06, 'co'), (0.22, 'coo'), (0.38, 'coonfused')])]},
    {'kind': 'big', 't': 0.89, 'word': [(0.89, 'BE'), (1.09, 'BEE'), (1.29, 'BEEE'), (1.49, 'BEEECAUSE')]},
    {'kind': 'phrase', 'words': [(2.0, "it's"), (2.25, 'not'), (2.41, 'like'), (3.02, "I'm")]},
    {'kind': 'big', 't': 3.13, 'word': [(3.13, 'FA'), (3.33, 'FAA'), (3.53, 'FAALLING')]},
    {'kind': 'phrase', 'words': [(4.1, 'in')]},
    {'kind': 'big', 't': 4.34, 'word': 'LOVE'},
    {'kind': 'phrase', 'words': [(4.76, 'I'), (4.95, 'just'), (5.27, 'want'), (5.7, 'you'), (6.17, 'to'), (6.22, 'do'), (6.88, 'me')]},
    {'kind': 'big', 't': 7.23, 'word': 'NO'},
    {'kind': 'phrase', 'words': [(7.66, [(7.66, 'goo'), (7.82, 'gooo'), (7.98, 'goooo'), (8.14, 'gooooo'), (8.3, 'goooood')])]},
    {'kind': 'phrase', 'words': [(10.29, 'you'), (10.34, 'look'), (10.97, 'like'), (11.41, 'you')]},
    {'kind': 'big', 't': 11.86, 'word': [(11.86, 'COU'), (12.06, 'COUU'), (12.26, 'COUULD')]},
]
HANDLES = [(0.41, 0), (8.01, 8), (11.61, 9)]

# kick colour flips (tools/kicks.py)
DROP = 0.1
KICKS = [0.134, 2.206, 3.007, 4.29, 6.385, 7.169, 8.475, 10.565, 11.372, 12.655]
AUDIO_CUT = 12.920
