from kit import build, follow_sub, hook

TITLE = ("BEING BUSY VS", "BEING ENGAGED")
OUTPUT = "321_The_Difference_Between_Being_Busy_And_Being_Engaged_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Being busy means your time is occupied.", "receipt", dict(items=[("TASKS", "FULL"), ("MEETINGS", "FULL"), ("MESSAGES", "FULL")], total="OCCUPIED", acc="BUSY OCCUPIED")),
    ("Being engaged means your attention is connected to what you're doing.", "network", dict(nodes=["YOU", "THE WORK"], tangled=False, acc="ENGAGED CONNECTED")),
    ("You can spend an entire day moving between tasks and still feel disconnected.", "arrows", dict(items=["TASK", "TASK", "TASK"], acc="ENTIRE DISCONNECTED")),
    ("You can complete activities without remembering much of the experience.", "frame", dict(who="TODAY?", fade=True, acc="COMPLETE REMEMBERING")),
    ("You can work while constantly thinking about something else.", "mirror", dict(reflect="dashed", lbl="SOMEWHERE ELSE", acc="WORK ELSE")),
    ("But engagement changes the experience.", "sunrise", dict(drop=True, acc="ENGAGEMENT CHANGES")),
    ("You notice details. You think more deeply. You become involved instead of merely present.", "list", dict(items=["NOTICE DETAILS", "THINK DEEPLY", "FULLY INVOLVED"], mode="check", acc="DETAILS DEEPLY INVOLVED")),
    ("This applies to work. Learning. Conversations. Even rest.", "list", dict(items=["WORK", "LEARNING", "CONVERSATIONS", "REST"], mode="check", acc="WORK LEARNING CONVERSATIONS REST")),
    ("You don't always need to fill more time.", "list", dict(items=["FILL MORE TIME"], mode="strike", acc="FILL")),
    ("Sometimes you need to participate more fully in the time you already have.", "hud", dict(lbl="TIME", start=60, end=60, lbl2="PRESENCE", start2=15, end2=90, icons=None, crowd=0, acc="PARTICIPATE FULLY ALREADY")),
    ("Choose one activity today and give it your full attention.", "cta", dict(kind="save", lbl="ONE THING, FULLY", acc="ONE FULL ATTENTION")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="TIME OCCUPIED", start=20, end=100, lbl2="ACTUALLY PRESENT", start2=40, end2=8, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
