from kit import build, follow_sub, hook

TITLE = ("THE VALUE OF A", "QUIET RESET")
OUTPUT = "329_The_Value_Of_A_Quiet_Reset_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Sometimes you don't need a dramatic transformation.", "list", dict(items=["DRAMATIC TRANSFORMATION"], mode="strike", acc="DRAMATIC TRANSFORMATION")),
    ("You don't need to delete everything. Change your entire routine. Make a huge announcement. Or suddenly become a completely different person.", "list", dict(items=["DELETE EVERYTHING", "NEW ROUTINE", "BIG ANNOUNCEMENT", "NEW PERSON"], mode="strike", acc="DELETE ROUTINE ANNOUNCEMENT DIFFERENT")),
    ("Sometimes you need a quiet reset.", "sunrise", dict(drop=True, acc="QUIET RESET")),
    ("Clean your workspace.", "list", dict(items=["CLEAN WORKSPACE"], mode="check", acc="WORKSPACE")),
    ("Review your responsibilities.", "list", dict(items=["CLEAN WORKSPACE", "REVIEW RESPONSIBILITIES"], mode="check", acc="RESPONSIBILITIES")),
    ("Get some rest.", "list", dict(items=["CLEAN WORKSPACE", "REVIEW RESPONSIBILITIES", "REST"], mode="check", acc="REST")),
    ("Organize what has been neglected.", "list", dict(items=["CLEAN WORKSPACE", "REVIEW RESPONSIBILITIES", "REST", "ORGANIZE"], mode="check", acc="ORGANIZE NEGLECTED")),
    ("Decide what matters again.", "compass", dict(lbl="WHAT MATTERS", acc="MATTERS")),
    ("A reset doesn't need to be dramatic to be meaningful.", "pulse", dict(acc="RESET MEANINGFUL")),
    ("It can simply be a moment where you stop carrying unnecessary chaos into the next day.", "tangle", dict(lbl="LEAVE IT HERE", acc="CARRYING CHAOS")),
    ("You don't have to rebuild your entire life.", "list", dict(items=["REBUILD EVERYTHING"], mode="strike", acc="REBUILD")),
    ("You can begin by making the next part of it a little clearer.", "hud", dict(lbl="CLARITY", start=20, end=70, icons=None, crowd=0, acc="NEXT CLEARER")),
    ("Take ten minutes today to reset one area of your life.", "cta", dict(kind="save", lbl="10-MINUTE RESET", acc="TEN RESET")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="CHAOS", start=95, end=15, lbl2="CLARITY", start2=10, end2=85, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
