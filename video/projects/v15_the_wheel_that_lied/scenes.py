"""Script 15: THE WHEEL THAT LIED (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('A RANDOM NUMBER', 'CHANGED THEIR ANSWER')
OUTPUT = "350_A_Random_Number_Changed_Their_Answer_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = 'The wheel is rigged and meaningless. And it still changes your answer. But you know who gets steered by random numbers all the time? You. In a famous 1974 experiment, people spun a wheel that landed on either ten or sixty-five. Then they were asked what percentage of African countries are in the United Nations. Those who saw ten guessed around twenty-five. Those who saw sixty-five guessed around forty-five. The wheel had nothing to do with it. This is anchoring. The first number you hear sticks. In sales, in salaries, in your own self-image. So before you accept a number, ask where it came from, and make your own. Follow LanzoFocus and become one percent better.'
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='projectile', params={'target': 'THE WHEEL'}, slam='THE NUMBER IS MEANINGLESS.')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
