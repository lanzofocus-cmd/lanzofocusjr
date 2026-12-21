"""Script 28: THE ONE-DOLLAR LIE (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU DEFEND THE', 'CHOICES YOU MADE')
OUTPUT = "363_Why_You_Defend_the_Choices_You_Made_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He told a lie for one dollar. And started believing it. But you know who does this? Everyone, daily. In a 1959 experiment, people did a painfully dull task, then were asked to tell the next person it was fun. Some got twenty dollars. Others got one. Later, the one-dollar group rated the task as more enjoyable. Why? With twenty dollars, they had a good reason to lie. With one, their brain had to fix the discomfort, so it changed the belief. It's called cognitive dissonance. We justify what we do. So watch out for the reasons you give for your choices. Some of them were made up after. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'coin'}, slam='HE LIED. THEN HE BELIEVED.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
