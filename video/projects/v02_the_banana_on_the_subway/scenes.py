"""Script 2: THE BANANA ON THE SUBWAY (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('NOBODY IS WATCHING YOU', '(THE SPOTLIGHT EFFECT)')
OUTPUT = "337_Nobody_Is_Watching_You_The_Spotlight_Effect_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He is dressed as a banana. On a train. And not one person looks up. But you know who feels like the whole world is watching? You. Before you speak up. Before you post. Before you walk into the gym. In a famous study, students were made to wear an embarrassing T-shirt into a room of strangers. They guessed about half the room would notice it. Only about a quarter did. Psychologists call this the spotlight effect. You are the main character in your own head, but you're a background extra in everyone else's. Which means the crowd you're afraid of is mostly busy being afraid of you. So do the awkward thing. Wear the shirt. Send the message. They're not watching. Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='crowd', params={'prop': 'crescent'}, slam='100% EMBARRASSED. 0% NOTICED.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
