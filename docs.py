"""Class 2: answer from your own documents.

Every file in the data folder is cut into passages. For each question we
pick the passages that share the most words with it and hand them to the model.
"""
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
SMALL_WORDS = {"the", "and", "for", "are", "with", "that", "this", "you", "your", "have", "has", "can", "any", "from"}


def load_passages():
    passages = []
    for file in sorted(DATA.glob("*.md")) + sorted(DATA.glob("*.txt")):
        for block in file.read_text(encoding="utf-8").split("\n\n"):
            if block.strip():
                passages.append({"source": file.name, "text": block.strip()})
    return passages


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in SMALL_WORDS}


def score(question, passage_text):
    # Part 2: Return how many words the question and the passage share. Use words().
    return len(words(question) & words(passage_text))


def find_passages(question, top=4):
    passages = load_passages()
    ranked = sorted(passages, key=lambda p: score(question, p["text"]), reverse=True)
    return ranked[:top]
