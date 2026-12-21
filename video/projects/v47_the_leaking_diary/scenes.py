"""Script 47: THE LEAKING DIARY (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WRITING DOWN YOUR', 'THOUGHTS CAN HELP')
OUTPUT = "382_Writing_Down_Your_Thoughts_Can_Help_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "With every line she wrote, something left. But you know who is carrying a lot in their head? Maybe you. Psychologist James Pennebaker asked people to write about their deepest thoughts and feelings for fifteen to twenty minutes a day, for a few days. Many of them later reported better mood, and some studies found fewer doctor visits. The effects across studies are small, but real. It isn't therapy and it's not for everyone. But writing turns a swirling feeling into a story with an order, and the brain can handle a story. Try it for four days. No one will read it. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'door'}, slam='WHERE DID IT GO?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
