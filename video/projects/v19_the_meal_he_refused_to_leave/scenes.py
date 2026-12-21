"""Script 19: THE MEAL HE REFUSED TO LEAVE (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE SUNK', 'COST TRAP')
OUTPUT = "354_The_Sunk_Cost_Trap_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "It tastes terrible. He paid two hundred dollars. So he finishes it. But you know who does this with jobs, projects, and relationships? Almost everyone. Economists call it the sunk cost fallacy: we keep investing because of what we've already spent, even when the future looks worse. In classic studies, people who paid more for tickets were more likely to keep using them, whether or not they enjoyed it. The money is already gone either way. The only question that matters is, from here, what's the best move? Sometimes it's to stay. Sometimes it's to walk out of the restaurant. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'mug'}, slam='WHY DOES HE KEEP GOING?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
