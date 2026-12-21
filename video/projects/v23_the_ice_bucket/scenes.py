"""Script 23: THE ICE BUCKET (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('YOUR BRAIN JUDGES EXPERIENCES', 'BY THE END')
OUTPUT = "358_Your_Brain_Judges_Experiences_by_the_End_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He chose to suffer longer. On purpose. But you know who judges their whole life this way? Everyone. In experiments by Daniel Kahneman, people put a hand in painfully cold water twice. One trial was shorter. The other was longer, but the final part was slightly less painful. Most people chose to repeat the longer one. Because we don't remember experiences as averages. We remember the peak, the most intense moment, and the end. It's the peak-end rule. So it matters how you end a conversation, a workout, a meeting, a day. A little kindness in the last minute changes the whole memory. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'rise', 'meter': 'PAIN'}, slam='WHY THE LONGER ONE?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
