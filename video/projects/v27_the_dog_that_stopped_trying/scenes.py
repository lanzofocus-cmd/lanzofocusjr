"""Script 27: THE DOG THAT STOPPED TRYING (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ("LEARNED HELPLESSNESS ISN'T", 'WHAT YOU THINK')
OUTPUT = "362_Learned_Helplessness_Isn_t_What_You_Think_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The door is open. And he won't walk through. But you know who stays? Anyone who has tried and failed too many times. In the sixties, researchers found that dogs who couldn't escape shocks later didn't try to escape even when they could. It was called learned helplessness. Decades later, the same scientists revised the theory: not helplessness learned, but passivity as the default, and control as the thing that's learned. It means when you feel stuck, your brain isn't broken. It hasn't yet had the proof that your actions matter. Give it proof. One small action that works, then another. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 1, 'tag': 'OPEN DOOR'}, slam='THE DOOR IS OPEN.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
