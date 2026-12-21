"""Script 29: THE IF-THEN ROBOT (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE PLANNING TRICK', 'THAT DOUBLES FOLLOW-THROUGH')
OUTPUT = "364_The_Planning_Trick_That_Doubles_Follow_Through_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The robot never wonders if it feels like it. It just follows one line of code. But you know who could use that? You. Psychologist Peter Gollwitzer studied what he called implementation intentions: simple if-then plans. 'If it's seven a.m., then I put on my running shoes.' In a large analysis of studies, people who made these plans were much more likely to follow through than people who only set the goal. The plan takes the decision out of the moment, where willpower is weak. So don't say 'I'll exercise more.' Say when and where. 'After I brush my teeth, I do ten push-ups.' Small, specific, automatic. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 2, 'tag': 'IF → THEN'}, slam='THE ROBOT NEVER DECIDES.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
