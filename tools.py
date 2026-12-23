"""Class 3: tools. A tool is a normal Python function plus a description the model reads."""
import json
import threading

import requests

import config

MAX_SEARCHES = 5  # for one question: keeps answers quick and the shared key cheap
MAX_PAGES = 2
MAX_ITEMS = 6
state = threading.local()  # one visitor's question never mixes with another's


def start_question():
    state.searches, state.pages, state.sources, state.report, state.read = MAX_SEARCHES, MAX_PAGES, [], None, ""


def _state():
    if not hasattr(state, "searches"):
        start_question()
    return state


def _tavily(path, body):
    response = requests.post(f"https://api.tavily.com/{path}", json=body, timeout=25,
                             headers={"Authorization": f"Bearer {config.SEARCH_KEY}"})
    response.raise_for_status()
    return response.json().get("results", [])


def web_search(query):
    s = _state()
    if not config.SEARCH_KEY:
        return "Search is not set up: SEARCH_KEY is missing."
    if s.searches <= 0:
        return "Search limit reached for this question. Do not search again: write the report from what you have."
    s.searches -= 1
    try:
        results = _tavily("search", {"query": query, "max_results": 5})
    except Exception as error:
        return f"Search failed: {error}"
    if not results:
        return "No results."
    for r in results:
        s.sources.append({"title": r.get("title", ""), "url": r.get("url", "")})
    found = "\n\n".join(f"{n}. {r.get('title', '')}\n{r.get('url', '')}\n{(r.get('content') or '')[:400]}"
                        for n, r in enumerate(results, 1))
    s.read += found
    return found


def read_page(url):
    s = _state()
    if not config.SEARCH_KEY:
        return "Reading pages is not set up: SEARCH_KEY is missing."
    if s.pages <= 0:
        return "Page limit reached for this question. Write the report from what you have."
    s.pages -= 1
    try:
        results = _tavily("extract", {"urls": [url]})
    except Exception as error:
        return f"Could not open the page: {error}"
    if not results:
        return "The page could not be read."
    s.sources.append({"title": url, "url": url})
    page = (results[0].get("raw_content") or "")[:3500]
    s.read += page
    return page


def _number(value):
    try:
        return max(0, min(100, int(float(value))))
    except (TypeError, ValueError):
        return 0


def save_report(title="", headline="", score=0, summary="", highlights=None, items=None, actions=None):
    s = _state()
    seen = {source["url"].rstrip("/") for source in s.sources}
    clean = []
    for item in (items or [])[:MAX_ITEMS]:
        if isinstance(item, dict):
            link = str(item.get("link") or "")
            clean.append({"name": str(item.get("name") or ""), "link": link, "fit": _number(item.get("fit")),
                          "facts": str(item.get("facts") or ""), "good": str(item.get("good") or ""),
                          "watch": str(item.get("watch") or ""), "verified": bool(link) and (link.rstrip("/") in seen or link in s.read)})
    s.report = {"title": str(title), "headline": str(headline), "score": _number(score), "summary": str(summary),
                "highlights": [str(h) for h in highlights or []][:3], "items": clean, "actions": [str(a) for a in actions or []], "sources": list(s.sources)}
    return "Report saved and shown to the user. Now tell the user the result in two or three sentences."


def take_report():
    """The report saved while answering the last question, if any."""
    report = _state().report
    state.report = None
    return report


# Part 3: Describe each tool in one or two sentences, so the model knows WHEN to use it.
SEARCH_DESCRIPTION = "Search the web for current information. Use it for anything that is not in the user's own details."
PAGE_DESCRIPTION = "Open one web page from the search results and read it in full. Use it when a result looks important but the snippet is too short."
REPORT_DESCRIPTION = "Save the finished result as a report card for the user. Use it exactly once, at the end, when the research is complete."

RUN = {"web_search": web_search, "read_page": read_page, "save_report": save_report}


def tool_list():
    """The tools in the shape the model expects. Empty until the descriptions are written."""
    if not (SEARCH_DESCRIPTION and PAGE_DESCRIPTION and REPORT_DESCRIPTION):
        return []
    text, number = {"type": "string"}, {"type": "integer", "description": "0 to 100"}
    item = {"type": "object", "required": ["name", "fit", "good", "watch"], "properties": {
        "name": text, "link": {"type": "string", "description": "A URL that a search returned, or empty"},
        "fit": number, "facts": {"type": "string", "description": "Key facts in one short line"},
        "good": text, "watch": text}}

    def tool(name, description, properties, required):
        return {"type": "function", "function": {"name": name, "description": description, "parameters": {
            "type": "object", "properties": properties, "required": required}}}

    return [
        tool("web_search", SEARCH_DESCRIPTION, {"query": text}, ["query"]),
        tool("read_page", PAGE_DESCRIPTION, {"url": text}, ["url"]),
        tool("save_report", REPORT_DESCRIPTION,
             {"title": text, "headline": text, "score": number, "summary": text,
              "highlights": {"type": "array", "items": text, "description": "Exactly three short values, four words at most each"},
              "items": {"type": "array", "items": item}, "actions": {"type": "array", "items": text}},
             ["title", "headline", "score", "summary", "highlights", "items", "actions"]),
    ]


def run_tool(name, arguments):
    try:
        return str(RUN[name](**json.loads(arguments or "{}")))
    except Exception as error:
        return f"The tool {name} failed: {error}"
