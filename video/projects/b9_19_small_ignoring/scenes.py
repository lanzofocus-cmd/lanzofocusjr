from kit import build, follow_sub, hook

TITLE = ("THE SMALL THING", "YOU KEEP IGNORING")
OUTPUT = "299_The_Small_Thing_You_Keep_Ignoring_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Most problems don't always announce themselves dramatically.", "pulse", dict(acc="ANNOUNCE DRAMATICALLY")),
    ("Sometimes they're small.", "progress", dict(lbl="THE PROBLEM", value=0.1, acc="SMALL")),
    ("A task you keep postponing.", "list", dict(items=["THE TASK"], mode="tag", tag="LATER", acc="POSTPONING")),
    ("A conversation you keep avoiding.", "list", dict(items=["THE TASK", "THE CONVERSATION"], mode="tag", tag="LATER", acc="AVOIDING")),
    ("A habit that's slowly becoming more difficult to control.", "list", dict(items=["THE TASK", "THE CONVERSATION", "THE HABIT"], mode="tag", tag="LATER", acc="HABIT CONTROL")),
    ("A responsibility you repeatedly tell yourself you'll handle later.", "list", dict(items=["THE TASK", "THE CONVERSATION", "THE HABIT", "THE RESPONSIBILITY"], mode="tag", tag="LATER", acc="RESPONSIBILITY LATER")),
    ("You ignore it because it doesn't feel urgent.", "gauge", dict(lbl="URGENCY", start=0.1, end=0.15, acc="IGNORE URGENT")),
    ("But small problems can become larger when they receive no attention.", "hud", dict(lbl="PROBLEM SIZE", start=10, end=85, icons=None, crowd=0, acc="SMALL LARGER ATTENTION")),
    ("The longer something remains unresolved, the more mental space it can occupy.", "brain", dict(says="STILL THERE...", acc="UNRESOLVED MENTAL SPACE")),
    ("And sometimes the solution is surprisingly simple.", "key", dict(lbl="SIMPLE", acc="SOLUTION SIMPLE")),
    ("Make the appointment. Send the message. Organize the task. Ask for help.", "list", dict(items=["MAKE THE APPOINTMENT", "SEND THE MESSAGE", "ORGANIZE THE TASK", "ASK FOR HELP"], mode="check", acc="APPOINTMENT MESSAGE ORGANIZE HELP")),
    ("The important part isn't always the size of the action.", "list", dict(items=["SIZE OF THE ACTION"], mode="strike", acc="SIZE ACTION")),
    ("It's the fact that you finally stop avoiding it.", "door", dict(open_=True, lbl="DEALT WITH", drop=True, acc="FINALLY AVOIDING")),
    ("What small problem could you solve today instead of carrying it into next week?", "cta", dict(kind="comment", lbl="SOLVE IT TODAY", acc="SMALL TODAY WEEK")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="DAYS IGNORED", start=0, end=97, lbl2="MINUTES TO FIX IT", start2=5, end2=5, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
