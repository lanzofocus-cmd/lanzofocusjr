"""Script 1: THE TRAMPOLINE THAT FIRES BACK (batch S1, 9:16). Data-driven via vkit."""
from vkit import make
FORMAT = "9:16"
TITLE = ('MOST PEOPLE BOUNCE BACK FROM', "HARD TIMES (HERE'S THE PROOF)")
OUTPUT = "336_Most_People_Bounce_Back_From_Hard_Times_Here_s_the_Proof_9x16.mp4"
MUSIC = "twofaced"
INTRO = 1.5
SILENT_SECONDS = 1.2
RAW = "This wall is unbreakable. So what happens when he fires a rocket at it? It comes right back. Because it was never a wall. It was a trampoline. The harder you hit it, the harder it hits back. Now here's the lesson. That wall is you. After the breakup. The failed exam. The year that broke you. Psychologist George Bonanno has spent decades tracking people after loss and potential trauma. And across many studies, the most common outcome was not collapse. It was resilience. On average, about two thirds of people kept functioning at a healthy level. Not because they felt nothing. Because people are built with more bounce than they believe. Now, no one can perfectly predict who bounces back, and that part is still a mystery. But when your worst day tells you that you're finished, remember the trampoline. Follow LanzoFocus for daily ideas that help you become one percent better."
import os
CFG = dict(dir=os.path.dirname(os.path.abspath(__file__)), stunt="v01clean", params={'target': 'TRAMPOLINE'}, slam='WHAT HAPPENS NEXT?')
LINES, SCENES, SPEC, HOOK, FOLLOW_SUB, DROP_LINE = make(RAW, CFG, INTRO)
PAUSES = {0: 0.5, 1: 0.45}
MIDPAUSE = {0: [("at it?", 1.3)]}   # thinking time after the question
# explanation scenes in the infographic style (line-art diagrams, draw-on strokes, spring pop-ins, small captions)
import infokit as K
_acc = [("breakup", "exam", "you"), ("bonanno", "decades", "trauma"), ("collapse", "outcome"), ("resilience", "thirds"), ("bounce", "nothing"), ("mystery", "predict"), ("trampoline", "finished")]
_fns = [K.sc_hits, K.sc_track, K.sc_outcomes, K.sc_twothirds, K.sc_spring, K.sc_unknown, K.sc_trampoline]
import json as _j, wordtimes as _wt
_tm = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "timings.json")))
_wtimes = _wt.line_word_times(os.path.dirname(os.path.abspath(__file__)), LINES, _tm["segments"], _tm["intro"])
for _i, _f in enumerate(_fns):
    SCENES[1 + _i] = K.scene(_f, LINES[1 + _i], _acc[_i], times=_wtimes[1 + _i] if _wtimes else None)
SPEC = [(l, sc, a) for (l, _s, a), sc in zip(SPEC, SCENES)]
