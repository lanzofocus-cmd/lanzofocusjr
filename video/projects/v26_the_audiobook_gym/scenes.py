"""Script 26: THE AUDIOBOOK GYM (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE TRICK THAT MAKES YOU', 'LOOK FORWARD TO THE GYM')
OUTPUT = "361_The_Trick_That_Makes_You_Look_Forward_to_the_Gym_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He's running from lava. And enjoying every step. But you know who needs a better reason to move? Most of us. Researchers at Wharton tried something called temptation bundling. They gave people audiobooks they were dying to hear, but only at the gym. Those people went more often than people without the rule. You pair the thing you should do with the thing you want. The show only while you fold laundry. The favorite playlist only when you walk. It doesn't solve everything, and the effect faded for some. But it's easier than willpower. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'rise', 'meter': 'FUN'}, slam="HE'S NOT RUNNING FOR THE FITNESS.")
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
