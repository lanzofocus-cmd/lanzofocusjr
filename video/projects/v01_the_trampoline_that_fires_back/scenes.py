"""Script 1: THE TRAMPOLINE THAT FIRES BACK (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('MOST PEOPLE BOUNCE BACK FROM', "HARD TIMES (HERE'S THE PROOF)")
OUTPUT = "336_Most_People_Bounce_Back_From_Hard_Times_Here_s_the_Proof_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He fired a rocket at a wall. And it came back. Because the wall was not a wall. It was a spring. The harder it was hit, the harder it returned. But you know who needs to come back like that? You. After the breakup. The failed exam. The year that broke you. Psychologist George Bonanno has spent decades tracking people after loss and potential trauma. And across many studies, the most common outcome was not collapse. It was resilience. On average, about two thirds of people kept functioning at a healthy level. Not because they felt nothing. Because people are built with more spring than they believe. Now, no one can perfectly predict who bounces back, and that part is still a mystery. But when your worst day tells you that you're finished, remember the trampoline. Follow LanzoFocus for daily ideas that help you become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt="gridrocket", params={'target': 'TRAMPOLINE'}, slam='WHY DID IT COME BACK?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
