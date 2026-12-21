"""Script 8: THE SUMMIT ON THE SOFA (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('POSITIVE THINKING', 'CAN BACKFIRE')
OUTPUT = "343_Positive_Thinking_Can_Backfire_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He has summited Everest forty times. Without leaving the couch. But you know who does this with their goals? Most of us. Psychologist Gabriele Oettingen found that people who spent time vividly fantasising about success tended to put in less effort, and often did worse, than people who didn't. The brain gets a little taste of the reward early, and relaxes. The fix is called mental contrasting. Picture the dream, then picture exactly what will get in the way. 'I want the promotion, and I'll be tired after work.' Then plan for that. It's less cozy, but it gets you off the sofa. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 1, 'tag': 'THE SUMMIT'}, slam='HE FELT LIKE HE ALREADY CLIMBED IT.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
