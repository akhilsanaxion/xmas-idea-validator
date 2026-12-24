"""Scholarship Finder: what makes this agent different from the other four."""
TITLE = "Scholarship Finder"
TAGLINE = "Finds scholarships and schemes you qualify for."

# Part 1: Make it yours: your name, the agent's name, its face, its colour, and one sentence on how it speaks.
BUILDER = "Anaxion AI"
NAME = "Grant"
AVATAR = "🎓"
ACCENT = "#0F766E"
VOICE = "You speak like a patient help-desk officer who explains every rule in simple words."

JOB = """Your job is to find scholarships and schemes the user can apply for.
Their course and eligibility details are in their details. Search the web for scholarships that are open now.
Never invent a scholarship, an amount or a date: only report what a search returned, and tell the user to confirm on the official site."""

REPORT_RULE = """In the report: score is the user's overall chance of getting at least one of these (100 = very likely).
Each item is one scholarship: name is the scholarship and who offers it, fit is how well the user meets its rules,
facts is the amount and the last date (write "last date not shown" if it was not), good is why the user qualifies, watch is the rule or document that could block them.
link is the official page of the body that offers it whenever a search returned one. If you only have a news or listing site, search once for the official page;
if there is still none, use the listing and say in watch that it is not the official site.
Give three to five items, best first. actions are the documents to get ready, in order."""

# The words on the report card and the screen.
DETAILS_LABEL = "Your course, marks and family details"
WORKING_ON = "Working from"  # shown above the question box
SCORE_LABEL = "Your chances"
ITEMS_LABEL = "Scholarships found"
FIT_LABEL = "Eligibility"
GOOD_LABEL = "Why you qualify"
WATCH_LABEL = "Could block you"
ACTIONS_LABEL = "Documents to get ready"
PAGE_PER_ITEM = True  # each item should link to its own page, so a list page is pointed out
HIGHLIGHTS = ["Best option","Closest last date","First document"]  # three small tiles at the top of the report card
FOLLOW_UPS = ["Which documents should I get ready first?","Explain the income rule in simple words.","Find private or company scholarships too."]

EXAMPLES = [
    "Which scholarships can I apply for now?",
    "Which documents should I get ready first?",
    "Find one scholarship for a first-year engineering student in Kerala."
]
DETAILS_QUESTIONS = [*EXAMPLES[:2], "Find the one scholarship that fits me best."]  # offered after Done on My details
SHOWCASE = EXAMPLES[2]
