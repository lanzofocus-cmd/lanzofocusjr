# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 17.33
END_CARD = 14.33
END_TITLE = 'La Manguera'
INTRO = None
BEATS = [4.39, 5.22, 6.06, 7.01, 7.85, 8.66, 9.5, 10.33, 11.15, 11.98, 12.82, 13.63, 14.49]

SCREENS = [
    {'kind': 'phrase', 'words': [(0.27, 'pásame'), (0.74, 'la'), (0.89, 'maldita'), (1.41, 'manguera')]},
    {'kind': 'phrase', 'words': [(1.78, 'sino'), (2.14, 'te'), (2.28, 'voy'), (2.42, 'a'), (2.47, 'hacer'), (2.74, 'lío')]},
    {'kind': 'phrase', 'words': [(3.12, 'aquí'), (3.3, 'mismo'), (3.6, '¿qué')]},
    {'kind': 'big', 't': 3.77, 'word': 'FUE?'},
    {'kind': 'phrase', 'words': [(5.7, 'la')]},
    {'kind': 'big', 't': 5.84, 'word': [(5.84, 'MA'), (6.04, 'MAA'), (6.24, 'MAAA'), (6.44, 'MAAAA'), (6.64, 'MAAAANGUERA')]},
    {'kind': 'phrase', 'words': [(7.46, 'pasa'), (7.95, 'la')]},
    {'kind': 'big', 't': 8.13, 'word': [(8.13, 'MA'), (8.33, 'MAA'), (8.53, 'MAAA'), (8.73, 'MAAAA'), (8.93, 'MAAAANGUERA')]},
    {'kind': 'phrase', 'words': [(9.67, 'pasa'), (10.15, 'la')]},
    {'kind': 'big', 't': 10.33, 'word': 'MANGUERA'},
    {'kind': 'phrase', 'words': [(10.77, [(10.77, 'si'), (10.93, 'sii'), (11.09, 'siii'), (11.25, 'siiii'), (11.41, 'siiiino')]), (11.88, 'te'), (12.05, 'bajo'), (12.31, 'con')]},
    {'kind': 'big', 't': 12.42, 'word': [(12.42, 'PRO'), (12.62, 'PROO'), (12.82, 'PROOO'), (13.02, 'PROOOO'), (13.22, 'PROOOOBLEMAS')]},
]
HANDLES = [(1.58, 0), (2.91, 1)]

# kick colour flips (tools/kicks.py)
DROP = 4.3
KICKS = [4.383, 4.928, 5.48, 6.031, 6.583, 7.134, 7.686, 8.231, 8.789, 9.34, 9.892, 10.443, 10.995, 11.54, 12.092, 12.643, 13.195, 13.746]
AUDIO_CUT = 14.450
