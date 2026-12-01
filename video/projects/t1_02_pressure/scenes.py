# Kinetic-typography edit (burgundy/cream, serif). "/" = new card, *WORD* = full-screen punch word.
STYLE = "burgundy"
FONT = "serif"
TITLE = "made under pressure"
OUTPUT = "T02_Made_Under_Pressure_16x9.mp4"
MUSIC = "vyzee"
LINES = [
    "luckily, / luckily, / i stopped waiting",
    "for the / perfect moment",
    "the pressure / made me a *DIAMOND*",
    "i don't need / *MORE* *TIME*",
    "as long as / i keep / showing up",
    "it's *MY* *TURN* / now",
]
DROP_LINE = 2
PAUSES = {i: 1.0 for i in range(6)} | {1: 1.3}
from typo import prep
SPOKEN, SPEC = prep(LINES)
