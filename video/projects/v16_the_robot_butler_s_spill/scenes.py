"""Script 16: THE ROBOT BUTLER'S SPILL (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY MISTAKES MAKE YOU', 'MORE LIKABLE (SOMETIMES)')
OUTPUT = "351_Why_Mistakes_Make_You_More_Likable_Sometimes_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Twelve perfect moves. And it was the spill that made them love him. But you know who is terrified of any flaw? Anyone trying to look flawless. In a 1966 experiment, people heard a recording of a very competent contestant, and a mediocre one. Some versions ended with the person spilling coffee. The competent one who spilled was rated the most likable of all. The mediocre one who spilled was rated the least. It's called the pratfall effect. A mistake can make a strong person feel human. It won't help if you haven't earned trust first, and the study was small. But next time you want to hide a stumble, remember that admitting one can bring people closer. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='crowd', params={'prop': 'crown'}, slam='PERFECT. BUT NOT LOVED.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
