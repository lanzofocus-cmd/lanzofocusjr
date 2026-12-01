# Kinetic-typography edit (white/black). Only watermark: the signature bottom left.
STYLE = "mono"
TITLE = "before it winds down"
WATERMARK = "lanzowavvvv_"
OUTPUT = "T03_Before_It_Winds_Down_16x9.mp4"
MUSIC = "twofaced"
LINES = [
    "before it / all winds down / into memories",
    "do the thing / you're scared of",
    "call them / back",
    "say it / while you still can",
    "because one day / it's all just / memories",
    "make them / worth it",
]
DROP_LINE = 4
PAUSES = {i: 1.0 for i in range(6)} | {3: 1.4}
from typo import prep
SPOKEN, SPEC = prep(LINES)
