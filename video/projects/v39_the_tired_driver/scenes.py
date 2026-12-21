"""Script 39: THE TIRED DRIVER (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('BEING AWAKE TOO LONG', 'IS LIKE BEING DRUNK')
OUTPUT = "374_Being_Awake_Too_Long_Is_Like_Being_Drunk_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He hasn't had a drink. But his brain thinks he has. But you know who pushes through? People who take pride in sleeping less. In a study published in Nature, researchers tested people who had been awake for seventeen to nineteen hours. Their performance on a coordination task was comparable to someone with a blood alcohol level of about point-oh-five. And it got worse with more hours. Coffee helps you feel awake, but it doesn't make your reaction time normal. So if you want to be sharp tomorrow, the best productivity hack tonight is turning the screen off. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'drain', 'meter': 'ALERTNESS'}, slam='NO ALCOHOL. STILL IMPAIRED.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
