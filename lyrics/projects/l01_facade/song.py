# ASTRÉ lyric edit #1
# Source: the user's TikTok upload (song audio is taken from it, 0-33.5 s).
SOURCE = "source.mp4"          # copy of the uploaded video (not committed: see README)
OUTPUT = "L01_Facade_16x9.mp4"
SONG_CREDIT = "Song name: ???"  # fill in title - artist
AUDIO_END = 33.45              # song stops here in the source (TikTok outro after)
BPM, BEAT0 = 87.6, 0.30        # from onset autocorrelation

# Theme: "ice white + blood red"
THEME = dict(dark="#0B0B0E", light="#ECEFF5", accent="#FF1E3C")

INTRO_END = 0.95               # star intro fills the screen, then the first big word hits

# (start time, "line") ; a word in CAPS becomes a big word; "~" = instrumental (♪ ♪ ♪)
LINES = [
    (0.95, "SPECIAL"),
    (1.60, "i smile and shake my head"),
    (2.85, "i'll give them stories to tell friends"),
    (4.30, "about the things i said"),
    (5.55, "they tell me i'm so HUMBLE"),
    (6.95, "i say, \"i'm turning RED\""),
    (8.30, "they let me lie to them and"),
    (9.50, "don't feel like they've been MISLED"),
    (10.80, "they give so much to me"),
    (12.55, "i'm losing TOUCH, get me"),
    (14.00, "served on a silver PLATTER"),
    (15.00, "ask for seconds, they just let me"),
    (16.70, "~"),
    (17.80, "i'm lost in the FACADE"),
    (19.20, "six feet off the GROUND"),
    (20.20, "at all times, i think i'm feelin' ODD"),
    (22.00, "no matter what i make"),
    (23.30, "they never see MISTAKES"),
    (24.50, "makin' so much BREAD"),
    (25.70, "i don't care that they're just being FAKE"),
    (27.45, "they tell me they're BELOW me"),
    (28.90, "i act like i'm ABOVE"),
    (30.00, "the people blend TOGETHER"),
    (31.00, "but i would be LOST"),
    (32.00, "without their LOVE"),
    (33.30, None),             # end of lyrics -> follow card
]
FOLLOW_LEN = 3.2
