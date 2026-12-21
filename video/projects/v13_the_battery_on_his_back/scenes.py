"""Script 13: THE BATTERY ON HIS BACK (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('IS WILLPOWER REALLY', 'A BATTERY?')
OUTPUT = "348_Is_Willpower_Really_a_Battery_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "He believes his willpower is a battery. So, at zero percent, he gives in. But you know who believed this too? Psychologists. For years the theory of ego depletion said that self-control is a limited resource, and every decision drains it. Then in 2016, twenty-three labs ran the same experiment together, with over two thousand people. The effect was close to zero. The theory has defenders, and the debate isn't over. But the strong, battery-style version didn't hold up. Maybe being tired and being unmotivated aren't the same as running out. Maybe the battery is partly a story. So next time you think, 'I have no willpower left,' ask what you actually believe is happening. Follow LanzoFocus and become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='gauge', params={'mode': 'drain', 'meter': 'WILLPOWER'}, slam='WHO TOLD YOU THAT?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
