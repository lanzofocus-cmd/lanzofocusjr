from kit import build, follow_sub, hook

TITLE = ("THE PROBLEM WITH ALWAYS", "BEING AVAILABLE")
OUTPUT = "304_The_Problem_With_Always_Being_Available_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Being available can be a good thing.", "list", dict(items=["AVAILABLE"], mode="check", acc="AVAILABLE GOOD")),
    ("It can make you dependable.", "list", dict(items=["AVAILABLE", "DEPENDABLE"], mode="check", acc="DEPENDABLE")),
    ("It can help people feel supported.", "crowd", dict(n=5, highlight=2, highlight_label="SUPPORTED", acc="SUPPORTED")),
    ("But when you're available to everyone at every moment, your own responsibilities begin competing for whatever time remains.", "receipt", dict(items=[("OTHERS", "8 HRS"), ("YOUR WORK", "LEFTOVERS")], total="WHAT REMAINS", acc="EVERYONE EVERY RESPONSIBILITIES REMAINS")),
    ("You respond immediately.", "notifs", dict(items=["REPLIED IN 4 SEC"], acc="RESPOND IMMEDIATELY")),
    ("You interrupt your work.", "progress", dict(lbl="YOUR WORK", value=0.2, acc="INTERRUPT")),
    ("You change your plans.", "doc", dict(title="YOUR PLAN", empty=False, stamp="CANCELLED", acc="PLANS")),
    ("You give attention whenever someone requests it.", "ring", dict(tags=["NOW?", "QUICK ONE", "URGENT", "HELP"], acc="ATTENTION REQUESTS")),
    ("And eventually, you wonder why your own goals aren't moving.", "chart", dict(kind="flat", lbl="YOUR GOALS", acc="GOALS MOVING")),
    ("Being a good person doesn't require giving everyone unlimited access to your time.", "lock", dict(lbl="YOUR TIME", drop=True, acc="UNLIMITED ACCESS TIME")),
    ("You can care about people and still have boundaries.", "shield", dict(front="BOUNDARIES", back="YOUR TIME", acc="CARE BOUNDARIES")),
    ("You can respond later. You can say you're busy. You can protect time for something important.", "list", dict(items=["REPLY LATER", "SAY \"I'M BUSY\"", "PROTECT YOUR TIME"], mode="check", acc="LATER BUSY PROTECT")),
    ("Your time doesn't become worthless simply because someone else wants it.", "price", dict(text="YOUR TIME", sub="STILL VALUABLE", acc="WORTHLESS WANTS")),
    ("Protect one block of time this week for something important to you.", "cta", dict(kind="save", lbl="PROTECT ONE BLOCK", acc="PROTECT BLOCK IMPORTANT")),
    ("", "follow"),
]
_HOOK = ("battery", dict(lbl="AVAILABLE TO EVERYONE", start=1.0, end=0.04, drains=5))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
