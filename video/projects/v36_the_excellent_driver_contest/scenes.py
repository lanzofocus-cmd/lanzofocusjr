"""Script 36: THE EXCELLENT DRIVER CONTEST (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('MOST PEOPLE THINK', "THEY'RE ABOVE AVERAGE")
OUTPUT = "371_Most_People_Think_They_re_Above_Average_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Everyone here is above average. Which is impossible. But you know who believes it? Almost all of us. In the early eighties, researchers asked drivers to rate their skill compared to others. A large majority said they were better than the median. By definition, only half can be. It's called illusory superiority. It helps us feel confident, but it also keeps us from practicing, listening, and asking for feedback. The good news is that skilled people can still improve fastest, because they ask where they're weak. So don't ask yourself, 'Am I good?' Ask someone you trust: 'What's one thing I could do better?' Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='crowd', params={'prop': 'crown'}, slam="THAT'S NOT HOW AVERAGES WORK.")
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
