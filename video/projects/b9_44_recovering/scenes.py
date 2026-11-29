from kit import build, follow_sub, hook

TITLE = ("THE SKILL OF", "RECOVERING")
OUTPUT = "324_The_Skill_Of_Recovering_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Everyone makes mistakes.", "crowd", dict(n=9, acc="EVERYONE MISTAKES")),
    ("The important question isn't whether you can avoid every mistake.", "list", dict(items=["AVOID EVERY MISTAKE"], mode="strike", acc="AVOID EVERY")),
    ("It's what happens afterward.", "timeline", dict(n=8, progress=0.4, tag="AFTERWARD", acc="AFTERWARD")),
    ("Do you spend the entire day thinking about it?", "loop", dict(items=["REPLAY", "REGRET", "REPLAY", "REGRET"], acc="ENTIRE THINKING")),
    ("Do you become afraid of trying again?", "door", dict(closing=True, lbl="NEVER AGAIN", acc="AFRAID AGAIN")),
    ("Do you pretend it never happened?", "iceberg", dict(top="FINE!", bottom="THE MISTAKE", acc="PRETEND NEVER")),
    ("Or do you understand what went wrong, make the necessary adjustment, and continue?", "list", dict(items=["UNDERSTAND", "ADJUST", "CONTINUE"], mode="check", acc="UNDERSTAND ADJUSTMENT CONTINUE")),
    ("Recovery is a skill.", "key", dict(lbl="RECOVERY", drop=True, acc="RECOVERY SKILL")),
    ("It takes practice.", "stairs", dict(n=6, climb=2, acc="PRACTICE")),
    ("You learn how to return to your responsibilities after disappointment.", "path", dict(kind="straight", acc="RETURN DISAPPOINTMENT")),
    ("How to calm down before making another decision.", "gauge", dict(lbl="CALM", start=0.9, end=0.3, acc="CALM DECISION")),
    ("How to ask for help.", "bubbles", dict(texts=["CAN YOU HELP ME?"], acc="HELP")),
    ("How to begin again without pretending the previous experience didn't matter.", "startline", dict(behind=False, acc="BEGIN AGAIN PREVIOUS")),
    ("A mistake can interrupt your progress.", "chart", dict(kind="wave", lbl="A DIP", acc="INTERRUPT PROGRESS")),
    ("It doesn't have to permanently define its direction.", "chart", dict(kind="up", lbl="STILL UP", acc="PERMANENTLY DIRECTION")),
    ("Focus on how you recover, not just on how you perform.", "cta", dict(kind="save", lbl="HOW YOU RECOVER", acc="RECOVER PERFORM")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="MISTAKES MADE", start=0, end=40, lbl2="RECOVERY SPEED", start2=5, end2=92, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
