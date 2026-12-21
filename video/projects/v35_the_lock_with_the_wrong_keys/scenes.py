"""Script 35: THE LOCK WITH THE WRONG KEYS (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU ONLY LOOK', "FOR PROOF YOU'RE RIGHT")
OUTPUT = "370_Why_You_Only_Look_for_Proof_You_re_Right_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He is only trying the keys he expects to work. But you know who does the same with ideas? Everyone. In 1960, Peter Wason gave people three numbers, two, four, six, and asked them to guess the rule. Most tested examples that fit their guess, like eight, ten, twelve, and became very sure. They rarely tried something that could prove them wrong. The real rule was simply 'any increasing numbers'. It's called confirmation bias. We look for evidence for what we believe. So try to break your own idea. Ask, 'What would prove me wrong?' and then go looking. That's how real discoveries happen. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 4, 'tag': 'WHICH KEY?'}, slam='HE ONLY TRIES KEYS THAT FIT HIS IDEA.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
