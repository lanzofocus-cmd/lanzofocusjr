"""Script 22: THE WONKY CHAIR (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU LOVE WHAT YOU', "BUILD (EVEN IF IT'S BAD)")
OUTPUT = "357_Why_You_Love_What_You_Build_Even_If_It_s_Bad_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He built a chair that can't stand. And he thinks it's priceless. But you know who values their own work more than it deserves? All of us, and that's not always bad. In a set of experiments, people who assembled things themselves, like furniture or origami, valued them more than people who bought the same thing already built. The effort made it feel more valuable. It's called the IKEA effect. It's why homemade gifts matter, and why doing hard things makes them feel like yours. It's also why you should ask someone else to look at your work before you fall in love with it. Effort is love, but it isn't proof of quality. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'MY CHAIR'}, slam='WORTH IT?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
