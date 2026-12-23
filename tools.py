"""Class 3: tools. A tool is a normal Python function plus a description the model reads."""
import json
import re
from pathlib import Path

import requests

import config

NOTES = Path(__file__).parent / "notes"
MAX_SEARCHES = 5  # for one question; keeps answers quick and the shared key cheap
searches_left = MAX_SEARCHES


def web_search(query):
    global searches_left
    if searches_left <= 0:
        return "Search limit reached for this question. Do not search again: write the result from what you already have and save it now."
    searches_left -= 1
    if not config.SEARCH_KEY:
        return "Search is not set up: SEARCH_KEY is missing."
    try:
        response = requests.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {config.SEARCH_KEY}"},
            json={"query": query, "max_results": 5},
            timeout=20,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
    except Exception as error:
        return f"Search failed: {error}"
    if not results:
        return "No results."
    return "\n\n".join(
        f"{n}. {r.get('title', '')}\n{r.get('url', '')}\n{(r.get('content') or '')[:400]}"
        for n, r in enumerate(results, 1)
    )


def save_note(title, content):
    NOTES.mkdir(exist_ok=True)
    name = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] or "note"
    file = NOTES / f"{name}.md"
    heading = "" if content.lstrip().startswith("#") else f"# {title}\n\n"
    file.write_text(f"{heading}{content.strip()}\n", encoding="utf-8")
    return f"Saved the note as {file.name}."


# Part 3: Describe each tool in one or two sentences, so the model knows WHEN to use it.
SEARCH_DESCRIPTION = "Search the web for current information. Use it for anything that is not in the user's own documents."
SAVE_DESCRIPTION = "Save the finished result as a note. Use it once, at the end, when the result is complete."

RUN = {"web_search": web_search, "save_note": save_note}


def tool_list():
    """The tools in the shape the model expects. Empty until the descriptions are written."""
    if not (SEARCH_DESCRIPTION and SAVE_DESCRIPTION):
        return []
    text = {"type": "string"}
    return [
        {"type": "function", "function": {
            "name": "web_search", "description": SEARCH_DESCRIPTION,
            "parameters": {"type": "object", "properties": {"query": text}, "required": ["query"]}}},
        {"type": "function", "function": {
            "name": "save_note", "description": SAVE_DESCRIPTION,
            "parameters": {"type": "object", "properties": {"title": text, "content": text}, "required": ["title", "content"]}}},
    ]


def run_tool(name, arguments):
    try:
        return str(RUN[name](**json.loads(arguments or "{}")))
    except Exception as error:
        return f"The tool {name} failed: {error}"
