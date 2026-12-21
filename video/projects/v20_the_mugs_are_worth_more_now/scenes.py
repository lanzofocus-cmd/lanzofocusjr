"""Script 20: THE MUGS ARE WORTH MORE NOW (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU OVERVALUE', 'EVERYTHING YOU OWN')
OUTPUT = "355_Why_You_Overvalue_Everything_You_Own_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "It's the same mug. But when it's his, it's priceless. And you know who has this bias too? Anyone who has ever found it hard to throw something out. In an experiment, half the people were given a mug and asked what they'd sell it for. The others were asked what they'd pay. Owners wanted roughly twice as much. Nothing about the mug changed. Only the ownership. It's called the endowment effect. Once something is ours, giving it up feels like a loss. So when you're stuck with clutter, an old idea, or a belief, ask, 'If I didn't own this, would I pay for it?' That question is a decluttering tool. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'mug'}, slam='SAME MUG. DIFFERENT OWNER.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
