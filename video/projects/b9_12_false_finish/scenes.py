from kit import build, follow_sub, hook

TITLE = ("THE FALSE", "FINISH LINE")
OUTPUT = "292_The_False_Finish_Line_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes people reach a goal and immediately feel disappointed.", "stairs", dict(n=6, climb=6, acc="GOAL DISAPPOINTED")),
    ("They expected the achievement to change everything.", "crown", dict(lbl="EVERYTHING CHANGES?", acc="EXPECTED EVERYTHING")),
    ("They imagined confidence, happiness, recognition, or a completely different life.", "list", dict(items=["CONFIDENCE", "HAPPINESS", "RECOGNITION", "A NEW LIFE"], mode="empty", acc="CONFIDENCE HAPPINESS RECOGNITION")),
    ("But when the goal arrives, reality continues.", "timeline", dict(n=10, progress=0.6, tag="LIFE GOES ON", acc="REALITY CONTINUES")),
    ("The problems don't disappear. The next challenge begins. The excitement slowly becomes normal.", "gauge", dict(lbl="EXCITEMENT", start=0.95, end=0.3, acc="PROBLEMS CHALLENGE NORMAL")),
    ("This doesn't mean the achievement was meaningless.", "list", dict(items=["MEANINGLESS"], mode="strike", acc="MEANINGLESS")),
    ("It means you were expecting one destination to permanently change how life feels.", "map", dict(a_lbl="YOU", b_lbl="FOREVER HAPPY?", acc="DESTINATION PERMANENTLY")),
    ("Goals can provide direction.", "compass", dict(lbl="DIRECTION", acc="DIRECTION")),
    ("They can create opportunities.", "door", dict(open_=True, lbl="OPPORTUNITY", acc="OPPORTUNITIES")),
    ("They can give you something meaningful to work toward.", "stairs", dict(n=6, climb=3, acc="MEANINGFUL")),
    ("But they aren't supposed to carry the entire weight of your happiness.", "scale", dict(left="ONE GOAL", right="ALL YOUR HAPPINESS", tip=1, acc="WEIGHT HAPPINESS")),
    ("The achievement matters.", "crown", dict(lbl="IT MATTERS", acc="ACHIEVEMENT")),
    ("The person you became while working toward it matters too.", "shed", dict(old="BEFORE", new="WHO YOU BECAME", acc="PERSON BECAME")),
    ("Don't make the mistake of treating every goal as a finish line.", "startline", dict(behind=False, acc="FINISH LINE")),
    ("Some goals are simply doors.", "door", dict(open_=True, lbl="THE NEXT CHAPTER", drop=True, acc="DOORS")),
    ("What goal are you working toward that you hope will open a new chapter?", "cta", dict(kind="comment", lbl="YOUR NEXT DOOR", acc="GOAL CHAPTER")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="GOAL REACHED", start=10, end=100, lbl2="LIFE CHANGED FOREVER", start2=5, end2=10, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
