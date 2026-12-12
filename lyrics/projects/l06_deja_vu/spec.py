# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 38.91
END_CARD = 35.91
END_TITLE = 'deja vu - Olivia Rodrigo'
INTRO = {'kind': 'skull', 'end': 3.22}
BEATS = [0.09, 0.88, 1.67, 2.41, 3.16, 3.9, 4.64, 5.36, 6.15, 6.94, 7.73, 8.5, 9.24, 9.98, 10.73, 11.47, 12.21, 12.96, 13.7, 14.44, 15.19, 15.88, 16.58, 17.28, 17.97, 18.69, 19.44, 20.18, 20.92, 21.66, 22.38, 23.13, 23.87, 24.61, 25.36, 26.1, 26.84, 27.59, 28.31, 29.05, 29.79, 30.53, 31.23, 31.93, 32.67, 33.41, 34.16, 34.9, 35.64, 36.39]

SCREENS = [
    {'kind': 'phrase', 'words': [(3.42, 'so'), (3.7, 'when'), (4.0, 'you'), (4.3, 'gonna')]},
    {'kind': 'big', 't': 4.95, 'word': [(4.95, 'TE'), (5.15, 'TEE'), (5.35, 'TEEE'), (5.55, 'TEEEE'), (5.75, 'TEEEELL')]},
    {'kind': 'phrase', 'words': [(6.28, [(6.28, 'he'), (6.44, 'hee'), (6.6, 'heee'), (6.76, 'heeee'), (6.92, 'heeeer')])]},
    {'kind': 'phrase', 'words': [(7.49, 'that'), (7.63, 'we'), (7.95, 'did'), (8.3, 'that')]},
    {'kind': 'big', 't': 8.69, 'word': 'TOO?'},
    {'kind': 'phrase', 'words': [(9.29, 'she'), (9.54, 'thinks'), (9.98, "it's")]},
    {'kind': 'big', 't': 10.35, 'word': [(10.35, 'SPE'), (10.55, 'SPEE'), (10.75, 'SPEEE'), (10.95, 'SPEEEE'), (11.15, 'SPEEEECIAL')]},
    {'kind': 'phrase', 'words': [(12.72, 'but'), (13.04, "it's"), (13.41, 'all')]},
    {'kind': 'big', 't': 13.63, 'word': 'REUSED'},
    {'kind': 'phrase', 'words': [(14.61, 'that'), (14.94, 'was'), (15.28, 'our')]},
    {'kind': 'big', 't': 15.49, 'word': 'PLACE'},
    {'kind': 'phrase', 'words': [(16.03, 'I'), (16.28, 'found'), (16.6, 'it')]},
    {'kind': 'big', 't': 16.75, 'word': 'FIRST'},
    {'kind': 'phrase', 'words': [(17.37, 'I'), (17.55, 'made'), (17.89, 'the')]},
    {'kind': 'big', 't': 18.08, 'word': 'JOKES'},
    {'kind': 'phrase', 'words': [(18.59, 'you'), (18.95, 'tell'), (19.28, 'to')]},
    {'kind': 'big', 't': 19.49, 'word': 'HER'},
    {'kind': 'phrase', 'words': [(19.9, 'when'), (20.29, "she's"), (20.64, 'with'), (20.98, [(20.98, 'you')])]},
    {'kind': 'phrase', 'words': [(23.38, 'do'), (23.63, 'you'), (23.87, 'get'), (24.2, 'deja')]},
    {'kind': 'big', 't': 24.86, 'word': 'VU'},
    {'kind': 'phrase', 'words': [(25.3, 'when'), (25.6, "she's"), (25.95, 'with'), (26.24, [(26.24, 'you?')])]},
    {'kind': 'phrase', 'words': [(28.66, 'do'), (28.9, 'you'), (29.12, 'get'), (29.48, 'deja')]},
    {'kind': 'big', 't': 29.88, 'word': 'VU?'},
    {'kind': 'phrase', 'words': [(30.32, [(30.32, 'ah')])]},
    {'kind': 'phrase', 'words': [(33.95, 'do'), (34.24, 'you'), (34.48, 'get'), (34.81, 'deja')]},
    {'kind': 'big', 't': 35.2, 'word': 'VU?'},
]
HANDLES = [(6.63, 2), (24.5, 18), (30.67, 23)]

# kick colour flips (tools/kicks.py)
DROP = None
KICKS = []
AUDIO_CUT = 35.960
