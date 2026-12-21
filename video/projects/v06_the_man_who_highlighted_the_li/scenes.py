"""Script 6: THE MAN WHO HIGHLIGHTED THE LIBRARY (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('STOP REREADING. DO', 'THIS INSTEAD.')
OUTPUT = "341_Stop_Rereading_Do_This_Instead_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He highlighted the whole library. And remembered none of it. But you know who does this every exam week? Most of us. In a classic experiment, students either reread a passage or practised recalling it from memory. Five minutes later, the rereaders did better, and felt more confident. But a week later, the self-testers remembered about sixty percent, versus about forty for the rereaders. Struggling to pull it out of your head is what builds the memory. Rereading just feels like learning. So close the book, write down what you remember, then check. It's harder, and that's exactly why it works. Follow LanzoFocus and get one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'STUDIED?'}, slam='WHO REMEMBERS MORE?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
