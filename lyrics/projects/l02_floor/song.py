# ASTRÉ lyric edit #2  (word times read off the user's lyric video)
SOURCE = "source.mp4"
OUTPUT = "L02_Floor_16x9.mp4"
AUDIO_END = 19.50              # TikTok outro after this
BPM, BEAT0 = 84.7, 0.535
THEME = dict(dark="#430A09", light="#E6CFA0", accent=None)   # maroon + cream (Savage Love look)
# navy + red version: dark="#0A1A44", light="#F2333F"
INTRO_END = 2.6                # 0-5.5 s is instrumental: slow star, then ♪ ♪ ♪
STAR_SPIN = 100

LINES = [
    (2.60, "~"),
    (5.60, "deep in her EYES", [5.60, 5.80, 6.00, 6.30]),
    (7.55, "i think i see the FUTURE", [7.55, 7.68, 7.80, 7.90, 8.10, 8.30]),
    (8.85, "i REALIZE", [8.85, 9.20]),
    (10.90, "this is my last CHANCE", [10.90, 11.10, 11.40, 11.70, 12.00]),
    (12.70, "she took my ARM", [12.70, 12.90, 13.10, 13.25]),
    (14.70, "i don't know how it HAPPENED", [14.70, 14.80, 14.90, 15.10, 15.30, 15.55]),
    (16.40, "we took the FLOOR", [16.40, 16.60, 16.80, 17.10]),
    (17.25, "and she said", [17.25, 17.45, 17.70]),
    (19.50, None),
]
FOLLOW_LEN = 3.0
