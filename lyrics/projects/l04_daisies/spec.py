# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.2
END_CARD = 11.83
END_TITLE = ''
INTRO = None
BEATS = [0.58, 1.16, 1.74, 2.35, 2.88, 3.46, 4.02, 4.6, 5.18, 5.76, 6.34, 6.9, 7.48, 8.03, 8.61, 9.2, 9.78, 10.36, 10.94, 11.52, 12.1]

SCREENS = [
    {'kind': 'phrase', 'words': [(0.31, 'just'), (0.56, 'wanna'), (0.89, 'be'), (1.17, 'care'), (1.6, 'free'), (2.25, 'lately,')]},
    {'kind': 'big', 't': 2.9, 'word': 'YEAH'},
    {'kind': 'phrase', 'words': [(3.67, 'just'), (4.13, 'kicking'), (4.39, 'up')]},
    {'kind': 'big', 't': 4.53, 'word': 'DAISIES'},
    {'kind': 'phrase', 'words': [(5.46, 'got'), (5.77, 'one'), (6.04, 'too'), (6.44, 'many'), (6.64, 'quarters'), (6.93, 'in'), (7.01, [(7.01, 'my')]), (7.71, 'pockets')]},
    {'kind': 'phrase', 'words': [(8.07, "count'em"), (8.27, 'like'), (8.45, 'the'), (8.57, 'four-leaf'), (8.93, 'clovers'), (9.18, 'in'), (9.32, 'my')]},
    {'kind': 'big', 't': 9.51, 'word': [(9.51, 'LO'), (9.71, 'LOO'), (9.91, 'LOOCKET')]},
    {'kind': 'phrase', 'words': [(10.42, 'untied'), (10.78, [(10.78, 'la'), (10.94, 'laa'), (11.1, 'laaces')]), (11.54, 'yeah')]},
]
HANDLES = [(2.54, 0), (7.87, 4)]

# kick colour flips (tools/kicks.py)
DROP = 1.1
KICKS = [1.126, 1.985, 2.572, 3.425, 4.284, 4.87, 5.724, 6.583, 7.587, 8.022, 8.887, 9.468, 10.321, 11.186]
AUDIO_CUT = 11.800
