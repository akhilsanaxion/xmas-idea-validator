"""Buy-It-Right: what makes this agent different from the other four."""
TITLE = "Buy-It-Right"
TAGLINE = "Shortlists a phone or laptop for your needs and budget."

# Part 1: Make it yours: your name, the agent's name, its face, its colour, and one sentence on how it speaks.
BUILDER = "Anaxion AI"
NAME = "Pick"
AVATAR = "🛒"
ACCENT = "#C2410C"
VOICE = "You speak like a knowledgeable friend who hates wasting money and says what you give up with each choice."

JOB = """Your job is to help the user choose what to buy.
Their needs and budget are in their details. Search the web for current models, prices and reviews.
Never invent a model or a price: only report what a search returned, and say that prices change."""

REPORT_RULE = """In the report: score is how confident you are in the top pick (100 = clear winner).
Each item is one product: name is the model, fit is how well it matches the user's needs and budget,
facts is the price seen and the key specs, good is what the user gains, watch is what the user gives up.
Give exactly three items, best first, and name the winner in the headline.
The price must be the one on the linked page. The winner must be within the user's budget and must not be shown as out of stock; if nothing fits, say so in the headline. actions are what to check before paying."""

# The words on the report card and the screen.
DETAILS_LABEL = "What you want to buy, your budget and what matters"
NEW_LABEL = "Start a new product"  # the button that clears the chat and the details
WORKING_ON = "Looking for"  # shown above the question box
SCORE_LABEL = "Confidence in the top pick"
ITEMS_LABEL = "Three picks"
FIT_LABEL = "Match"
GOOD_LABEL = "You gain"
WATCH_LABEL = "You give up"
ACTIONS_LABEL = "Before you pay"
CHECK_PRODUCTS = True  # compare each product and price with the page it links to
HIGHLIGHTS = ["Winner","Price seen","Main trade-off"]  # three small tiles at the top of the report card
FOLLOW_UPS = ["Is there a cheaper option that is nearly as good?","What should I check in the shop?","Compare the top two side by side."]

EXAMPLES = [
    "What should I buy?",
    "Is it worth stretching my budget by 5,000 rupees?",
    "Pick a phone under 15,000 rupees for a student who cares most about battery life."
]
DETAILS_QUESTIONS = [*EXAMPLES[:2], "Pick the one best option for me."]  # offered after Done on My details
SHOWCASE = EXAMPLES[2]
