"""Script 45: THE ONE-SHOT BASKETBALL COURT (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY MIXED PRACTICE BEATS', 'REPEATING ONE THING')
OUTPUT = "380_Why_Mixed_Practice_Beats_Repeating_One_Thing_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He made a hundred shots in a row. She missed half of hers. But you know who won the game? In a study on learning math, students practised either one type of problem at a time, or a mix. During practice, the one-type group looked far better. A week later, on a test, the mixed group did much better. Mixing forces your brain to figure out which method to use, not just repeat it. It feels worse and it works better. So don't just repeat one skill until it feels smooth. Shuffle it with others. The struggle isn't a sign you're failing. It's the learning. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'coin'}, slam='THEN THE GAME STARTED.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
