"""Class 3: tools. A tool is a normal Python function plus a description the model reads."""
import json
import threading
from concurrent.futures import ThreadPoolExecutor, wait

import requests

import config
import mission

MAX_SEARCHES = 5  # for one question: keeps answers quick and the shared key cheap
MAX_PAGES = 2
MAX_ITEMS = 6
MAX_RESULTS = 5  # results the model reads from one search
LINK_WAIT = 5  # seconds to wait for links to open before giving them the benefit of the doubt
state = threading.local()  # one visitor's question never mixes with another's


def start_question():
    state.searches, state.pages, state.sources, state.report, state.read = MAX_SEARCHES, MAX_PAGES, [], None, ""


def _state():
    if not hasattr(state, "searches"):
        start_question()
    return state


class SearchClosed(Exception):
    """The search service refused the key, so trying again in this question will not help."""


def _closed(error):
    _state().searches = _state().pages = 0
    reason = {401: "the search key is not accepted", 429: "too many searches at the same moment"}.get(error.args[0], "the search key has no searches left")
    return (f"Web search is not available: {reason}. Do not search again and do not save a report. "
            "Tell the user this reason in one or two sentences and to try again later or tell the workshop team.")


def _tavily(path, body):
    response = requests.post(f"https://api.tavily.com/{path}", json=body, timeout=25,
                             headers={"Authorization": f"Bearer {config.SEARCH_KEY}"})
    if response.status_code in (401, 429, 432, 433):  # wrong key, too many at once, or the key's allowance is used up
        raise SearchClosed(response.status_code)
    response.raise_for_status()
    return response.json().get("results", [])


def _is_broken(url, retry=True):
    """True only when a visitor would certainly not get the page. Many real sites are slow or refuse programs, so doubt counts as fine."""
    try:
        page = requests.get(url, timeout=(3, 4), stream=True, headers={"User-Agent": "Mozilla/5.0"})
        page.close()
        return page.status_code in (404, 410)
    except requests.exceptions.SSLError as error:
        # A browser can still open a site whose certificate chain is incomplete, or whose security is only old.
        return not any(text in str(error) for text in ("local issuer certificate", "LEGACY_RENEGOTIATION", "DH_KEY_TOO_SMALL"))
    except requests.exceptions.ConnectionError as error:
        if "Failed to resolve" not in str(error):
            return False
        return _is_broken(url, retry=False) if retry else True  # a lookup can fail once by accident
    except Exception:
        return False


def broken_links(urls):
    """The links that do not open, all checked at the same time."""
    urls = {url for url in urls if url.startswith("http")}
    if not urls:
        return set()
    pool = ThreadPoolExecutor(len(urls))
    checks = {pool.submit(_is_broken, url): url for url in urls}
    finished, _ = wait(checks, timeout=LINK_WAIT)
    pool.shutdown(wait=False)
    return {checks[check] for check in finished if check.result()}


def web_search(query):
    s = _state()
    if not config.SEARCH_KEY:
        return "Search is not set up: SEARCH_KEY is missing."
    if s.searches <= 0:
        return "Search limit reached for this question. Do not search again: write the report from what you have."
    s.searches -= 1
    try:
        results = _tavily("search", {"query": query, "max_results": MAX_RESULTS + 3})  # a few spare, in case some do not open
    except SearchClosed as error:
        return _closed(error)
    except Exception as error:
        return f"Search failed: {error}"
    broken = broken_links([r.get("url", "") for r in results])
    results = [r for r in results if r.get("url", "") not in broken][:MAX_RESULTS]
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
    except SearchClosed as error:
        return _closed(error)
    except Exception as error:
        return f"Could not open the page: {error}"
    if not results:
        return "The page could not be read."
    s.sources.append({"title": url, "url": url})
    page = (results[0].get("raw_content") or "")[:3500]
    s.read += page
    return page


# What the tools tell the agent, and what the visitor sees for it under "How I got this".
FOR_VISITOR = [("Web search is not available", "Web search is not available right now."), ("Search limit reached", "All the searches for this question are used."),
               ("Page limit reached", "All the page visits for this question are used."), ("Report saved", "The report card is ready."),
               ("Search failed", "This search did not work."), ("Could not open", "This page could not be opened."), ("The tool ", "This step did not work.")]


def for_visitor(text):
    for start, shown in FOR_VISITOR:
        if text.startswith(start):
            return shown
    return text.splitlines()[0][:140] if text else ""


def _is_general(item, link):
    """True when the link opens a home page or a list, not a page about this one item.
    Only for projects where every item should have its own page (PAGE_PER_ITEM in mission.py)."""
    if not getattr(mission, "PAGE_PER_ITEM", False):
        return False
    return item.get("exact_page") is False or len(link.split("/", 3)) < 4 or not link.split("/", 3)[3]


def _number(value):
    try:
        return max(0, min(100, int(float(value))))
    except (TypeError, ValueError):
        return 0


def _tile(label, value):
    """The value alone: the model often repeats the label, as in "Best option: ..."."""
    before, colon, after = str(value).partition(":")
    return after.strip() if colon and after.strip() and before.strip().lower() in label.lower() else str(value)


def save_report(title="", headline="", score=0, summary="", highlights=None, items=None, actions=None):
    s = _state()
    seen = {source["url"].rstrip("/") for source in s.sources}
    clean = []
    # Links from a search were already opened; check the ones the model took from anywhere else.
    links = [str(item.get("link") or "") for item in (items or [])[:MAX_ITEMS] if isinstance(item, dict)]
    broken = broken_links([link for link in links if link.rstrip("/") not in seen])
    for item in (items or [])[:MAX_ITEMS]:
        if isinstance(item, dict):
            link = str(item.get("link") or "")
            dropped = link in broken
            link = "" if dropped else link
            clean.append({"name": str(item.get("name") or ""), "link": link, "fit": _number(item.get("fit")),
                          "facts": str(item.get("facts") or ""), "good": str(item.get("good") or ""),
                          "watch": str(item.get("watch") or ""), "link_dropped": dropped, "general": bool(link) and _is_general(item, link), "verified": bool(link) and (link.rstrip("/") in seen or link in s.read)})
    s.report = {"title": str(title), "headline": str(headline), "score": _number(score), "summary": str(summary),
                "highlights": [_tile(label, h) for label, h in zip(mission.HIGHLIGHTS, highlights or [])], "items": clean, "actions": [str(a) for a in actions or []], "sources": list(s.sources)}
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
    item = {"type": "object", "required": ["name", "link", "exact_page", "fit", "good", "watch"], "properties": {
        "name": text, "link": {"type": "string", "description": "A URL that a search returned, or empty"},
        "exact_page": {"type": "boolean", "description": "true only if the link opens a page about this one item; false for a home page, a list or search results"},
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
