"""Script 3: THE MAN WHO DUG UP HIS SEED (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('HOW LONG DOES A', 'HABIT REALLY TAKE?')
OUTPUT = "338_How_Long_Does_a_Habit_Really_Take_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He keeps digging up the seed to see if it's growing. And every time he does, it's still just a seed. But you know who does exactly this? Anyone starting a habit. In a study at University College London, people picked a small daily behaviour, like drinking water with lunch, and researchers tracked how automatic it became. The average was 66 days to reach the peak. But it ranged hugely: from about 18 days to an estimated 254. Not twenty-one. Not a magic number. A range. And missing the odd day did not wreck it. So stop digging up the seed every morning to check if it worked. Water it, and give it its time. Follow LanzoFocus and become one percent better every day."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'seed'}, slam='CHECKING DAY 1, 2, 3…')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
