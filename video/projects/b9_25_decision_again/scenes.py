from kit import build, follow_sub, hook

TITLE = ("THE DECISION YOU", "KEEP MAKING AGAIN")
OUTPUT = "305_The_Decision_You_Keep_Making_Again_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Every time you repeat a behavior, you're making a decision.", "path", dict(kind="fork", labels=("SAME", "NEW"), acc="REPEAT DECISION")),
    ("Sometimes consciously. Sometimes automatically.", "scale", dict(left="CONSCIOUS", right="AUTOMATIC", tip=1, acc="CONSCIOUSLY AUTOMATICALLY")),
    ("You choose how to respond.", "list", dict(items=["HOW YOU RESPOND"], mode="check", acc="RESPOND")),
    ("You choose what to prioritize.", "list", dict(items=["HOW YOU RESPOND", "WHAT YOU PRIORITIZE"], mode="check", acc="PRIORITIZE")),
    ("You choose whether to repeat the same pattern.", "list", dict(items=["HOW YOU RESPOND", "WHAT YOU PRIORITIZE", "SAME PATTERN?"], mode="check", acc="REPEAT PATTERN")),
    ("And after enough repetition, the decision becomes easier because it feels familiar.", "loop", dict(items=["TRIGGER", "SAME CHOICE", "RELIEF", "TRIGGER"], acc="REPETITION EASIER FAMILIAR")),
    ("That's why changing a behavior can feel difficult.", "gauge", dict(lbl="DIFFICULTY", start=0.2, end=0.8, acc="CHANGING DIFFICULT")),
    ("You're not just making a new decision.", "list", dict(items=["JUST A NEW CHOICE"], mode="strike", acc="NEW")),
    ("You're interrupting an old one.", "loop", dict(items=["TRIGGER", "SAME CHOICE", "RELIEF", "TRIGGER"], broken=True, lbl="INTERRUPTED", acc="INTERRUPTING OLD")),
    ("But every repetition also provides another opportunity to practice a different response.", "stairs", dict(n=7, climb=2, acc="EVERY OPPORTUNITY DIFFERENT")),
    ("You don't need to transform everything at once.", "list", dict(items=["TRANSFORM EVERYTHING"], mode="strike", acc="EVERYTHING ONCE")),
    ("You can begin by noticing the moment when the old pattern starts.", "pulse", dict(acc="NOTICING MOMENT")),
    ("That moment is where the possibility of a different decision exists.", "path", dict(kind="fork", labels=("OLD PATTERN", "NEW CHOICE"), drop=True, acc="POSSIBILITY DIFFERENT")),
    ("Identify one repeated pattern and notice what triggers it.", "cta", dict(kind="save", lbl="FIND THE TRIGGER", acc="PATTERN TRIGGERS")),
    ("", "follow"),
]
_HOOK = ("loop", dict(items=["TRIGGER", "SAME CHOICE", "SAME RESULT", "TRIGGER"], lbl="AGAIN"))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
