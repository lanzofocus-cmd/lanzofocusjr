"""Script 32: THE ENDLESS GIFT ROOM (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY GETTING WHAT YOU', 'WANT STOPS FEELING GOOD')
OUTPUT = "367_Why_Getting_What_You_Want_Stops_Feeling_Good_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He opened a mansion. And barely smiled. But you know who wants one more thing to finally feel happy? Most of us. Psychologists call it hedonic adaptation: we get used to our new normal. A famous 1970s study compared lottery winners with other people and found winners weren't clearly happier afterwards. That study was small and has been debated. But the broader pattern, that we adjust to both good and bad changes, shows up again and again. It means the next purchase won't fix it. But it also means bad times fade. Spend on experiences, notice what you have, and don't confuse wanting with needing. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'coin'}, slam='JOY: 100… 60… 30…')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
