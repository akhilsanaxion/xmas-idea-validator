"""Class 2: answer from your own details.

Your details (typed on the "My details" tab, or the files in the data folder)
are cut into passages. For each question we pick the passages that share the
most words with it and hand them to the model.
"""
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
SAMPLES = Path(__file__).parent / "samples"
SMALL_WORDS = {"the", "and", "for", "are", "with", "that", "this", "you", "your", "have", "has", "can", "any", "from"}


def default_text():
    """Everything in the data folder, as one text."""
    files = sorted(DATA.glob("*.md")) + sorted(DATA.glob("*.txt"))
    return "\n\n".join(file.read_text(encoding="utf-8").strip() for file in files)


def samples():
    """Ready-made sample details, by name, to try the agent with."""
    return {file.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip(): file.read_text(encoding="utf-8").strip().lstrip("# ")
            for file in sorted(SAMPLES.glob("*.md"))}


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in SMALL_WORDS}


def score(question, passage_text):
    # Part 2: Return how many words the question and the passage share. Use words().
    return len(words(question) & words(passage_text))


def find_passages(question, my_details="", top=12):
    text = my_details.strip() or default_text()
    passages = [block.strip() for block in text.split("\n\n") if block.strip()]
    return sorted(passages, key=lambda passage: score(question, passage), reverse=True)[:top]
