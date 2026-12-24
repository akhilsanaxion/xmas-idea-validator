"""The screen. Ready-made: you do not need to change this file."""
import html
import inspect
import json
import time
from pathlib import Path

import streamlit.components.v1 as components

import streamlit as st

import agent
import config
import docs
import mission
import report
import tools

MAX_QUESTIONS = 20  # per visitor, so a public link cannot spend the whole key
e = html.escape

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
.block-container {{padding-top:3.6rem;max-width:1080px}}
.stButton button {{border-radius:12px;font-weight:600}}
</style>""", unsafe_allow_html=True)

state = st.session_state
state.setdefault("turns", [])  # each turn: question, answer, report, steps, seconds
state.setdefault("my_details", docs.default_text())
state.setdefault("pending", None)
state.setdefault("celebrated", False)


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
             "Got back": ("↩", "Got back", detail.splitlines()[0][:140] if detail else "")}
    icon, label, text = names.get(title, ("•", title, detail[:140]))
    return f"<div class='step'><i>{icon}</i><div><b>{e(label)}</b><span>{e(str(text))}</span></div></div>"


def show_turn(number, turn, last):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant", avatar=mission.AVATAR):
        if turn["steps"]:
            with st.expander(f"How I got this: {len(turn['steps'])} steps in {turn['seconds']} seconds"):
                st.markdown("".join(step_html(*step) for step in turn["steps"]), unsafe_allow_html=True)
        if turn["report"]:
            report.render(turn["report"], f"turn-{number}")
        if turn["answer"]:
            st.markdown(report.safe(turn["answer"]))
        if last and turn["report"]:
            st.caption("Ask a follow-up")
            for column, follow_up in zip(st.columns(len(mission.FOLLOW_UPS)), mission.FOLLOW_UPS):
                if column.button(follow_up, key=f"follow-{number}-{follow_up}", use_container_width=True):
                    state.pending = follow_up
                    st.rerun()


def load_sample():
    state.my_details = docs.samples()[state.sample_choice]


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
        if not state.celebrated:
            state.celebrated = True
            st.balloons()
    with st.expander("How I work"):
        st.markdown(f"**Model:** {config.MODEL_NAME}")
        st.markdown(f"**Voice:** {mission.VOICE}")
        for tool in tools.tool_list():
            st.markdown(f"**Tool `{tool['function']['name']}`:** {tool['function']['description']}")
        st.caption(f"Up to {tools.MAX_SEARCHES} searches and {tools.MAX_PAGES} pages for one question.")
    st.caption(f"{len(state.turns)} questions answered · {len(reports)} reports saved in this visit")

st.markdown(f"""<div class="hero"><div class="av">{e(mission.AVATAR)}</div><div>
<div class="nm">{e(mission.NAME)}</div><div class="tg">{e(mission.TITLE)} · {e(mission.TAGLINE)}</div>
<div class="by">Built by {e(mission.BUILDER)}</div></div></div>""", unsafe_allow_html=True)
if not config.MODEL_KEY:
    st.warning("MODEL_KEY is missing. On your laptop: copy .env.example to .env and paste the keys. Online: add the two keys under Manage app, Settings, Secrets.")

typed = st.chat_input(mission.EXAMPLES[0])
question, state.pending = typed or state.pending, None
ask_tab, details_tab, reports_tab = st.tabs(["💬 Ask", "📄 My details", f"📊 Reports ({len(reports)})"])

with details_tab:
    st.markdown(f"#### {mission.DETAILS_LABEL}")
    st.caption("The agent reads this before every answer. It stays in this visit only and is sent to the model when you ask. Leave out phone numbers and addresses.")
    if docs.samples():
        pick, load = st.columns([3, 1], vertical_alignment="bottom")
        pick.selectbox("Start from a sample", list(docs.samples()), key="sample_choice")
        load.button("Use this sample", on_click=load_sample, use_container_width=True)
    st.text_area("My details", key="my_details", height=320, label_visibility="collapsed")

with reports_tab:
    if not reports:
        st.info("Reports the agent saves will be kept here for this visit.")
    for number, turn in reports:
        with st.expander(f"{turn['report']['title']} · {mission.SCORE_LABEL} {turn['report']['score']}", expanded=len(reports) == 1):
            report.render(turn["report"], f"saved-{number}")

with ask_tab:
    if not state.turns and not question:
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
            # A page with a message box opens at the bottom; a first-time visitor should start at the top.
            components.html("<script>const up=()=>{const d=window.parent.document;d.querySelectorAll('[data-testid=stAppScrollToBottomContainer],[data-testid=stMain],section.main').forEach(e=>e.scrollTo(0,0))};[50,300,800,1500].forEach(t=>setTimeout(up,t))</script>", height=0)
    for number, turn in enumerate(state.turns):
        show_turn(number, turn, number == len(state.turns) - 1 and not question)
    if question and len(state.turns) >= MAX_QUESTIONS:
        st.info("This visit has reached its question limit. Reload the page to start again.")
    elif question:
        st.chat_message("user").write(question)
        steps, started = [], time.time()
        with st.chat_message("assistant", avatar=mission.AVATAR):
            status = st.status(f"{mission.NAME} is working on it...", expanded=True)

            def on_step(title, detail):
                steps.append((title, detail))
                status.markdown(step_html(title, detail), unsafe_allow_html=True)

            history = []
            for turn in state.turns:
                said = turn["answer"] or (turn["report"] or {}).get("headline", "")
                history += [{"role": "user", "content": turn["question"]}, {"role": "assistant", "content": said}]
            try:
                answer = agent.run(question, history, on_step, my_details=state.my_details)
            except agent.NotDone as not_done:
                status.update(label="Not built yet", state="error")
                st.info(str(not_done))
                st.stop()
            except Exception as error:
                status.update(label="Something went wrong", state="error")
                st.error(f"Something went wrong: {error}")
                st.stop()
            status.update(label=f"Done in {len(steps)} steps", state="complete", expanded=False)
        state.turns.append({"question": question, "answer": answer, "report": tools.take_report(), "steps": steps,
                            "seconds": round(time.time() - started)})
        st.rerun()
