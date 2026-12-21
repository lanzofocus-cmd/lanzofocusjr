"""Script 12: THE PLANES WITH HOLES (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('THE DATA YOU NEVER SEE', 'IS THE MOST IMPORTANT')
OUTPUT = "347_The_Data_You_Never_See_Is_the_Most_Important_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Every plane that comes home is covered in holes. So where do you add armor? Right where the holes are, obviously. But you know who saw it differently? A statistician named Abraham Wald. The story goes that he told the military the opposite. The holes show where a plane can be hit and still survive. The planes hit in the engine never came back to be counted. The missing data was the answer. It's called survivorship bias. We study the winners, and forget the ones who aren't here to tell us how it went. So when you copy a success story, ask: what about the people who did the same thing and failed? Follow LanzoFocus and become one percent smarter."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='tower', params={'target': 'ARMOR?'}, slam='WHERE DO YOU ADD ARMOR?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
