"""Script 48: THE GENIUS ROBOT WHO WOULDN'T TRY (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('PRAISING TALENT', 'CAN BACKFIRE')
OUTPUT = "383_Praising_Talent_Can_Backfire_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The genius took the easy puzzle. The kid took the hard one. But you know who each of them was raised to be? In a study by Claudia Mueller and Carol Dweck, kids were praised either for being smart, or for trying hard. The kids praised for being smart later chose easier puzzles and did worse after a failure. The kids praised for effort took on harder challenges. It's not a magic trick, and later research shows mindset programs have small effects on average. But the principle is simple. Praise the process, the strategy, the persistence. And the next time you win, say 'I worked hard,' not 'I'm a genius.' Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 2, 'tag': 'EASY / HARD'}, slam='WHO LEARNED?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
