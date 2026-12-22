"""Script 1: THE TRAMPOLINE THAT FIRES BACK (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('MOST PEOPLE BOUNCE BACK FROM', "HARD TIMES (HERE'S THE PROOF)")
OUTPUT = "336_Most_People_Bounce_Back_From_Hard_Times_Here_s_the_Proof_9x16.mp4"
MUSIC = "score"
INTRO = 0.3
SILENT_SECONDS = 1.2
LN = [
    "Don't blink. This wall is unbreakable. So what happens when he fires a rocket at it? It comes right back. Because it was never a wall. It was a trampoline. The harder you hit it, the harder it hits back.",
    "Now here's the lesson. That wall is you. Think of your worst day. The breakup. The failed exam. The year that broke you.",
    "A psychologist named George Bonanno followed people after painful losses and shocks.",
    "Most of them did not fall apart.",
    "About two out of three kept going.",
    "Not because they felt nothing. Because they were stronger than they believed.",
    "Not everyone bounces back the same way. If you're still hurting, that's okay. Asking for help is part of the bounce.",
    "So ask yourself. What have you already survived?",
]
RAW = " ".join(LN) + " Follow LanzoFocus to become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt="v01clean", params={'target': 'TRAMPOLINE'}, slam='WHAT HAPPENS NEXT?', lines=LN)
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.4, 1: 0.45}
DROP_LINE = 1
MIDPAUSE = {0: [("at it?", 1.3)]}   # thinking time after the question
# explanation scenes in the infographic style (line-art diagrams, draw-on strokes, spring pop-ins, small captions)
import infokit as K
_acc = [("you", "breakup", "exam"), ("bonanno", "losses"), ("not", "apart"), ("two", "three"), ("stronger", "nothing"), ("help", "okay"), ("survived", "yourself")]
_fns = [K.sc_hits, K.sc_track, K.sc_outcomes, K.sc_twothirds, K.sc_spring, K.sc_unknown, K.sc_trampoline]
import json as _j, wordtimes as _wt
_tm = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "timings.json")))
_wtimes = _wt.line_word_times(os.path.dirname(os.path.abspath(__file__)), LINES, _tm["segments"], _tm["intro"])
for _i, _f in enumerate(_fns):
    SCENES[1 + _i] = K.scene(_f, LINES[1 + _i], _acc[_i], times=_wtimes[1 + _i] if _wtimes else None)
SPEC = [(l, sc, a) for (l, _s, a), sc in zip(SPEC, SCENES)]
