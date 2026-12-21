"""Script 24: THE STAMP CARD (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU SPEED UP', 'NEAR THE FINISH LINE')
OUTPUT = "359_Why_You_Speed_Up_Near_the_Finish_Line_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He had nothing left. Then he saw the finish line. But you know who forgets this trick? Anyone chasing a big goal. Researchers studied a coffee shop loyalty program. The closer people got to a free coffee, the faster they came back to buy. Even rats ran faster the closer they got to food. It's called the goal-gradient effect. We work harder when the end feels near. So make it feel near. Break a huge goal into stamps. Start the card with a couple already filled. Because nobody sprints at the start of a marathon. But everyone can sprint the next ten meters. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'rise', 'meter': 'SPEED'}, slam='WHERE DID THAT SPEED COME FROM?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
