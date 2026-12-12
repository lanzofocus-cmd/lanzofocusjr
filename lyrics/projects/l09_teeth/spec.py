# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 30.06
END_CARD = 27.06
END_TITLE = 'Teeth - 5 Seconds of Summer'
INTRO = {'kind': 'star', 'end': 1.68}
BEATS = [0.39, 1.18, 1.97, 2.81, 3.62, 4.41, 5.2, 5.99, 6.78, 7.57, 8.36, 9.15, 9.94, 10.73, 11.52, 12.31, 13.12, 13.93, 14.91, 15.7, 16.49, 17.28, 18.04, 18.83, 19.64, 20.41, 21.2, 21.97, 22.78, 23.57, 24.33, 25.12, 25.91, 26.77, 27.63]

SCREENS = [
    {'kind': 'phrase', 'words': [(1.88, 'call'), (2.12, 'me'), (2.36, 'in'), (2.51, 'the'), (2.69, [(2.69, 'mo'), (2.85, 'moo'), (3.01, 'moorning')]), (3.47, 'to')]},
    {'kind': 'big', 't': 3.89, 'word': 'APOLOGISE'},
    {'kind': 'phrase', 'words': [(5.05, [(5.05, 'every')]), (5.98, 'little'), (6.26, 'lie'), (6.46, 'gives'), (6.63, 'me')]},
    {'kind': 'big', 't': 6.89, 'word': [(6.89, 'BU'), (7.09, 'BUU'), (7.29, 'BUUU'), (7.49, 'BUUUU'), (7.69, 'BUUUUTTERFLIES')]},
    {'kind': 'phrase', 'words': [(8.19, 'something'), (8.78, 'in'), (9.0, 'the'), (9.14, 'way'), (9.34, "you're"), (9.53, 'looking'), (9.75, 'through'), (9.99, 'my')]},
    {'kind': 'big', 't': 10.44, 'word': 'EYES'},
    {'kind': 'phrase', 'words': [(11.13, "don't"), (11.33, 'know'), (11.55, 'if'), (12.0, "I'm"), (12.12, 'gonna'), (12.52, 'make'), (12.8, 'it'), (13.06, 'out')]},
    {'kind': 'big', 't': 13.49, 'word': 'ALIVE'},
    {'kind': 'phrase', 'words': [(14.46, 'fight'), (14.81, 'so'), (15.2, 'dirty'), (15.66, 'but'), (15.88, 'your'), (16.06, "love's"), (16.39, 'so')]},
    {'kind': 'big', 't': 16.75, 'word': 'SWEET'},
    {'kind': 'phrase', 'words': [(17.59, 'talk'), (18.0, 'so'), (18.4, 'pretty'), (18.8, 'but'), (19.01, 'your'), (19.33, 'heart'), (19.52, 'got')]},
    {'kind': 'big', 't': 19.91, 'word': 'TEETH'},
    {'kind': 'phrase', 'words': [(20.83, 'late'), (21.13, 'night'), (21.48, 'devil'), (21.94, 'put'), (22.15, 'your'), (22.43, 'hands'), (22.83, 'on'), (23.13, [(23.13, 'me')])]},
    {'kind': 'phrase', 'words': [(23.89, 'and'), (24.3, 'never'), (24.71, 'ever')]},
    {'kind': 'big', 't': 25.3, 'word': 'EVER'},
    {'kind': 'phrase', 'words': [(26.26, 'let'), (26.62, 'go')]},
]
HANDLES = [(10.19, 4), (16.55, 8), (23.47, 12)]

# kick colour flips (tools/kicks.py)
DROP = 13.9
KICKS = [13.92, 14.135, 14.35, 14.884, 15.279, 15.668, 16.062, 16.562, 17.386, 18.024, 18.413, 18.808, 19.203, 19.429, 19.76, 20.486, 21.159, 21.554, 21.949, 22.338, 22.57, 23.353, 23.684, 24.3, 24.694, 25.083, 25.478, 25.699]
AUDIO_CUT = 27.200
