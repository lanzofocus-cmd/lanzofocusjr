# Auto-built from the audio by tools/auto_spec.py (Whisper + wav2vec2 alignment + backtracked onsets).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio.wav")
END = 64.54
END_CARD = 61.54
END_TITLE = 'Beautiful Things - Benson Boone'
INTRO = {'kind': 'skull', 'end': 1.88}
BEATS = [0.19, 1.04, 1.9, 2.76, 3.62, 4.48, 5.34, 6.2, 7.06, 7.92, 8.78, 9.61, 10.5, 11.35, 12.21, 13.17, 14.09, 15.05, 15.91, 16.76, 17.62, 18.48, 19.34, 20.2, 21.06, 21.99, 22.78, 23.61, 24.5, 25.33, 26.19, 27.05, 27.91, 28.79, 29.63, 30.49, 31.35, 32.21, 33.07, 33.99, 34.85, 35.69, 36.52, 37.36, 38.2, 39.03, 39.89, 40.75, 41.61, 42.47, 43.33, 44.19, 45.05, 45.91, 46.76, 47.62, 48.48, 49.34, 50.18, 51.06, 51.9, 52.76, 53.61, 54.47, 55.33, 56.19, 57.05, 57.91, 58.77, 59.58, 60.49, 61.56]

SCREENS = [
    {'kind': 'phrase', 'words': [(2.08, [(2.08, 'please')])]},
    {'kind': 'big', 't': 3.84, 'word': 'STAY'},
    {'kind': 'phrase', 'words': [(6.16, 'I'), (6.38, 'want'), (6.64, 'you,'), (6.96, 'I'), (7.29, 'need'), (7.53, 'you,'), (7.8, 'oh')]},
    {'kind': 'big', 't': 8.1, 'word': [(8.1, 'GO'), (8.3, 'GOO'), (8.5, 'GOOD')]},
    {'kind': 'phrase', 'words': [(8.97, [(8.97, 'do'), (9.13, 'doo'), (9.29, 'dooo'), (9.45, 'doooo'), (9.61, "doooon't")])]},
    {'kind': 'big', 't': 10.7, 'word': [(10.7, 'TA'), (10.9, 'TAA'), (11.1, 'TAAA'), (11.3, 'TAAAA'), (11.5, 'TAAAAKE')]},
    {'kind': 'phrase', 'words': [(12.99, 'these'), (13.28, 'beautiful'), (13.74, 'things'), (14.12, 'that'), (14.61, "I've")]},
    {'kind': 'big', 't': 15.26, 'word': 'GOT'},
    {'kind': 'phrase', 'words': [(15.84, [(15.84, 'please')])]},
    {'kind': 'big', 't': 17.5, 'word': 'STAY'},
    {'kind': 'phrase', 'words': [(19.86, 'I'), (20.22, 'want'), (20.46, 'you,'), (20.86, 'I'), (21.01, 'need'), (21.3, 'you,'), (21.58, 'oh')]},
    {'kind': 'big', 't': 21.85, 'word': [(21.85, 'GO'), (22.05, 'GOO'), (22.25, 'GOOD')]},
    {'kind': 'phrase', 'words': [(22.7, [(22.7, 'do'), (22.86, 'doo'), (23.02, 'dooo'), (23.18, 'doooo'), (23.34, "doooon't")])]},
    {'kind': 'big', 't': 24.38, 'word': [(24.38, 'TA'), (24.58, 'TAA'), (24.78, 'TAAA'), (24.98, 'TAAAA'), (25.18, 'TAAAAKE')]},
    {'kind': 'phrase', 'words': [(26.7, 'these'), (27.06, 'beautiful'), (27.51, 'things'), (27.84, 'that'), (28.29, "I've")]},
    {'kind': 'big', 't': 28.44, 'word': [(28.44, 'GO'), (28.64, 'GOO'), (28.84, 'GOOO'), (29.04, 'GOOOT')]},
    {'kind': 'phrase', 'words': [(29.54, [(29.54, 'oh-oh-oh-oh,')]), (33.85, [(33.85, 'oh,')])]},
    {'kind': 'big', 't': 35.14, 'word': 'OH'},
    {'kind': 'phrase', 'words': [(36.45, [(36.45, 'please')]), (38.11, [(38.11, 'do'), (38.27, 'doo'), (38.43, 'dooo'), (38.59, "dooon't")])]},
    {'kind': 'big', 't': 39.03, 'word': [(39.03, 'TA'), (39.23, 'TAA'), (39.43, 'TAAA'), (39.63, 'TAAAA'), (39.83, 'TAAAAKE')]},
    {'kind': 'phrase', 'words': [(41.67, 'I'), (41.88, 'found'), (42.15, 'my'), (42.41, [(42.41, 'mi'), (42.57, 'mii'), (42.73, 'miind,')]), (43.09, "I'm"), (43.6, "feelin'")]},
    {'kind': 'big', 't': 44.03, 'word': [(44.03, 'SA'), (44.23, 'SAA'), (44.43, 'SAANE')]},
    {'kind': 'phrase', 'words': [(44.99, "it's"), (45.3, 'been'), (45.67, 'a'), (45.72, 'while,'), (46.21, 'but'), (46.42, "I'm"), (46.71, 'finding'), (47.14, 'my')]},
    {'kind': 'big', 't': 47.58, 'word': 'FAITH'},
    {'kind': 'phrase', 'words': [(48.27, 'if'), (48.52, [(48.52, "everything's")]), (49.28, 'good'), (49.67, 'and'), (49.77, "it's"), (50.16, 'great')]},
    {'kind': 'phrase', 'words': [(50.47, 'why'), (50.77, 'do'), (50.99, 'I'), (51.33, 'sit'), (51.69, 'and'), (51.92, 'wait'), (52.13, "'til"), (52.43, "it's")]},
    {'kind': 'big', 't': 52.67, 'word': [(52.67, 'GO'), (52.87, 'GOO'), (53.07, 'GOOO'), (53.27, 'GOOOO'), (53.47, 'GOOOONE?')]},
    {'kind': 'phrase', 'words': [(54.67, 'oh,'), (54.83, "I'll"), (55.26, 'tell'), (55.61, 'ya,'), (55.93, 'I'), (56.19, 'know'), (56.77, "I've"), (57.28, 'got')]},
    {'kind': 'big', 't': 57.59, 'word': 'ENOUGH'},
    {'kind': 'phrase', 'words': [(58.81, "I've"), (58.97, 'got'), (59.51, [(59.51, 'peace')]), (60.25, 'and'), (60.41, "I've"), (60.69, 'got'), (61.13, 'love')]},
]
HANDLES = [(9.32, 4), (23.05, 12), (43.79, 20)]
