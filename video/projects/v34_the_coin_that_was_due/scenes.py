"""Script 34: THE COIN THAT WAS DUE (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ("THE GAMBLER'S FALLACY", 'IS EVERYWHERE')
OUTPUT = "369_The_Gambler_s_Fallacy_Is_Everywhere_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Red came up five times. So he bet on black. It's due, right? But you know who else believes in due? Even judges. A study of asylum decisions, loan approvals, and baseball umpires found that people were less likely to make the same call twice in a row, even when the cases were unrelated. The coin has no memory. Each flip is a fresh one. But our brain wants things to balance out. It's called the gambler's fallacy. So when a streak ends in your mind, and you think 'this has to turn around,' ask: does the world remember my last result? If not, decide from scratch. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'coin'}, slam='IT WAS NEVER DUE.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
