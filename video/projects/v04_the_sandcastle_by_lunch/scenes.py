"""Script 4: THE SANDCASTLE BY LUNCH (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY EVERYTHING TAKES LONGER', 'THAN YOU PLAN')
OUTPUT = "339_Why_Everything_Takes_Longer_Than_You_Plan_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He thinks he'll finish by lunch. The tide thinks otherwise. But you know who plans like this? Everyone. Students in a famous study estimated their thesis would take about thirty-four days. It took about fifty-five. Only around one in three finished when they said they would. And even their worst-case guess, the one where everything goes wrong, was still too short. Psychologists call it the planning fallacy. We picture the perfect version of the task and forget the delays that always show up. The fix is simple: look at how long similar things really took you before, and add time. Not because you're lazy, but because the tide always comes. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'BACK BY LUNCH'}, slam='WATCH THIS')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
