"""Script 14: THE CALENDAR THAT RESETS (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU RESTART ON MONDAYS', '(AND WHY IT FADES)')
OUTPUT = "349_Why_You_Restart_on_Mondays_And_Why_It_Fades_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He keeps starting over. And each time, it feels like it will work. But you know who does the same? You, every Monday, every first of the month. Researchers at the University of Pennsylvania found that people really do start more goals after what they call temporal landmarks: new weeks, new months, birthdays, new years. Gym visits and diet searches jump after them. It's called the fresh start effect. Because a new date feels like a new you, separate from the old failures. The catch is the boost fades. So use it, but don't wait for it. Pick a landmark, start small, and set a reminder for the week after, when the fresh feeling is gone. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'clock'}, slam='NEW YOU. NEW PAGE.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
