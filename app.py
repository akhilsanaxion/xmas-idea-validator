"""The screen. Ready-made: you do not need to change this file."""
import html
import inspect
import json

import streamlit as st

import agent
import config
import docs
import mission
import report
import tools

MAX_QUESTIONS = 20  # per visitor, so a public link cannot spend the whole key

st.set_page_config(page_title=mission.NAME, page_icon=mission.AVATAR, layout="wide")
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;800&display=swap');
.stMarkdown, .stMarkdown p, .stMarkdown li, h1, h2, h3, h4, .stButton button, textarea, .stCaption {{font-family:'Plus Jakarta Sans',system-ui,sans-serif}}
.hero {{display:flex;gap:16px;align-items:center;margin:0 0 8px}}
.hero .av {{flex:none;width:68px;height:68px;border-radius:20px;background:{mission.ACCENT};display:grid;place-items:center;font-size:36px}}
.hero .nm {{font-size:30px;font-weight:800;line-height:1.1;letter-spacing:-.01em}}
.hero .tg {{color:#57667F;font-size:15px}}
.hero .by {{display:inline-block;margin-top:4px;font-size:12px;font-weight:700;color:{mission.ACCENT};border:1px solid {mission.ACCENT};border-radius:999px;padding:2px 10px}}
.block-container {{padding-top:3.6rem;max-width:1100px}}
</style>""", unsafe_allow_html=True)

state = st.session_state
state.setdefault("turns", [])  # each turn: question, answer, report, steps
state.setdefault("my_details", docs.default_text())
state.setdefault("pending", None)
state.setdefault("celebrated", False)


def built_parts():
    """Which of the six parts are written. Drives the progress list in the side panel."""
    ask, run = inspect.getsource(agent.ask_model), inspect.getsource(agent.run)
    return [("Name and voice", mission.NAME != "My Agent"), ("The model call", "NotDone(" not in ask),
            ("Passage score", docs.score("alpha beta", "beta gamma") == 1), ("Uses your details", "find_passages" in run),
            ("Tool descriptions", bool(tools.tool_list())), ("The agent loop", "tool_calls" in run)]


def pretty(title, detail):
    """Turns a raw step into a line a visitor can read."""
    try:
        arguments = json.loads(detail) if title.startswith("Used ") else {}
    except ValueError:
        arguments = {}
    names = {"Used web_search": ("🔎 Searched the web", arguments.get("query", "")),
             "Used read_page": ("📖 Opened a page", arguments.get("url", "")),
             "Used save_report": ("📝 Wrote the report", arguments.get("title", "")),
             "Read your details": ("📄 Read your details", detail),
             "Got back": ("↩️ Got back", detail.splitlines()[0][:140] if detail else "")}
    return names.get(title, (title, detail[:140]))


def show_steps(steps, box):
    for title, detail in steps:
        label, text = pretty(title, detail)
        box.markdown(f"**{label}**" + (f"  \n{report.safe(text)}" if text else ""))


def show_turn(number, turn):
    st.chat_message("user").write(turn["question"])
    with st.chat_message("assistant", avatar=mission.AVATAR):
        if turn["steps"]:
            show_steps(turn["steps"], st.expander(f"How I got this: {len(turn['steps'])} steps"))
        if turn["report"]:
            report.render(turn["report"], f"turn-{number}")
        if turn["answer"]:
            st.markdown(report.safe(turn["answer"]))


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

st.markdown(f"""<div class="hero"><div class="av">{html.escape(mission.AVATAR)}</div><div>
<div class="nm">{html.escape(mission.NAME)}</div><div class="tg">{html.escape(mission.TITLE)} · {html.escape(mission.TAGLINE)}</div>
<div class="by">Built by {html.escape(mission.BUILDER)}</div></div></div>""", unsafe_allow_html=True)
if not config.MODEL_KEY:
    st.warning("MODEL_KEY is missing. On your laptop: copy .env.example to .env and paste the keys. Online: add the two keys under Manage app, Settings, Secrets.")

typed = st.chat_input(mission.EXAMPLES[0])
question, state.pending = typed or state.pending, None
ask_tab, details_tab, reports_tab = st.tabs(["Ask", "My details", f"Reports ({len(reports)})"])

with details_tab:
    st.markdown(f"#### {mission.DETAILS_LABEL}")
    st.caption("The agent reads this before every answer. It stays in this visit only and is sent to the model when you ask. Leave out phone numbers and addresses.")
    st.text_area("My details", key="my_details", height=340, label_visibility="collapsed")

with reports_tab:
    if not reports:
        st.info("Reports the agent saves will be kept here for this visit.")
    for number, turn in reports:
        with st.expander(f"{turn['report']['title']} · {mission.SCORE_LABEL} {turn['report']['score']}", expanded=len(reports) == 1):
            report.render(turn["report"], f"saved-{number}")

with ask_tab:
    if not state.turns and not question:
        st.markdown("#### Try one of these")
        for column, example in zip(st.columns(len(mission.EXAMPLES)), mission.EXAMPLES):
            if column.button(example, use_container_width=True):
                state.pending = example
                st.rerun()
    for number, turn in enumerate(state.turns):
        show_turn(number, turn)
    if question and len(state.turns) >= MAX_QUESTIONS:
        st.info("This visit has reached its question limit. Reload the page to start again.")
    elif question:
        st.chat_message("user").write(question)
        steps = []
        with st.chat_message("assistant", avatar=mission.AVATAR):
            status = st.status("Working on it...", expanded=True)

            def on_step(title, detail):
                steps.append((title, detail))
                show_steps([(title, detail)], status)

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
        state.turns.append({"question": question, "answer": answer, "report": tools.take_report(), "steps": steps})
        st.rerun()
