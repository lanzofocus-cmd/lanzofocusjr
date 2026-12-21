"""Script 25: THE LOCKED CALENDAR (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY DEADLINES YOU SET', 'YOURSELF ACTUALLY HELP')
OUTPUT = "360_Why_Deadlines_You_Set_Yourself_Actually_Help_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He tied himself to the chair. And it worked. But you know who does the opposite? Anyone who says, 'I'll do it eventually.' In a study at MIT, students had three papers to turn in. Some chose their own deadlines, some had one deadline at the end, and some had fixed, evenly spaced ones. The group that set their own did better than the one with only a final deadline. People do know they procrastinate, and they use deadlines to help. The fixed ones still did best. So if you can't get a boss, be your own. Pick dates, tell someone, make it costly to skip. Freedom, it turns out, isn't always the best motivator. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'clock'}, slam='HE TOOK HIS OWN FREEDOM.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
