"""Script 49: THE PILL THAT SAID SUGAR (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('A PLACEBO CAN WORK EVEN WHEN', "YOU KNOW IT'S A PLACEBO")
OUTPUT = "384_A_Placebo_Can_Work_Even_When_You_Know_It_s_a_Placebo_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The label said sugar pill. And his stomach felt better. But you know who dismisses their mind as 'just in your head'? Most of us. In a small 2010 trial, people with irritable bowel syndrome were given pills openly labelled as placebos, with no active ingredient, and told they could help the body heal itself. Those patients reported more symptom relief than patients with no treatment. It was small, later results are mixed, and it's no replacement for real medicine. But it shows how much belief and ritual shape how we feel. If a pill can matter when you know it's sugar, think what a routine and a hopeful story can do. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 1, 'tag': 'PLACEBO'}, slam='HE KNEW. IT STILL WORKED?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
