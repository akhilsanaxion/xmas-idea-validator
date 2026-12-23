"""The chat screen. Ready-made: you do not need to change this file."""
import streamlit as st

import agent
import config
import mission
import tools

MAX_QUESTIONS = 20  # per visitor, so a public link cannot spend the whole key

st.set_page_config(page_title=mission.NAME, layout="wide")
st.title(mission.NAME)
st.caption(f"{mission.TITLE} · {mission.TAGLINE}")
if not config.MODEL_KEY:
    st.warning("MODEL_KEY is missing. Copy .env.example to .env and paste the keys you were given.")

state = st.session_state
state.setdefault("history", [])
state.setdefault("steps", [])

question = st.chat_input(mission.EXAMPLE_ASK)
chat, panel = st.columns([2, 1])
panel.subheader("What it did")
steps_box = panel.container()


def show_step(number, title, detail):
    steps_box.markdown(f"**{number}. {title}**")
    if detail:
        steps_box.caption(detail)


def on_step(title, detail):
    state.steps.append((title, detail))
    show_step(len(state.steps), title, detail)


with chat:
    for message in state.history:
        st.chat_message(message["role"]).write(message["content"])
    if question and len(state.history) >= 2 * MAX_QUESTIONS:
        st.info("This demo has reached its question limit. Reload the page to start again.")
    elif question:
        st.chat_message("user").write(question)
        state.steps = []
        try:
            with st.spinner("Working..."):
                answer = agent.run(question, state.history, on_step)
        except agent.NotDone as not_done:
            st.info(str(not_done))
            st.stop()
        except Exception as error:
            st.error(f"Something went wrong: {error}")
            st.stop()
        st.chat_message("assistant").write(answer)
        state.history += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    else:
        for number, (title, detail) in enumerate(state.steps, 1):
            show_step(number, title, detail)
        if not state.steps:
            steps_box.caption("Each step the agent takes will appear here.")

st.sidebar.subheader("Saved notes")
notes = sorted(tools.NOTES.glob("*.md")) if tools.NOTES.exists() else []
if not notes:
    st.sidebar.caption("Nothing saved yet.")
for note in notes:
    st.sidebar.download_button(note.stem, note.read_text(encoding="utf-8"), file_name=note.name, key=note.name)
