"""Script 33: THE FORECAST THAT WAS WRONG (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('YOU ARE BAD AT', "PREDICTING HOW YOU'LL FEEL")
OUTPUT = "368_You_Are_Bad_at_Predicting_How_You_ll_Feel_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He forecast the worst storm of his life. It was a sunny day. But you know who does this? Everyone. Psychologist Daniel Gilbert and his colleagues found that people are bad at predicting how future events will feel. We overestimate how much and how long a promotion, a breakup, or a defeat will affect us. It's called the impact bias. Because we only imagine the event, not everything else that fills our days. So when a decision feels huge, remember: you'll be busy, you'll adapt, you'll laugh at something. That doesn't mean ignore it. It means don't let a forecast steer your life when the weather will change. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'THE STORM'}, slam='HE WAS SURE.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
