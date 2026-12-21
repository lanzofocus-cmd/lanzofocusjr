"""Script 5: THE GIANT MARSHMALLOW (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE MARSHMALLOW TEST', 'WAS MISUNDERSTOOD')
OUTPUT = "340_The_Marshmallow_Test_Was_Misunderstood_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "You've heard this one. Wait fifteen minutes, get two marshmallows, and you'll succeed in life. But you know who left something out? The story. A later study followed over nine hundred kids, more varied than the original group. And the link between waiting and later success was much smaller. After accounting for family background and early skills, it shrank by about two thirds. Waiting wasn't a magic trait. It also depended on whether the kid believed the grown-up would deliver. Stable homes make waiting rational. So if you've been calling yourself weak for caving, ask a better question. Not 'what's wrong with me?' But 'what does my environment make easy?' Change that. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 2, 'tag': 'WAIT 15 MIN'}, slam='WOULD YOU WAIT?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
