"""Script 44: THE FLOOD AND THE DRIP (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ("CRAMMING DOESN'T WORK", "(HERE'S WHY)")
OUTPUT = "379_Cramming_Doesn_t_Work_Here_s_Why_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = 'Same amount of water. One plant drowned. One grew. But you know who waters their brain like this? Every student the night before an exam. In a large review of studies on practice, researchers found that spacing out study sessions generally led to better long-term memory than cramming the same time into one sitting. The brain needs time to forget a little, then work to remember again. That effortful remembering strengthens the memory. So split one four-hour session into four short ones across a week. It feels less productive and it works better. Follow LanzoFocus and become one percent better.'
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='repeat', params={'object': 'seed'}, slam='SAME WATER. DIFFERENT RESULT.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
