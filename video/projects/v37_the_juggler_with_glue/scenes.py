"""Script 37: THE JUGGLER WITH GLUE (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY SWITCHING TASKS LEAVES', 'YOUR BRAIN STICKY')
OUTPUT = "372_Why_Switching_Tasks_Leaves_Your_Brain_Sticky_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Every time he switches, a ball sticks to his hand. But you know who has this problem? Anyone with notifications on. Sophie Leroy, a business professor, found that when people switch from one task to another, part of their attention stays on the first one. She called it attention residue, and it makes the new task harder to do well, especially if the first was unfinished. It means a two-second glance at your phone can cost more than two seconds. So do one thing at a time. Finish a chunk, or write down where you stopped, then switch. Your mind isn't a machine with a button. It's a hand covered in glue. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'drain', 'meter': 'FOCUS'}, slam="WHAT'S STUCK TO YOU?")
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
