"""Script 41: THE UNPLUGGED TUG OF WAR (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY GROUPS TRY LESS', 'THAN YOU THINK')
OUTPUT = "376_Why_Groups_Try_Less_Than_You_Think_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Twenty men on the rope. But not twenty men pulling. But you know who loses effort in a group? Almost all of us. Over a century ago, a French engineer noticed that people pulling a rope together seemed to pull less than they did alone. Later experiments with clapping and shouting found the same: when your effort can't be measured, you ease off, often without noticing. It's called social loafing. It shrinks when each person has a clear role and sees their own results. So in your team or your class project, make the work visible and name an owner for each piece. And when you're the one holding back, grip the rope. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'THE TEAM'}, slam="WHO WASN'T PULLING?")
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
