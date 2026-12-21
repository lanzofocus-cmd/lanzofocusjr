"""Script 43: THE LIST HE ONLY HALF REMEMBERS (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU REMEMBER THE', 'START AND THE END')
OUTPUT = "378_Why_You_Remember_the_Start_and_the_End_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He remembers the first things, the last things, and none of the middle. But you know who has the same problem? Everyone at every meeting. In memory research, people shown a list of words and asked to recall them freely tend to remember the first few and the last few best. It's called the serial position effect. The beginning gets more rehearsal. The end is still in short-term memory. The middle gets lost. So if you want to be remembered, make your first and last points your strongest. And if you're studying, give the middle of your material extra attention, because that's where your brain forgets first. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'clock'}, slam='WHERE DID THE MIDDLE GO?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
