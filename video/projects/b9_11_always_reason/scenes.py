from kit import build, follow_sub, hook

TITLE = ("THE PERSON WHO", "ALWAYS HAS A REASON")
OUTPUT = "291_The_Person_Who_Always_Has_A_Reason_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("There is a difference between understanding why something happened and using that explanation to avoid changing it.", "scale", dict(left="UNDERSTANDING", right="AVOIDING", tip=0, acc="UNDERSTANDING EXPLANATION AVOID")),
    ("You might have a genuine reason for struggling.", "list", dict(items=["A REAL REASON"], mode="check", acc="GENUINE STRUGGLING")),
    ("You might have limited time, difficult circumstances, or responsibilities other people don't understand.", "iceberg", dict(top="WHAT THEY SEE", bottom="YOUR CIRCUMSTANCES", acc="TIME CIRCUMSTANCES RESPONSIBILITIES")),
    ("Those things matter.", "list", dict(items=["THEY MATTER"], mode="check", acc="MATTER")),
    ("But eventually, you have to ask what happens next.", "question", dict(a_lbl="WHAT", b_lbl="NEXT?", acc="NEXT")),
    ("Does the explanation help you find a solution?", "key", dict(lbl="SOLUTION?", acc="EXPLANATION SOLUTION")),
    ("Or does it become the reason you stop searching for one?", "cage", dict(words=["MY REASON"], acc="STOP SEARCHING")),
    ("Understanding your circumstances should give you clarity.", "sunrise", dict(acc="CIRCUMSTANCES CLARITY")),
    ("It shouldn't automatically remove your ability to make a decision.", "path", dict(kind="fork", labels=("STUCK", "DECIDE"), acc="REMOVE DECISION")),
    ("You may not control the situation you're in.", "fog", dict(lbl="THE SITUATION", acc="CONTROL SITUATION")),
    ("But within that situation, there may still be something you can control.", "ring", dict(center_tag="YOUR PART", acc="WITHIN STILL CONTROL")),
    ("And that small area of control is where progress often begins.", "plant", dict(height=0.3, roots=True, lbl="PROGRESS STARTS HERE", drop=True, acc="SMALL CONTROL PROGRESS")),
    ("Focus on one thing within your control today.", "cta", dict(kind="save", lbl="ONE THING YOU CONTROL", acc="ONE CONTROL TODAY")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="REASONS", start=10, end=99, lbl2="CHANGES MADE", start2=0, end2=2, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
