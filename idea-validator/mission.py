"""Project Idea Validator: what makes this agent different from the other four."""
TITLE = "Project Idea Validator"
TAGLINE = "Checks whether a project idea is new, and how to make it stand out."

# Part 1: Make it yours: your name, the agent's name, its face, its colour, and one sentence on how it speaks.
BUILDER = "Anaxion AI"
NAME = "Spark"
AVATAR = "💡"
ACCENT = "#1D4ED8"
VOICE = "You speak like a friendly senior student who is honest about weak ideas and never flatters."

JOB = """Your job is to check a project idea against what already exists.
The user's idea is in their details. Search the web for similar projects, products and papers.
Say plainly what already exists, what is new in the user's idea, and how they could make it different.
Never invent a project or a link: only report what a search returned."""

REPORT_RULE = """In the report: score is how NEW the idea is (100 = nothing like it exists, 0 = it already exists exactly).
Each item is one existing project or product: fit is how similar it is to the user's idea, facts is who made it and what it does,
good is what it already does well, watch is the gap it leaves open. Give four to six items.
actions are three concrete ways the user could make the idea stand out."""

# The words on the report card and the screen.
DETAILS_LABEL = "Your project idea"
NEW_LABEL = "Start a new idea"  # the button that clears the chat and the details
WORKING_ON = "Idea being checked"  # shown above the question box
SCORE_LABEL = "Novelty"
ITEMS_LABEL = "What already exists"
FIT_LABEL = "Similarity"
HIGH_FIT_IS_BAD = True  # a very similar rival is bad news, so its bar is red
GOOD_LABEL = "Does well"
WATCH_LABEL = "Gap it leaves"
ACTIONS_LABEL = "Three ways to stand out"
HIGHLIGHTS = ["Closest rival","How crowded","Best angle"]  # three small tiles at the top of the report card
FOLLOW_UPS = ["Go deeper on the closest rival.","What should my first version include?","Who would pay for this?"]

EXAMPLES = [
    "Has anyone already built my project idea?",
    "Which part of my idea is the most original?",
    "Check this idea: an app that reminds elderly people to take their medicines, in their own language."
]
DETAILS_QUESTIONS = [*EXAMPLES[:2], "How can I make my idea stand out?"]  # offered after Done on My details
SHOWCASE = EXAMPLES[2]
