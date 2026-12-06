# ASTRÉ lyric edit #2 (even -> skull intro). Word times = first frame each word appears in the
# user's lyric video (measured at 30 fps), in source seconds.
SOURCE = "source.mp4"
OUTPUT = "L02_Shut_Up_and_Dance_16x9.mp4"
SONG_CREDIT = "Song name: Shut Up and Dance - WALK THE MOON"
AUDIO_START = 3.95             # keeps 1.68 s of the instrumental intro for the skull
AUDIO_END = 19.50              # TikTok outro after this
BPM, BEAT0 = 84.7, 0.535
INTRO = "skull"
INTRO_LEN = 41 / 30           # reference skull clip, frame for frame (1.37 s)

LINES = [
    (5.633, "deep in her EYES", [5.633, 5.833, 6.000, 6.200]),
    (7.567, "i think i see the FUTURE", [7.567, 7.633, 7.767, 7.900, 8.067, 8.333]),
    (8.867, "i REALIZE", [8.867, 9.200]),
    (10.867, "this is my last CHANCE", [10.867, 11.200, 11.433, 11.667, 11.967]),
    (12.800, "she took my ARM", [12.800, 12.900, 13.067, 13.233]),
    (14.700, "i don't know how it HAPPENED", [14.700, 14.767, 14.900, 15.133, 15.300, 15.500]),
    (16.433, "we took the FLOOR", [16.433, 16.633, 16.833, 17.067]),
    (17.233, "and she said", [17.233, 17.433, 17.667]),
    (19.50, None),
]
FOLLOW_LEN = 3.0
