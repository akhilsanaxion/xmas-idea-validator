"""The screen. Ready-made: you do not need to change this file."""
import html
import importlib
import inspect
import json
import linecache
import sys
import time
from pathlib import Path

import streamlit.components.v1 as components

import streamlit as st



def load_newest():
    """After a push, Streamlit Cloud can keep the old copy of a file in memory next to a new app.py. This loads the changed files again."""
    linecache.checkcache()
    for name in ("config", "mission", "checks", "docs", "tools", "agent", "report"):  # each one after the files it uses
        saved = (Path(__file__).parent / f"{name}.py").stat().st_mtime
        module = sys.modules.get(name)
        if module and getattr(module, "loaded_from", None) != saved:
            module = importlib.reload(module)
        (module or importlib.import_module(name)).loaded_from = saved


load_newest()
import agent  # noqa: E402
import config  # noqa: E402
import docs  # noqa: E402
import mission  # noqa: E402
import report  # noqa: E402
import tools  # noqa: E402

FRESH = {mission.EXAMPLES[0], mission.EXAMPLES[2]}  # these always start a new case, whatever was asked before
MAX_QUESTIONS = 20  # per visitor, so a public link cannot spend the whole key
NO_DETAILS = "The user has not written any details. If the question needs them, ask the user to fill in the My details tab."
e = html.escape


def count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"

