# Kinetic-typography edit (burgundy/cream). "/" = new card, *WORD* = full-screen punch word.
STYLE = "burgundy"
FONT = "sans"
TITLE = "quiet comeback"
OUTPUT = "T01_Quiet_Comeback_16x9.mp4"
MUSIC = "twofaced"
LINES = [
    "this is / my *QUIET* *COMEBACK*",
    "no noise, / no announcement, / just work",
    "while they were / sleeping on me",
    "i was / *BUILDING*",
    "every early morning, / every *NO*",
    "made me / *STRONGER*",
    "so watch me / *NOW*",
]
DROP_LINE = 3
PAUSES = {i: 0.95 for i in range(7)} | {2: 1.3}
from typo import prep
SPOKEN, SPEC = prep(LINES)
