from kit import build, follow_sub, hook

TITLE = ("THE INVISIBLE", "PRICE TAG")
OUTPUT = "281_The_Invisible_Price_Tag_16x9.mp4"
MUSIC = "twofaced"
SPEC = [
    ("Everything you choose has a price.", "price", dict(text="$ ?", sub="EVERY CHOICE", acc="EVERYTHING PRICE")),
    ("Not just money. Time. Energy. Attention. Opportunities you could have taken instead.", "receipt", dict(items=[("TIME", "?"), ("ENERGY", "?"), ("ATTENTION", "?"), ("OTHER CHANCES", "?")], acc="MONEY TIME ENERGY ATTENTION OPPORTUNITIES")),
    ("When you spend three hours doing something, those three hours are gone.", "hourglass", dict(acc="THREE HOURS GONE")),
    ("When you repeatedly choose comfort, you might be paying with experiences you never get to have.", "scale", dict(left="COMFORT", right="EXPERIENCES", tip=-1, acc="COMFORT PAYING EXPERIENCES")),
    ("When you give all your attention to something meaningless, you're spending a resource that cannot be refunded.", "receipt", dict(items=[("ATTENTION", "SPENT")], total="NO REFUNDS", acc="MEANINGLESS REFUNDED")),
    ("The problem is that most prices aren't displayed immediately.", "price", dict(text="???", sub="PRICE HIDDEN", acc="PRICES DISPLAYED IMMEDIATELY")),
    ("The cost of procrastination appears later.", "timeline", dict(n=8, progress=0.8, tag="THE BILL ARRIVES", acc="PROCRASTINATION LATER")),
    ("The cost of neglecting a skill appears when an opportunity arrives.", "door", dict(open_=True, lbl="NOT READY", acc="NEGLECTING SKILL OPPORTUNITY")),
    ("The cost of constantly saying yes appears when you finally realize you have no time left for yourself.", "progress", dict(lbl="TIME FOR YOURSELF", value=0.02, acc="YES TIME YOURSELF")),
    ("Before making a decision, ask yourself something simple:", "question", dict(acc="DECISION SIMPLE")),
    ("Not just, \"What do I get?\"", "list", dict(items=["WHAT DO I GET?"], mode="strike", acc="GET")),
    ("But, \"What am I paying for this?\"", "price", dict(text="WHAT AM I PAYING?", drop=True, acc="PAYING")),
    ("Because sometimes the most expensive things in life aren't the things with the highest price.", "coins", dict(stacks=6, lbl="HIGHEST PRICE?", acc="EXPENSIVE HIGHEST")),
    ("They're the things that quietly take everything else away.", "battery", dict(lbl="EVERYTHING ELSE", start=1.0, end=0.05, drains=5, acc="QUIETLY EVERYTHING")),
    ("What is something you think people underestimate the cost of?", "cta", dict(kind="comment", lbl="THE HIDDEN COST", acc="UNDERESTIMATE COST")),
    ("", "follow"),
]
_HOOK = ("hud", dict(lbl="WHAT YOU GET", start=20, end=90, lbl2="WHAT YOU PAY", start2=0, end2=98, icons="q", count=2.4))
LINES, SCENES = build(SPEC)
FOLLOW_SUB = follow_sub(SPEC[-1][0])
HOOK = hook(TITLE, *_HOOK)
