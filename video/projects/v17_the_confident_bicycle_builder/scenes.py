"""Script 17: THE CONFIDENT BICYCLE BUILDER (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('YOU UNDERSTAND LESS', 'THAN YOU THINK')
OUTPUT = "352_You_Understand_Less_Than_You_Think_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He knows exactly how a bicycle works. He just can't draw one. But you know who believes they understand things they don't? All of us. Researchers asked people how well they understood ordinary things, like a zipper, a toilet, a bicycle. People said, pretty well. Then they were asked to explain it, step by step. Suddenly their confidence dropped. It's called the illusion of explanatory depth. Familiarity feels like understanding. So before you argue about something, explain how it works out loud, from the start. You'll either learn something, or find out you were never as sure as you thought. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'I KNOW HOW'}, slam='CONFIDENCE: 100%.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
