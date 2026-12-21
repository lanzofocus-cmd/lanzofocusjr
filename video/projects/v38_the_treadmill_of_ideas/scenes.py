"""Script 38: THE TREADMILL OF IDEAS (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('A WALK MIGHT BE', 'THE BEST IDEA MACHINE')
OUTPUT = "373_A_Walk_Might_Be_the_Best_Idea_Machine_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He gets his best ideas walking. The desk just follows him. But you know who sits for hours waiting for an idea? Most of us. Researchers at Stanford tested people on creative thinking while they sat or walked, on a treadmill or outdoors. Walking improved the number and quality of new ideas on certain tests, while it didn't help tasks that need a single right answer. These were small studies, but the pattern is consistent with what many writers say. If you're stuck, don't stare at the screen. Take a walk, leave the phone, and let your mind wander. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'rise', 'meter': 'IDEAS'}, slam='WHERE DO IDEAS COME FROM?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
