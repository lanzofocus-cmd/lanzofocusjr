"""Script 10: THE KID PAID TO DRAW (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY REWARDS CAN', 'KILL YOUR MOTIVATION')
OUTPUT = "345_Why_Rewards_Can_Kill_Your_Motivation_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "She loved drawing. Then someone paid her for it. But you know who this happens to? Anyone who turns a passion into a job and loses it. In a 1973 study, preschoolers who liked drawing were told they'd get a certificate for it. Weeks later, those kids chose to draw less than kids who were never promised anything. The reward turned play into work. It's called the overjustification effect. It doesn't mean never get paid. It means when a reward becomes the reason, the joy can go. Protect one thing you do just because you want to. Follow LanzoFocus and become one percent better every day."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'coin'}, slam='WHAT CHANGED?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
