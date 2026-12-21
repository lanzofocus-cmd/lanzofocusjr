"""Script 30: THE SWAPPED CLERK (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ("YOU DON'T SEE AS", 'MUCH AS YOU THINK')
OUTPUT = "365_You_Don_t_See_as_Much_as_You_Think_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The person asking for directions was replaced. And the stranger never noticed. But you know who thinks they notice everything? You. In a real street experiment, a researcher stopped pedestrians and asked for directions. In the middle of the conversation, two workers carried a door between them, and a different researcher took the first one's place. Many people carried on talking, without noticing. It's called change blindness. Our brain doesn't record the scene like a camera. It keeps the gist and fills in the rest. So be humble about what you remember seeing, in arguments, in witness stories, in your own life. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='crowd', params={'prop': 'box'}, slam='WAIT… WHO IS THAT?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
