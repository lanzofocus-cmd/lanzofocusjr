"""Script 46: THE ASTRONAUT IN THE MIRROR (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('TALK TO YOURSELF LIKE', "YOU'RE SOMEONE ELSE")
OUTPUT = "381_Talk_to_Yourself_Like_You_re_Someone_Else_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He calmed himself down by talking to himself, like a stranger. But you know who needs to try it? You, before a big talk or a tough day. Psychologist Ethan Kross found that people who think about a stressful situation using their own name, or the word 'you', tend to feel less emotional about it and perform better, than people who use the word 'I'. It's called self-distancing. It gives you the perspective you'd give a friend. So instead of 'Why am I like this?' try, 'What would I tell her?' Say your name. Be the coach, not the contestant. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 1, 'tag': 'STAY CALM'}, slam='WHO SAID THAT?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
