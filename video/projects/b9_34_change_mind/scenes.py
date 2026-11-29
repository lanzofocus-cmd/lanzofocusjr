from kit import build, follow_sub, hook

TITLE = ("THE DECISION TO", "CHANGE YOUR MIND")
OUTPUT = "314_The_Decision_To_Change_Your_Mind_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Changing your mind can feel embarrassing.", "gauge", dict(lbl="EMBARRASSMENT", start=0.2, end=0.75, acc="CHANGING EMBARRASSING")),
    ("You made a decision. You defended it. You told people what you believed.", "list", dict(items=["DECIDED", "DEFENDED", "ANNOUNCED"], mode="check", acc="DECISION DEFENDED BELIEVED")),
    ("And now, new information suggests that you were wrong.", "doc", dict(title="NEW INFO", empty=False, stamp="YOU WERE WRONG", acc="INFORMATION WRONG")),
    ("The temptation is to protect your original position.", "shield", dict(front="MY POSITION", back="EGO", acc="PROTECT ORIGINAL")),
    ("To ignore the evidence.", "list", dict(items=["THE EVIDENCE"], mode="strike", acc="IGNORE EVIDENCE")),
    ("To search for reasons why the new information doesn't matter.", "brain", dict(says="IT DOESN'T COUNT.", acc="REASONS MATTER")),
    ("But changing your mind when you learn something new isn't weakness.", "sticker", dict(tags=["WEAK"], strike=True, acc="CHANGING WEAKNESS")),
    ("It's intellectual honesty.", "key", dict(lbl="HONESTY", acc="INTELLECTUAL HONESTY")),
    ("Your goal shouldn't be to remain correct about everything you believed yesterday.", "list", dict(items=["STAY RIGHT ABOUT YESTERDAY"], mode="strike", acc="CORRECT YESTERDAY")),
    ("Your goal should be to become more accurate today.", "hud", dict(lbl="ACCURACY", start=40, end=88, icons=None, crowd=0, drop=True, acc="ACCURATE TODAY")),
    ("A person who refuses to change their mind may feel consistent.", "chart", dict(kind="flat", lbl="CONSISTENT", acc="REFUSES CONSISTENT")),
    ("But consistency without learning can become stubbornness.", "lock", dict(lbl="STUBBORN", acc="CONSISTENCY LEARNING STUBBORNNESS")),
    ("Stay open to information that challenges what you currently believe.", "cta", dict(kind="save", lbl="STAY OPEN", acc="OPEN CHALLENGES")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="BEING CONSISTENT", start=50, end=95, lbl2="BEING RIGHT", start2=50, end2=20, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
