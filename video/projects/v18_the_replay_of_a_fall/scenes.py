"""Script 18: THE REPLAY OF A FALL (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('"I KNEW IT ALL', 'ALONG" (YOU DIDN\'T)')
OUTPUT = "353_I_Knew_It_All_Along_You_Didn_t_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "After the rope breaks, everyone saw it coming. But you know who didn't? Everyone. After we learn how something turned out, our brain quietly rewrites what we remember believing. This is called hindsight bias. In studies since the seventies, people told an outcome say they would have predicted it, even when others guessed before knowing. It makes the past look obvious, and the future seem like you should have seen it. That's why we punish ourselves for decisions that were reasonable at the time. So judge a choice by what you knew then, not what you know now. And be kind to the person who made it. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 2, 'tag': 'I KNEW IT'}, slam='DID YOU?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
