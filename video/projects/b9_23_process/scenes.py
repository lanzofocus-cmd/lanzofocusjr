from kit import build, follow_sub, hook

TITLE = ("WHEN YOU LOVE", "THE PROCESS")
OUTPUT = "303_The_Moment_You_Become_More_Interested_In_The_Process_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("At first, you might care mostly about the result.", "crown", dict(lbl="THE RESULT", acc="RESULT")),
    ("You want the finished project. The achievement. The recognition. The reward.", "list", dict(items=["FINISHED PROJECT", "ACHIEVEMENT", "RECOGNITION", "REWARD"], mode="empty", acc="PROJECT ACHIEVEMENT RECOGNITION REWARD")),
    ("But eventually, something changes.", "pulse", dict(acc="CHANGES")),
    ("You begin enjoying the process itself.", "loop", dict(items=["PRACTICE", "IMPROVE", "LEARN", "PRACTICE"], lbl="THE PROCESS", acc="ENJOYING PROCESS")),
    ("You notice small improvements.", "chart", dict(kind="up", lbl="SMALL GAINS", acc="SMALL IMPROVEMENTS")),
    ("You appreciate solving problems.", "puzzle", dict(missing=False, lbl="SOLVED", acc="SOLVING")),
    ("You become interested in how things work.", "brain", dict(says="HOW DOES THIS WORK?", acc="INTERESTED WORK")),
    ("The result still matters.", "list", dict(items=["THE RESULT"], mode="check", acc="MATTERS")),
    ("But now the work isn't merely something you tolerate until the reward arrives.", "hourglass", dict(acc="TOLERATE REWARD")),
    ("It becomes part of the experience.", "hud", dict(lbl="ENJOYING THE WORK", start=10, end=90, icons="heart", crowd=0, acc="EXPERIENCE")),
    ("This is a powerful shift because results are often delayed.", "timeline", dict(n=10, progress=0.3, tag="RESULT: LATER", acc="POWERFUL DELAYED")),
    ("If your only source of satisfaction is the finish line, the journey can feel empty.", "path", dict(kind="dashed", acc="FINISH EMPTY")),
    ("But when you begin appreciating the process, you can find meaning in the days when progress isn't obvious.", "sunrise", dict(drop=True, acc="APPRECIATING MEANING OBVIOUS")),
    ("What skill or activity have you started enjoying more because of the process?", "cta", dict(kind="comment", lbl="THE PROCESS YOU LOVE", acc="ENJOYING PROCESS")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="DAYS WORKING", start=5, end=98, lbl2="DAYS WITH A RESULT", start2=0, end2=3, icons=None, count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
