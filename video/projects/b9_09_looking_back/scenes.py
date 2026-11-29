from kit import build, follow_sub, hook

TITLE = ("THE HABIT OF", "LOOKING BACK")
OUTPUT = "289_The_Habit_Of_Looking_Back_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Looking back can teach you something.", "book", dict(chapter="THE PAST", text="LESSONS", acc="LOOKING TEACH")),
    ("You can recognize mistakes. Appreciate progress. Understand how decisions led to certain outcomes.", "list", dict(items=["MISTAKES", "PROGRESS", "CAUSE & EFFECT"], mode="check", acc="MISTAKES PROGRESS DECISIONS")),
    ("But looking backward becomes a problem when you start treating the past like a place you can still change.", "map", dict(a_lbl="NOW", b_lbl="THE PAST", acc="BACKWARD PAST CHANGE")),
    ("You replay conversations.", "loop", dict(items=["REPLAY", "REWIND", "REPLAY", "REWIND"], acc="REPLAY")),
    ("You imagine different decisions.", "path", dict(kind="fork", labels=("WHAT HAPPENED", "WHAT IF"), acc="DIFFERENT DECISIONS")),
    ("You wonder what would have happened if you had acted differently.", "brain", dict(says="WHAT IF I HAD...", acc="WONDER DIFFERENTLY")),
    ("And while your mind keeps trying to rewrite yesterday, today continues moving forward.", "timeline", dict(n=10, progress=0.6, tag="TODAY, MOVING", acc="REWRITE YESTERDAY TODAY")),
    ("The past can provide information.", "doc", dict(title="THE PAST", empty=False, stamp="INFO ONLY", acc="INFORMATION")),
    ("It cannot provide another opportunity to live the exact same moment.", "lock", dict(lbl="THAT MOMENT", drop=True, acc="CANNOT EXACT SAME")),
    ("Eventually, you have to take what it taught you and return to the present.", "key", dict(lbl="THE LESSON", acc="TAUGHT PRESENT")),
    ("You don't need to forget what happened.", "list", dict(items=["FORGET IT"], mode="strike", acc="FORGET")),
    ("You need to stop asking the past to become something it already isn't.", "frame", dict(who="THE PAST", fade=True, acc="STOP ASKING ISN'T")),
    ("What lesson from your past are you finally ready to use instead of replay?", "cta", dict(kind="comment", lbl="USE IT, DON'T REPLAY IT", acc="LESSON USE REPLAY")),
    ("", "follow"),
]
_HOOK = ("loop", dict(items=["REPLAY", "REWRITE", "REGRET", "REPLAY"], lbl="YESTERDAY"))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
