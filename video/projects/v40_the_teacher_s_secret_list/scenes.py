"""Script 40: THE TEACHER'S SECRET LIST (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('EXPECTATIONS CAN SHAPE RESULTS', '(WITH A CATCH)')
OUTPUT = "375_Expectations_Can_Shape_Results_With_a_Catch_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The list was random. But the kids on it changed. Or did they? You know who has to be careful with this story? Anyone who loves a good motivation quote. In 1968, researchers told teachers that certain children were about to bloom, when they'd been chosen at random. Later, those children were reported to have improved more. The study has been criticized, and its original results are debated. But later research does find that teachers' expectations can have small to moderate effects. Not magic. Just attention, praise, and belief. So if you lead anyone, or you're raising someone, assume they can grow, and show it. And do the same for yourself. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 3, 'tag': 'EXPECTATION'}, slam='THE LIST WAS RANDOM.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
