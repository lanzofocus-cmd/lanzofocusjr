"""Script 50: THE RIVER OF DEFAULTS (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE CHOICE YOU', 'NEVER MADE')
OUTPUT = "385_The_Choice_You_Never_Made_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He didn't paddle once. And he still ended up somewhere. But you know who lets the river decide? Most of us. A 2003 study compared countries by how they ask about organ donation. Where people must opt in, few were registered donors. Where they're donors unless they opt out, almost everyone stayed. Same people, same values, different default. Defaults aren't everything, but they matter a lot. Your phone settings, your subscriptions, your habits, your job. Many of them are just whatever came first. So pick one default this week and flip it on purpose. Stop drifting. Take the paddle. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'rise', 'meter': 'DRIFT'}, slam='HE NEVER CHOSE.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
