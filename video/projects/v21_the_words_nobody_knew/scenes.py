"""Script 21: THE WORDS NOBODY KNEW (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('WHY YOU LIKE THINGS', "YOU'VE SEEN BEFORE")
OUTPUT = "356_Why_You_Like_Things_You_ve_Seen_Before_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "Ten minutes ago, this sound was awful. Now they're humming it. But you know who gets tricked by this? Every one of us. In the sixties, psychologist Robert Zajonc showed people unfamiliar symbols and nonsense words, some once, some many times. The ones they'd seen more often, they liked more. Without knowing why. It's called the mere-exposure effect. Familiar feels safe, and safe feels good. It explains songs that grow on you, brands you trust, even people. But it works on ideas too. The beliefs you hear most are the ones that feel right. So ask: do I like this because it's good, or because it's familiar? Follow LanzoFocus for daily ideas that make you think."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt='doors', params={'n': 2, 'tag': 'FAMILIAR'}, slam='WHEN DID IT GET GOOD?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
