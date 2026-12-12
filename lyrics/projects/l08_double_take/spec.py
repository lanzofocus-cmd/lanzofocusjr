# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 41.83
END_CARD = 38.83
END_TITLE = 'Double Take - dhruv'
INTRO = {'kind': 'skull', 'end': 3.4}
BEATS = [0.63, 1.18, 1.74, 2.28, 2.81, 3.37, 3.92, 4.48, 5.02, 5.57, 6.13, 6.69, 7.22, 7.78, 8.34, 8.89, 9.43, 9.98, 10.54, 11.1, 11.63, 12.19, 12.72, 13.28, 13.84, 14.4, 14.95, 15.49, 16.02, 16.58, 17.14, 17.69, 18.23, 18.78, 19.34, 19.9, 20.43, 20.99, 21.55, 22.11, 22.64, 23.2, 23.75, 24.31, 24.85, 25.4, 25.94, 26.49, 27.05, 27.61, 28.14, 28.7, 29.26, 29.81, 30.35, 30.91, 31.44, 32.0, 32.55, 33.11, 33.65, 34.2, 34.76, 35.29, 35.85, 36.41, 36.97, 37.5, 38.06, 38.61, 39.17]

SCREENS = [
    {'kind': 'phrase', 'words': [(3.6, 'and'), (3.88, 'I'), (4.21, 'pretend'), (4.77, "I'm"), (5.02, 'happy'), (5.56, 'for'), (5.91, 'you')]},
    {'kind': 'phrase', 'words': [(6.09, 'when'), (6.46, 'you'), (6.66, 'find'), (6.9, 'some'), (7.2, 'dude'), (7.54, 'to'), (7.69, 'take')]},
    {'kind': 'big', 't': 8.16, 'word': [(8.16, 'HO'), (8.36, 'HOO'), (8.56, 'HOOME')]},
    {'kind': 'phrase', 'words': [(9.1, 'but'), (9.44, 'I'), (9.67, "won't")]},
    {'kind': 'big', 't': 9.94, 'word': [(9.94, 'DE'), (10.14, 'DEE'), (10.34, 'DEEE'), (10.54, 'DEEEE'), (10.74, 'DEEEENY')]},
    {'kind': 'phrase', 'words': [(11.58, 'that')]},
    {'kind': 'phrase', 'words': [(12.21, 'in'), (12.42, 'the'), (12.71, 'midst'), (13.13, 'of'), (13.26, 'the')]},
    {'kind': 'big', 't': 13.85, 'word': 'CROWDS'},
    {'kind': 'phrase', 'words': [(14.45, 'in'), (14.66, 'the'), (14.89, 'shapes'), (15.26, 'in'), (15.46, 'the')]},
    {'kind': 'big', 't': 16.03, 'word': 'CLOUDS'},
    {'kind': 'phrase', 'words': [(16.55, 'I'), (16.82, "don't"), (17.11, 'see')]},
    {'kind': 'big', 't': 17.39, 'word': [(17.39, 'NO'), (17.59, 'NOO'), (17.79, 'NOOBODY')]},
    {'kind': 'phrase', 'words': [(18.21, 'but'), (18.76, [(18.76, 'you')])]},
    {'kind': 'phrase', 'words': [(21.03, 'in'), (21.21, 'my')]},
    {'kind': 'big', 't': 21.5, 'word': [(21.5, 'RO'), (21.7, 'ROO'), (21.9, 'ROOO'), (22.1, 'ROOOSE-TINTED')]},
    {'kind': 'phrase', 'words': [(22.63, 'dreams')]},
    {'kind': 'phrase', 'words': [(23.13, 'wrinkled'), (23.67, 'silk'), (23.99, 'on'), (24.23, 'my')]},
    {'kind': 'big', 't': 24.81, 'word': 'SHEETS'},
    {'kind': 'phrase', 'words': [(25.41, 'I'), (25.61, "don't"), (25.91, 'see')]},
    {'kind': 'big', 't': 26.17, 'word': [(26.17, 'NO'), (26.37, 'NOO'), (26.57, 'NOOBODY')]},
    {'kind': 'phrase', 'words': [(27.02, 'but'), (27.57, [(27.57, 'you')])]},
    {'kind': 'phrase', 'words': [(30.32, 'boy,'), (30.6, 'you'), (30.72, 'got'), (30.95, 'me'), (31.17, 'hooked'), (31.5, [(31.5, 'on'), (31.65, 'onto')]), (31.96, [(31.96, 'some'), (32.08, 'something')])]},
    {'kind': 'phrase', 'words': [(32.22, 'who'), (32.51, 'could'), (32.92, 'say'), (33.17, 'that'), (33.31, 'they'), (33.63, 'saw'), (33.94, 'us')]},
    {'kind': 'big', 't': 34.14, 'word': 'COMING?'},
    {'kind': 'phrase', 'words': [(34.73, 'tell'), (35.13, [(35.13, 'me')])]},
    {'kind': 'phrase', 'words': [(36.37, 'do'), (36.68, 'you'), (36.96, 'feel'), (37.47, 'the')]},
    {'kind': 'big', 't': 38.03, 'word': 'LOVE?'},
]
HANDLES = [(7.9, 1), (19.11, 12), (35.48, 24)]

# kick colour flips (tools/kicks.py)
DROP = 2.2
KICKS = [2.229, 3.059, 3.884, 4.714, 6.641, 8.284, 8.562, 9.114, 11.041, 11.865, 12.696, 12.963, 13.514, 15.447, 17.096, 17.374, 17.926, 19.847, 20.677, 21.496, 22.326, 24.253, 25.902, 26.186, 28.653, 30.302, 30.581, 31.132, 33.059, 34.714, 34.987, 35.538, 37.465, 38.296]
AUDIO_CUT = 39.110
