"""Script 31: THE JAM TABLE (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('TOO MANY CHOICES', 'CAN FREEZE YOU')
OUTPUT = "366_Too_Many_Choices_Can_Freeze_You_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "One aisle had a thousand jams. He left with none. But you know who does this with big decisions? You. In a famous supermarket study, a table with twenty-four jams drew more shoppers than a table with six. But far fewer of them bought anything. More options felt exciting, and then paralyzing. Later research found this doesn't always happen, it depends on how clear your goal is. So when you're stuck, don't search harder. Shrink the list. Choose a rule, like 'the first one that meets three needs.' Done is better than perfect, and fewer options might be the real upgrade. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 5, 'tag': 'CHOOSE'}, slam='WHICH ONE DID HE BUY?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
