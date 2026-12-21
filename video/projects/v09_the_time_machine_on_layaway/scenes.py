"""Script 9: THE TIME MACHINE ON LAYAWAY (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHAT WE REGRET MOST', 'AFTER YEARS PASS')
OUTPUT = "344_What_We_Regret_Most_After_Years_Pass_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He built a time machine to fix one thing. Not a mistake. A door he never opened. But you know who needs to hear this? The person who keeps saying 'maybe later.' Psychologists Tom Gilovich and Victoria Medvec found a pattern. In the short term, we regret the things we did. Over the long term, we tend to regret the things we didn't. The embarrassing text fades. The unasked question, the unfinished project, the missed chance, those linger. Not every inaction hurts, and some are just wistful. But if you're torn between trying and never knowing, remember how time edits regret. Open the door. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 3, 'leave': True, 'tag': 'THE DOOR'}, slam='SOME DOORS STAY OPEN.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