st.set_page_config(page_title=mission.NAME, page_icon=mission.AVATAR, layout="wide")
st.markdown(report.CSS, unsafe_allow_html=True)
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');
.stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown div, h1, h2, h3, h4, .stButton button, textarea, .stCaption {{font-family:'Plus Jakarta Sans',system-ui,sans-serif}}
.hero {{display:flex;gap:18px;align-items:center;margin:0 0 10px}}
.hero .av {{flex:none;width:76px;height:76px;border-radius:22px;background:{mission.ACCENT};display:grid;place-items:center;font-size:40px;box-shadow:0 8px 22px -10px {mission.ACCENT}}}
.hero .nm {{font-size:32px;font-weight:800;line-height:1.15;letter-spacing:-.01em}}
.hero .tg {{color:#57667F;font-size:15px}}
.hero .by {{display:inline-block;margin-top:6px;font-size:12px;font-weight:700;color:{mission.ACCENT};border:1px solid {mission.ACCENT};border-radius:999px;padding:2px 10px}}
.about {{color:#57667F;font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.block-container {{padding-top:3.6rem;max-width:1080px}}
[data-testid="stElementContainer"]:has(> iframe[height="0"]) {{position:absolute}}
.stButton button {{border-radius:12px;font-weight:600;height:100%}}
.stButton button * {{white-space:normal !important;overflow:visible !important}}
[data-testid="stTabs"] [role="tablist"] {{position:sticky;top:60px;z-index:100;background:#F5F7FB;padding:6px 0 0;box-shadow:0 1px 0 #DAE1EC}}
</style>""", unsafe_allow_html=True)

state = st.session_state
state.setdefault("turns", [])  # each turn: question, answer, report, steps, seconds
state.setdefault("my_details", docs.default_text())
state.setdefault("pending", None)
state.setdefault("details_done", False)  # Done was pressed on My details: offer questions
state.setdefault("details_from", 0)  # turns before this one were about older details
state.setdefault("shown_from", 0)  # Back hides the turns before this one and shows the start screen
state.setdefault("case", "")  # an idea or a product that was typed in a message: it replaces the saved one until a new start
state.setdefault("came_from", (0, 0, ""))  # what Return brings back
state.setdefault("ticks", {})  # ticked boxes, by report and action
state.setdefault("tabs_opened", 0)  # a new number opens the tabs again on the first one, Ask


def built_parts():
    """Which of the six parts are written. Drives the progress list in the side panel."""
    ask, run = inspect.getsource(agent.ask_model), inspect.getsource(agent.run)
    return [("Name and voice", mission.NAME != "My Agent"), ("The model call", "NotDone(" not in ask),
            ("Passage score", docs.score("alpha beta", "beta gamma") == 1), ("Uses your details", "find_passages" in run),
            ("Tool descriptions", bool(tools.tool_list())), ("The agent loop", "tool_calls" in run)]


def step_html(title, detail):
    """Turns a raw step into a line a visitor can read."""
    try:
        arguments = json.loads(detail) if title.startswith("Used ") else {}
    except ValueError:
        arguments = {}
    names = {"Used web_search": ("🔎", "Searched the web", arguments.get("query", "")),
             "Used read_page": ("📖", "Opened a page", arguments.get("url", "")),
             "Used save_report": ("📝", "Wrote the report", arguments.get("title", "")),
             "Read your details": ("📄", "Read your details", detail),
             "Got back": ("↩", "Got back", tools.for_visitor(detail))}
    icon, label, text = names.get(title, ("•", title, detail[:140]))
    return f"<div class='step'><i>{icon}</i><div><b>{e(label)}</b><span>{e(str(text))}</span></div></div>"


def turn_mark(number):
    st.markdown(f"<div data-turn='{number}'></div>", unsafe_allow_html=True)


def show_turn(number, turn, last):
    turn_mark(number + 1)
    if last:
        back_and_new("top")
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant", avatar=mission.AVATAR):
        if turn["steps"]:
            with st.expander(f"How I got this: {count(len(turn['steps']), 'step')} in {count(turn['seconds'], 'second')}"):
                st.markdown("".join(step_html(*step) for step in turn["steps"]), unsafe_allow_html=True)
        if turn["report"]:
            report.render(turn["report"], f"turn-{number}", number, state.ticks)
        if turn["answer"]:
            st.markdown(report.safe(turn["answer"]))
        changed = turn["details"] != current_details()
        if last and (changed or turn["report"]):
            st.caption("Your details have changed since this answer. Ask again with the new ones" if changed else "Ask a follow-up")
            choices = mission.DETAILS_QUESTIONS if changed else mission.FOLLOW_UPS
            for column, choice in zip(st.columns(len(choices)), choices):
                if column.button(choice, key=f"{'changed' if changed else 'follow'}-{number}-{choice}", use_container_width=True):
                    state.pending = choice
                    st.rerun()
        if last:
            back_and_new("end")


def back_and_new(where):
    back, new, _ = st.columns([1, 1, 1.2])
    back.button("← Back to start", key=f"back-{where}", on_click=go_back, use_container_width=True)
    if hasattr(mission, "NEW_LABEL"):
        new.button(f"＋ {mission.NEW_LABEL}", key=f"new-{where}", on_click=start_new, use_container_width=True)


def last_words(turn):
    """The names on the last report card and the start of the answer, so that a follow-up about them is recognised."""
    names = ", ".join(item["name"] for item in turn["report"]["items"]) if turn["report"] else ""
    return f"{names}. {turn['answer']}"


def current_details():
    return state.my_details.strip() or NO_DETAILS


def go_back():
    """Shows the start screen again. Reports stay on the Reports tab."""
    if state.shown_from < len(state.turns):
        state.came_from = (state.shown_from, state.details_from, state.case)
    state.shown_from = state.details_from = len(state.turns)
    state.case = ""


def start_new():
    """A clean chat and empty details, so two cases never mix."""
    go_back()
    state.my_details = ""
    details_changed()


def return_to_answer():
    state.shown_from, state.details_from, state.case = state.came_from


def details_changed():
    state.details_done, state.case = False, ""


def load_sample():
    state.my_details = docs.samples()[state.sample_choice]
    details_changed()


def finish_details():
    state.details_done = True


def ask_with_new_details(new_question):
    """Asks from My details: a fresh start with the new details, shown on the Ask tab."""
    state.pending, state.details_done, state.case = new_question, False, ""
    state.details_from = len(state.turns)
    state.tabs_opened += 1


parts = built_parts()
built = sum(done for _, done in parts)
reports = [(n, t) for n, t in enumerate(state.turns) if t["report"]]

with st.sidebar:
    st.markdown("#### Build progress")
    st.progress(built / len(parts), text=f"{built} of {len(parts)} parts built")
    for label, done in parts:
        st.markdown(f"{'✅' if done else '⬜'} {label}")
    if built == len(parts):
        st.success("This agent is complete.")
    with st.expander("How I work"):
        st.markdown(f"**Model:** {config.MODEL_NAME}")
        st.markdown(f"**Voice:** {mission.VOICE}")
        for tool in tools.tool_list():
            st.markdown(f"**Tool `{tool['function']['name']}`:** {tool['function']['description']}")
        st.caption(f"Up to {tools.MAX_SEARCHES} searches and {tools.MAX_PAGES} pages for one question.")
    st.caption(f"{count(len(state.turns), 'question')} answered · {count(len(reports), 'report')} saved in this visit")

st.markdown(f"""<div class="hero"><div class="av">{e(mission.AVATAR)}</div><div>
<div class="nm">{e(mission.NAME)}</div><div class="tg">{e(mission.TITLE)} · {e(mission.TAGLINE)}</div>
<div class="by">Built by {e(mission.BUILDER)}</div></div></div>""", unsafe_allow_html=True)
if not config.MODEL_KEY:
    st.warning("MODEL_KEY is missing. On your laptop: copy .env.example to .env and paste the keys. Online: add the two keys under Manage app, Settings, Secrets.")

working_from = next((line.strip("# ") for line in state.my_details.splitlines() if line.strip("# ")), "")
OWN_CASE = hasattr(mission, "NEW_LABEL")  # an idea or a product can come in a message; a resume stays the same whatever is asked


def show_working_on():
    now = state.case or working_from
    text = e(now) if now else "nothing yet. Write it in your message or on the My details tab."
    about.markdown(f"<div class='about' title='{e(now)}'><b>{e(mission.WORKING_ON)}:</b> {text}</div>", unsafe_allow_html=True)


with getattr(st, "bottom", None) or st._bottom:
    about = st.empty()
    typed = st.chat_input(mission.EXAMPLES[0])
question, state.pending = typed or state.pending, None
if question in FRESH:
    state.details_from = len(state.turns)
    state.case = question if OWN_CASE and question == mission.EXAMPLES[2] else ""
show_working_on()

# Streamlit drags a page with a message box to its end. This helper stops that: a first visit starts at the top,
# a question and its answer start at the question, and a tab opened from far down the page shows its start.
components.html("""<script>
const page = window.parent.document, shared = window.parent, turn = TURN;
const real = Object.getOwnPropertyDescriptor(shared.Element.prototype, 'scrollTop');
const bar = () => { const top = page.querySelector('[data-testid=stHeader]'); return top ? top.offsetHeight : 60; };
function main() {
  const box = page.querySelector('.stMain');
  if (box && box.agentOwner !== window) {
    box.agentOwner = window;
    Object.defineProperty(box, 'scrollTop', {get() { return real.get.call(this); }, set() {}, configurable: true});
    box.scrollTo = box.scroll = () => {};
  }
  return box;
}
function hold(where) {
  clearInterval(shared.agentHold);
  const until = Date.now() + 4000;
  shared.agentHold = setInterval(() => {
    const box = main(), top = box && where(box);
    if (typeof top === 'number') real.set.call(box, Math.max(0, top));
    if (Date.now() > until) clearInterval(shared.agentHold);
  }, 60);
}
['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(kind => page.addEventListener(kind, () => clearInterval(shared.agentHold), true));
shared.onbeforeunload = REPORTS ? event => { event.preventDefault(); return ''; } : null;  // a refresh clears the reports: ask first
hold(box => {
  if ('STAGE' === 'done') return box.scrollHeight;  // show the questions under the Done button
  if (!turn) return 0;
  const mark = page.querySelector(`[data-turn="${turn}"]`);
  return mark && mark.getClientRects().length ? box.scrollTop + mark.getBoundingClientRect().top - bar() - 60 : null;
});
page.addEventListener('click', event => {
  const tab = event.target.closest && event.target.closest('[role=tab]'), box = main();
  if (!tab || !box) return;
  const start = box.scrollTop + tab.closest('[data-testid=stTabs]').getBoundingClientRect().top - bar();
  if (box.scrollTop >= start - 1) hold(() => start);
}, true);
</script>""".replace("TURN", str(len(state.turns) + bool(question) if question or len(state.turns) > state.shown_from else 0)).replace("STAGE", "working" if question else "done" if state.details_done else "ready").replace("REPORTS", str(len(reports))), height=0)
ask_tab, details_tab, reports_tab = st.tabs(["💬 Ask", "📄 My details", f"📊 Reports ({len(reports)})"], key=f"tabs-{state.tabs_opened}")

with details_tab:
    st.markdown(f"#### {mission.DETAILS_LABEL}")
    st.caption("The agent reads this before every answer. It stays in this visit only and is sent to the model when you ask. Leave out phone numbers and addresses.")
    if docs.samples():
        pick, load = st.columns([3, 1], vertical_alignment="bottom")
        pick.selectbox("Start from a sample", list(docs.samples()), key="sample_choice")
        load.button("Use this sample", on_click=load_sample, use_container_width=True)
    st.text_area("My details", key="my_details", height=240, label_visibility="collapsed", on_change=details_changed)
    st.button("Done", key="details-done", type="primary", on_click=finish_details)
    if state.details_done and not state.my_details.strip():
        st.warning("Type your details first, or start from a sample.")
    elif state.details_done:
        st.markdown("#### Your details are ready. What do you want to know?")
        for column, choice in zip(st.columns(len(mission.DETAILS_QUESTIONS)), mission.DETAILS_QUESTIONS):
            column.button(choice, key=f"details-{choice}", on_click=ask_with_new_details, args=(choice,), use_container_width=True)

with reports_tab:
    if not reports:
        st.info("Reports the agent saves will be kept here for this visit.")
    else:
        st.caption("Reports stay in this visit only. Download the ones you want to keep: refreshing or closing the page clears them.")
    for number, turn in reports:
        with st.expander(f"{turn['report']['title']} · {mission.SCORE_LABEL} {turn['report']['score']}", expanded=len(reports) == 1):
            report.render(turn["report"], f"saved-{number}", number, state.ticks)

with ask_tab:
    at_start = len(state.turns) == state.shown_from and not question
    if at_start:
        if state.turns:
            st.button("Return to my last answer →", key="return", on_click=return_to_answer)
        st.markdown(f"""<div class="how"><div><i>📄</i><b>1. Reads your details</b><span>{e(mission.DETAILS_LABEL)}. Change it on the My details tab.</span></div>
<div><i>🔎</i><b>2. Searches the web</b><span>Up to {tools.MAX_SEARCHES} searches, and opens the pages that matter.</span></div>
<div><i>📊</i><b>3. Writes a report card</b><span>{e(mission.SCORE_LABEL)}, {e(mission.ITEMS_LABEL.lower())}, and what to do next.</span></div></div>""", unsafe_allow_html=True)
        st.markdown("#### Try one of these")
        for column, example in zip(st.columns(len(mission.EXAMPLES)), mission.EXAMPLES):
            if column.button(example, use_container_width=True):
                state.pending = example
                st.rerun()
        example_file = Path(__file__).parent / "example_report.json"
        if example_file.exists() and tools.tool_list():
            example = json.loads(example_file.read_text(encoding="utf-8"))
            example["items"] = example["items"][:3]
            st.markdown(f"<div class='rc-label'>An example of what you get</div>", unsafe_allow_html=True)
            st.caption(f"Made on {example['made']} from the first sample, for the question \"{example['question']}\". Ask your own question to get a fresh one.")
            st.markdown(report.card_html(example), unsafe_allow_html=True)
    for number, turn in list(enumerate(state.turns))[state.shown_from:]:
        show_turn(number, turn, number == len(state.turns) - 1 and not question)
    if question and len(state.turns) >= MAX_QUESTIONS:
        st.info("This visit has reached its question limit. Reload the page to start again.")
    elif question:
        turn_mark(len(state.turns) + 1)
        st.chat_message("user").write(question)
        steps, started = [], time.time()
        with st.chat_message("assistant", avatar=mission.AVATAR):
            status = st.status(f"{mission.NAME} is working on it...", expanded=True)

            def on_step(title, detail):
                steps.append((title, detail))
                status.markdown(step_html(title, detail), unsafe_allow_html=True)

            history = []
            earlier = [turn for turn in state.turns[state.details_from:] if turn["details"] == current_details()]
            asked = [turn["question"] for turn in earlier[-3:]] or ([f"(saved by the user) {working_from}"] if OWN_CASE and working_from else [])
            if typed and question not in FRESH and asked and agent.is_new_case(question, asked, last_words(earlier[-1]) if earlier else ""):
                state.details_from = len(state.turns)
                if OWN_CASE:
                    state.case = question
            elif typed and OWN_CASE and not working_from and not state.case and question not in FRESH:
                state.case = question  # nothing is saved, so the first message is the idea
            show_working_on()
            for turn in state.turns[state.details_from:][-3:]:
                if turn["details"] != current_details():
                    continue  # about another student or another idea
                said = turn["answer"]
                if turn["report"]:  # so that "the top one" in a follow-up means something
                    said += "\n\n(The report card the user can see:)\n" + report.to_markdown(turn["report"], sources=False)
                history += [{"role": "user", "content": turn["question"]}, {"role": "assistant", "content": said}]
            try:
                answer = agent.run(question, history, on_step, my_details=state.case or current_details())
            except agent.NotDone as not_done:
                status.update(label="Not built yet", state="error")
                st.info(str(not_done))
                st.stop()
            except Exception as error:
                status.update(label="Something went wrong", state="error")
                st.error(f"Something went wrong: {error}")
                st.stop()
            status.update(label=f"Done in {count(len(steps), 'step')}", state="complete", expanded=False)
        state.turns.append({"details": current_details(), "question": question, "answer": answer, "report": tools.take_report(), "steps": steps,
                            "seconds": round(time.time() - started)})
        st.rerun()
