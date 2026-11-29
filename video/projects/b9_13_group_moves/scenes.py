from kit import build, follow_sub, hook

TITLE = ("WHEN THE GROUP", "MOVES WITHOUT YOU")
OUTPUT = "293_When_The_Group_Moves_Without_You_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("There is a moment when you realize that everyone is moving at a different pace.", "timeline", dict(compare=True, acc="EVERYONE DIFFERENT PACE")),
    ("Someone has already achieved something you wanted.", "crown", dict(lbl="THEM", acc="ACHIEVED WANTED")),
    ("Someone is making decisions you haven't made.", "path", dict(kind="fork", labels=("THEM", "YOU?"), acc="DECISIONS")),
    ("Someone appears to be moving forward while you're still figuring things out.", "beam", dict(lbl="THEM", crowd=1, acc="FORWARD FIGURING")),
    ("And suddenly, your own progress feels slower.", "progress", dict(lbl="YOUR PROGRESS", value=0.35, acc="PROGRESS SLOWER")),
    ("But progress isn't a group activity.", "list", dict(items=["A GROUP RACE"], mode="strike", acc="PROGRESS GROUP")),
    ("There isn't a universal schedule where everyone is supposed to reach the same milestones at the same time.", "doc", dict(title="LIFE SCHEDULE", empty=True, stamp="DOESN'T EXIST", acc="UNIVERSAL SCHEDULE MILESTONES")),
    ("The person ahead of you may have started earlier.", "startline", dict(behind=True, acc="STARTED EARLIER")),
    ("They may have different circumstances.", "iceberg", dict(top="THEIR RESULT", bottom="THEIR CIRCUMSTANCES", acc="CIRCUMSTANCES")),
    ("They may be working toward something completely different.", "path", dict(kind="fork", labels=("THEIR GOAL", "YOUR GOAL"), walker=False, acc="DIFFERENT")),
    ("Their progress doesn't provide a measurement of your worth.", "hud", dict(lbl="YOUR WORTH", start=100, end=100, icons=None, crowd=0, tag="UNCHANGED", acc="MEASUREMENT WORTH")),
    ("It provides evidence that progress is possible.", "doc", dict(title="EVIDENCE", empty=False, stamp="POSSIBLE", drop=True, acc="EVIDENCE POSSIBLE")),
    ("You can learn from someone else's journey without turning it into a reason to dislike your own.", "map", dict(a_lbl="YOUR PATH", b_lbl="YOUR PACE", acc="LEARN JOURNEY DISLIKE")),
    ("Send this to someone who needs to stop comparing timelines.", "cta", dict(kind="share", lbl="SEND IT TO THEM", acc="SEND COMPARING TIMELINES")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="EVERYONE ELSE", start=20, end=90, lbl2="YOU", start2=20, end2=30, icons="thumb", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
