from kit import build, follow_sub, hook

TITLE = ("THE MOMENT YOU", "BECOME THE PROBLEM")
OUTPUT = "294_The_Moment_You_Become_The_Problem_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("It's easy to identify problems outside yourself.", "ring", dict(tags=["THE TEACHER", "THAT PERSON", "BAD TIMING", "UNFAIR"], acc="PROBLEMS OUTSIDE")),
    ("The difficult teacher. The annoying person. The unfair situation. The bad timing.", "list", dict(items=["THE TEACHER", "THAT PERSON", "THE SITUATION", "THE TIMING"], mode="tag", tag="THEIR FAULT", acc="TEACHER ANNOYING UNFAIR TIMING")),
    ("But occasionally, the most uncomfortable realization is that your own behavior is contributing to the situation.", "mirror", dict(reflect="solid", lbl="AND ME?", acc="UNCOMFORTABLE BEHAVIOR CONTRIBUTING")),
    ("Maybe you're refusing to listen.", "shield", dict(front="NOT LISTENING", back="YOU", acc="LISTEN")),
    ("Maybe you're making assumptions.", "brain", dict(says="I ALREADY KNOW.", acc="ASSUMPTIONS")),
    ("Maybe you're expecting someone to change while refusing to change yourself.", "scale", dict(left="THEM CHANGE", right="ME CHANGE", tip=-1, acc="EXPECTING REFUSING")),
    ("Maybe you keep repeating the same mistake because admitting it would be uncomfortable.", "loop", dict(items=["MISTAKE", "DENY", "MISTAKE", "DENY"], acc="REPEATING ADMITTING")),
    ("This realization can hurt.", "gauge", dict(lbl="DISCOMFORT", start=0.2, end=0.8, acc="HURT")),
    ("But it also creates something powerful: control.", "key", dict(lbl="CONTROL", drop=True, acc="POWERFUL CONTROL")),
    ("If the problem is entirely outside you, you can only wait for it to change.", "hourglass", dict(acc="OUTSIDE WAIT")),
    ("If part of the problem is something you can improve, then you have a place to begin.", "startline", dict(behind=False, acc="IMPROVE BEGIN")),
    ("Taking responsibility isn't accepting blame for everything.", "list", dict(items=["BLAME FOR EVERYTHING"], mode="strike", acc="RESPONSIBILITY BLAME")),
    ("It's refusing to ignore the part you can influence.", "hud", dict(lbl="YOUR INFLUENCE", start=0, end=40, icons=None, crowd=0, tag="START HERE", acc="IGNORE INFLUENCE")),
    ("Honest self-reflection is uncomfortable, but it's where improvement begins.", "cta", dict(kind="save", lbl="START WITH YOUR PART", acc="SELF-REFLECTION IMPROVEMENT")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="THEIR FAULT", start=100, end=60, lbl2="MY PART", start2=0, end2=40, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
