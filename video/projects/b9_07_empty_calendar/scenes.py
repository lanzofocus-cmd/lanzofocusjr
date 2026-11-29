from kit import build, follow_sub, hook

TITLE = ("THE EMPTY", "CALENDAR")
OUTPUT = "287_The_Empty_Calendar_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("An empty calendar can look like freedom.", "doc", dict(title="CALENDAR", empty=True, acc="EMPTY FREEDOM")),
    ("No obligations. No deadlines. No plans.", "list", dict(items=["OBLIGATIONS", "DEADLINES", "PLANS"], mode="strike", acc="OBLIGATIONS DEADLINES PLANS")),
    ("But sometimes, having no structure doesn't make you free.", "list", dict(items=["NO STRUCTURE = FREE"], mode="strike", acc="STRUCTURE FREE")),
    ("It makes it easier for everything to become random.", "tangle", dict(lbl="RANDOM", acc="RANDOM")),
    ("You wake up without knowing what matters today.", "fog", dict(lbl="TODAY?", acc="MATTERS TODAY")),
    ("You spend time deciding what to do.", "hourglass", dict(acc="DECIDING")),
    ("You move between activities without finishing anything.", "arrows", dict(items=["THIS", "THAT", "THE OTHER"], acc="BETWEEN FINISHING")),
    ("Then the day ends, and somehow you were busy without feeling productive.", "hud", dict(lbl="BUSY", start=20, end=95, lbl2="PRODUCTIVE", start2=5, end2=8, icons=None, crowd=0, acc="BUSY PRODUCTIVE")),
    ("Structure isn't supposed to control every minute of your life.", "list", dict(items=["CONTROL EVERY MINUTE"], mode="strike", acc="STRUCTURE CONTROL")),
    ("It's supposed to remove unnecessary decisions.", "list", dict(items=["UNNECESSARY DECISIONS"], mode="strike", acc="REMOVE UNNECESSARY")),
    ("When you already know what matters, you don't have to repeatedly negotiate with yourself.", "bubbles", dict(texts=["SHOULD I...?", "MAYBE LATER..."], center="person", acc="KNOW NEGOTIATE")),
    ("You can still have flexibility. You can still rest.", "list", dict(items=["FLEXIBILITY", "REST"], mode="check", acc="FLEXIBILITY REST")),
    ("But your day has a direction instead of being pulled around by whatever happens to appear.", "compass", dict(lbl="DIRECTION", acc="DIRECTION PULLED")),
    ("Freedom without direction can become confusion.", "scale", dict(left="FREEDOM", right="DIRECTION", tip=-1, acc="FREEDOM DIRECTION CONFUSION")),
    ("A little structure can give your freedom somewhere to go.", "path", dict(kind="straight", drop=True, acc="STRUCTURE FREEDOM SOMEWHERE")),
    ("Try planning just three important things for tomorrow.", "list", dict(items=["1. ___", "2. ___", "3. ___"], mode="empty", acc="THREE TOMORROW")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="FREE TIME", start=40, end=100, lbl2="TIME WELL SPENT", start2=40, end2=6, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
