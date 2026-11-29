from kit import build, follow_sub, hook

TITLE = ("A WANT VS", "A PRIORITY")
OUTPUT = "295_The_Difference_Between_A_Want_And_A_Priority_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("People can want many things.", "network", dict(nodes=["SKILL", "HEALTH", "GRADES", "BUSINESS", "PEOPLE"], tangled=True, acc="WANT")),
    ("They want to learn a skill. Become healthier. Improve their grades. Build a business. Spend more time with people they care about.", "list", dict(items=["A SKILL", "HEALTH", "GRADES", "A BUSINESS", "PEOPLE"], mode="empty", acc="SKILL HEALTHIER GRADES BUSINESS")),
    ("But wanting something doesn't automatically make it a priority.", "scale", dict(left="WANT", right="PRIORITY", tip=0, acc="WANTING PRIORITY")),
    ("A priority is something that receives actual space in your life.", "bricks", dict(rows=3, lbl="REAL SPACE", uneven=False, acc="PRIORITY SPACE")),
    ("It receives time. It receives attention. It influences decisions.", "list", dict(items=["TIME", "ATTENTION", "DECISIONS"], mode="check", acc="TIME ATTENTION DECISIONS")),
    ("You don't need to dedicate every waking moment to one goal.", "list", dict(items=["EVERY WAKING MOMENT"], mode="strike", acc="EVERY ONE")),
    ("But if something is genuinely important to you, it should eventually appear in your schedule, not only in your imagination.", "doc", dict(title="SCHEDULE", empty=False, stamp="IT'S IN HERE", drop=True, acc="GENUINELY SCHEDULE IMAGINATION")),
    ("This is where people discover the uncomfortable difference between saying something matters and organizing their life around it.", "hud", dict(lbl="SAYING IT MATTERS", start=60, end=95, lbl2="LIVING LIKE IT DOES", start2=10, end2=15, icons=None, crowd=0, acc="SAYING ORGANIZING")),
    ("Your priorities aren't revealed only by what you say.", "bubbles", dict(texts=["IT'S MY PRIORITY!"], acc="PRIORITIES SAY")),
    ("They're revealed by what repeatedly gets your time.", "receipt", dict(items=[("SCROLLING", "3 HRS"), ("YOUR GOAL", "10 MIN")], total="THE TRUTH", acc="REVEALED REPEATEDLY TIME")),
    ("Check your schedule. Does it reflect what you say matters?", "cta", dict(kind="save", lbl="CHECK YOUR SCHEDULE", acc="SCHEDULE REFLECT")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="\"IT'S A PRIORITY\"", start=50, end=100, lbl2="TIME IT GETS", start2=0, end2=4, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
