"""Script 7: THE ROOM THAT FILLS WITH SMOKE (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY NOBODY HELPS WHEN', 'EVERYONE IS WATCHING')
OUTPUT = "342_Why_Nobody_Helps_When_Everyone_Is_Watching_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "The room is filling with smoke. And nobody moves. But you know who does this without noticing? All of us. In a 1968 experiment, people filled out forms in a room that slowly filled with smoke. When they were alone, about three quarters reported it quickly. When others were in the room who stayed calm, far fewer did. Everyone was watching everyone else, and everyone read the calm as proof it was fine. It's called diffusion of responsibility. The more people see a problem, the less any one person acts. So at work, at school, online, don't wait for the group to move. Be the first one who says, 'Is that smoke?' Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='crowd', params={'prop': 'box'}, slam='WHO WILL SPEAK FIRST?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
