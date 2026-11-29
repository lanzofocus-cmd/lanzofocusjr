from kit import build, follow_sub, hook

TITLE = ("CONSTANTLY INTERRUPTING", "YOURSELF")
OUTPUT = "318_The_Problem_With_Constantly_Interrupting_Yourself_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("You begin a task.", "startline", dict(behind=False, acc="TASK")),
    ("Then you check something.", "phone", dict(lbl="JUST CHECKING", acc="CHECK")),
    ("You return.", "progress", dict(lbl="THE TASK", value=0.15, acc="RETURN")),
    ("Then another notification appears.", "notifs", dict(items=["NEW NOTIFICATION"], acc="NOTIFICATION")),
    ("You switch to a different activity. You come back again.", "arrows", dict(items=["TASK", "APP", "TASK", "APP"], acc="SWITCH BACK")),
    ("And eventually, you wonder why simple tasks feel exhausting.", "battery", dict(lbl="ENERGY", start=0.9, end=0.1, drains=0, acc="SIMPLE EXHAUSTING")),
    ("The problem isn't necessarily that the task is difficult.", "list", dict(items=["THE TASK IS HARD"], mode="strike", acc="DIFFICULT")),
    ("It may be that you're repeatedly forcing your mind to restart.", "loop", dict(items=["START", "INTERRUPT", "RESTART", "INTERRUPT"], drop=True, acc="REPEATEDLY RESTART")),
    ("Every interruption creates a transition.", "door", dict(open_=True, lbl="SWITCH", acc="INTERRUPTION TRANSITION")),
    ("And transitions consume attention.", "receipt", dict(items=[("SWITCH", "-5%"), ("SWITCH", "-5%"), ("SWITCH", "-5%"), ("SWITCH", "-5%")], total="ATTENTION LOST", acc="TRANSITIONS CONSUME")),
    ("You don't have to eliminate every interruption from your life.", "list", dict(items=["ZERO INTERRUPTIONS"], mode="strike", acc="ELIMINATE")),
    ("But you can create periods where one thing receives your full attention.", "hud", dict(lbl="FOCUS", start=20, end=95, icons=None, crowd=0, tag="ONE THING", acc="PERIODS FULL ATTENTION")),
    ("Finish a small section. Complete a task. Then switch.", "list", dict(items=["FINISH A SECTION", "COMPLETE THE TASK", "THEN SWITCH"], mode="check", acc="FINISH COMPLETE SWITCH")),
    ("Sometimes the fastest way to get more done is to stop constantly moving between things.", "path", dict(kind="straight", acc="FASTEST STOP MOVING")),
    ("Try completing one task without switching activities halfway through.", "cta", dict(kind="save", lbl="ONE TASK, NO SWITCHING", acc="COMPLETING SWITCHING")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="TABS SWITCHED", start=5, end=99, lbl2="TASKS FINISHED", start2=0, end2=2, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
