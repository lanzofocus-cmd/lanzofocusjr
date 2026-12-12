# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 18.24
END_CARD = 15.24
END_TITLE = 'Kiss Me More - Doja Cat'
INTRO = None
BEATS = [0.12, 0.74, 1.32, 1.9, 2.51, 3.07, 3.67, 4.25, 4.83, 5.41, 6.01, 6.59, 7.17, 7.76, 8.36, 8.92, 9.52, 10.1, 10.68, 11.26, 11.87, 12.42, 13.03, 13.61, 14.16, 14.7, 15.23]

SCREENS = [
    {'kind': 'phrase', 'words': [(0.13, 'I'), (0.35, 'can'), (0.68, 'keep'), (1.1, 'a')]},
    {'kind': 'big', 't': 1.25, 'word': 'SECRET'},
    {'kind': 'phrase', 'words': [(1.85, [(1.85, 'ca'), (2.01, 'caa'), (2.17, 'caaa'), (2.33, 'caaaa'), (2.49, 'caaaan')])]},
    {'kind': 'phrase', 'words': [(3.3, [(3.3, 'you?')])]},
    {'kind': 'phrase', 'words': [(4.24, 'got'), (4.49, 'my'), (4.81, [(4.81, 'mi'), (4.97, 'mii'), (5.13, 'miind')]), (5.53, 'on'), (5.68, 'your')]},
    {'kind': 'big', 't': 5.95, 'word': [(5.95, 'BO'), (6.08, 'BOO'), (6.22, 'BOODY')]},
    {'kind': 'phrase', 'words': [(6.43, 'and'), (6.79, 'your'), (7.17, 'body'), (7.81, 'on'), (7.98, 'my')]},
    {'kind': 'big', 't': 8.31, 'word': 'MIND'},
    {'kind': 'phrase', 'words': [(8.95, 'got'), (9.22, 'a'), (9.49, 'taste'), (10.11, 'for'), (10.33, 'the')]},
    {'kind': 'big', 't': 10.67, 'word': 'CHERRY'},
    {'kind': 'phrase', 'words': [(11.37, 'I'), (11.51, 'just'), (11.8, 'need'), (12.32, 'to'), (12.43, 'take'), (12.82, 'a')]},
    {'kind': 'big', 't': 12.99, 'word': [(12.99, 'BI'), (13.19, 'BII'), (13.39, 'BIII'), (13.59, 'BIIII'), (13.79, 'BIIIITE')]},
]
HANDLES = [(2.2, 2), (3.65, 3)]

# kick colour flips (tools/kicks.py)
DROP = 0.05
KICKS = [0.122, 0.819, 1.295, 2.461, 3.146, 3.634, 4.406, 4.801, 5.555, 5.973, 6.554, 7.14, 7.837, 8.313, 8.998, 9.48, 10.176, 10.646, 11.819, 12.301, 12.504, 12.986, 13.688]
AUDIO_CUT = 15.160
