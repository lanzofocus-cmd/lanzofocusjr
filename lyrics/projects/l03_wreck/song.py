# ASTRÉ lyric edit #3 (odd -> star intro). Word times read frame by frame from the uploaded lyric video.
# Word entry: sung time, or (time of the full word, hold end or None, [(time, "partial"), ...]):
#   partials show as "eve~" before the full word; a hold adds one last letter every 0.3 s, then "~".
SOURCE = "source.mp4"
OUTPUT = "L03_Wreck_16x9.mp4"
SONG_CREDIT = ""               # song name unknown: ask the user
AUDIO_START = 0.0
AUDIO_END = 29.75              # TikTok outro after this
BPM, BEAT0 = 99.4, 0.279
INTRO = "star"
INTRO_AUDIO = (0.0, 1.207)     # no instrumental before the vocals: two beats of the opening ...
INTRO_AUDIO_FX = "pan=stereo|c0=c0-c1|c1=c1-c0,volume=3,highpass=f=100"   # ... with the centre (voice) cancelled
INTRO_LEN = 1.45
LINES = [
    (0.47, "when evening FALLS", [0.47, (1.03, None, [(0.77, "eve")]), 1.37]),
    (2.23, "and i'm left there with my THOUGHTS", [2.23, 2.40, 2.57, 2.80, 3.07, 3.37, 3.70]),
    (4.50, "and the IMAGE", [4.50, 4.67, (5.07, None, [(4.87, "i")])]),
    (5.33, "of you being with someone ELSE",
     [5.33, 5.53, 5.77, 6.13, (6.57, None, [(6.33, "some")]), 6.77]),
    (6.97, "well it's eating me up INSIDE",
     [6.97, 7.17, (7.57, None, [(7.37, "eat")]), 7.73, 7.93, (9.03, 9.90, [(8.23, "in")])]),
    (9.97, "but we ran our COURSE", [9.97, 10.17, 10.37, 10.70, (10.93, 11.75)]),
    (11.80, "we pretended we're OK",
     [11.80, (12.43, None, [(11.97, "pre"), (12.17, "preten")]), 12.70, (13.33, None, [(13.00, "O")])]),
    (14.07, "now if we JUMP", [14.07, 14.23, 14.47, 14.70]),
    (14.93, "together at", [(15.20, None, [(14.93, "to")]), 15.47]),
    (16.07, "we can SWING", [16.07, 16.20, 16.30]),
    (16.47, "far away from the WRECK", [16.47, (16.93, None, [(16.73, "a")]), 17.13, 17.30, 17.47]),
    (17.93, "we made", [17.93, (18.55, 19.95)]),
    (20.23, "then only for a MINUTE",
     [20.23, (20.87, None, [(20.57, "on")]), 21.10, 21.50, (21.93, 23.30, [(21.77, "mi")])]),
    (24.00, "i want to change my MIND", [24.00, 24.10, 24.37, 24.63, 25.00, 25.33]),
    (26.50, "'cause this just DON'T", [26.50, 26.60, 26.90, 27.10]),
    (28.00, "feel right to me", [28.00, 28.25, 28.47, (28.83, 29.60)]),
    (29.75, None),
]
FOLLOW_LEN = 3.0
