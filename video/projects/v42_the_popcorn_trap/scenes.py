"""Script 42: THE POPCORN TRAP (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE THIRD OPTION', 'IS A TRICK')
OUTPUT = "377_The_Third_Option_Is_a_Trick_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He wanted a small popcorn. He left with a bucket. But you know who set that trap? Whoever designed the menu. Behavioral economist Dan Ariely described a classic example. Add a third option that's clearly worse, a decoy, and people shift toward the option that looks like a better deal next to it. The medium isn't there to be bought. It's there to make the large look smart. It's called the decoy effect. We rarely judge things on their own. We judge by comparison. So when a deal feels great, cover up the decoy and ask: would I choose this if it were the only option? Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 3, 'tag': 'PICK ONE'}, slam='WHO CHOSE FOR HIM?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
