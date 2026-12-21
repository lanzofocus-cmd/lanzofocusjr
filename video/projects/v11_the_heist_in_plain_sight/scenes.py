"""Script 11: THE HEIST IN PLAIN SIGHT (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('YOU MISSED IT (HALF', 'OF PEOPLE DO)')
OUTPUT = "346_You_Missed_It_Half_of_People_Do_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "A man in a gorilla suit just robbed a museum. And the guard never saw him. But you know who else is missing the obvious? You. In a famous experiment, people watched a short video and counted basketball passes. About halfway through, a person in a gorilla suit walked through, beat their chest, and left. Roughly half of viewers never noticed. They weren't careless. Their attention was fully used on the task. It's called inattentional blindness. What you focus on decides what you can see. So if your goal is narrow, you'll miss the opportunity, the warning sign, the person in front of you. Once in a while, zoom out and ask, 'What am I not seeing?' Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='crowd', params={'prop': 'cone'}, slam="HE'S RIGHT THERE.")
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
