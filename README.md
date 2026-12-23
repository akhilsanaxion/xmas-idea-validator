# Project Idea Validator

Checks whether a project idea is new, and how to make it stand out.

This folder is the **final** version.

## Run it

1. Copy `.env.example` to `.env` and paste the two keys you were given.
2. `pip install -r requirements.txt`
3. `streamlit run app.py`

## What you write

Search the files for `TODO`. There are six places, two for each part.

| Part | File | What you write |
|---|---|---|
| 1 | `mission.py` | Your name, and the agent's name, face, colour and voice |
| 1 | `agent.py` | The call to the model |
| 2 | `docs.py` | The score that picks passages from your details |
| 2 | `agent.py` | Find the passages and report the step |
| 3 | `tools.py` | The description of each tool |
| 3 | `agent.py` | The agent loop |

The side panel shows your build progress: six parts, ticked as you write them.

Put your own details in the `data` folder, or type them on the "My details" tab. Remove phone numbers, addresses and anything else private first: what is in `data` is sent to the model and goes on GitHub with your code.

## Put it online (Day 2)

1. Push this folder to a public GitHub repository. The `.env` file stays on your laptop.
2. On Streamlit Community Cloud, create an app from that repository with `app.py` as the main file.
3. In the app's Secrets, add the two lines from your `.env` file, with the values in double quotes.
