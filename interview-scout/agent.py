"""The agent: one model, your details, three tools and a loop."""
from datetime import date

from openai import OpenAI

import config
import docs
import mission
import tools

MAX_STEPS = 12
STEADY = 0.2  # 0 gives nearly the same answer every time, 1 gives more variety


class NotDone(Exception):
    """Raised when a part of the workshop is not written yet."""


def system_prompt(passages, follows=False):
    text = f"You are {mission.NAME}. {mission.VOICE}\n\n{mission.JOB}"
    text += (f"\n\nToday is {date.today():%d %B %Y}. Use the current year when you search for anything that changes with time. "
             "A last date before today has passed: say so, and never call it open, closest or urgent.")
    if passages:
        text += "\n\nThe user's own details:\n" + "\n\n".join(passages)
        text += "\n\nIf the user's message gives its own details, work from the message instead, without asking which to use."
    if tools.tool_list():
        text += (f"\n\nYou may search at most {tools.MAX_SEARCHES} times and open at most {tools.MAX_PAGES} pages for one question, "
                 "so choose carefully. When the research is complete, call save_report exactly once. "
                 "Every link in the report must be a URL that a search returned; leave the link empty otherwise. "
                 "score and fit are whole numbers from 0 to 100. The summary is at most three sentences. "
                 f"highlights are exactly three short values, in this order: {'; '.join(mission.HIGHLIGHTS)}. Give only the value, without its label. "
                 "Before you save, read the report once more: the headline, the summary, the highlights and the first item must name the same winner, and no two items may both be called the best at the same thing. "
                 "Do the job for whatever the user names, even when it differs from their saved details. "
                 "Only when a request is plainly a different kind of task (a poem, homework, a general chat), do not do it: say in two sentences what you can do instead, and do not search or save a report.\n\n"
                 + mission.REPORT_RULE)
    else:
        text += ("\n\nYou have no tools yet: you cannot search the web or save reports. Never say that you searched. "
                 "Say that you cannot search yet, then answer from the details and mark anything from memory as unverified.")
    if follows:
        text += ("\n\nEarlier messages in this chat may be about something else. If the new message brings its own case, forget the earlier ones"
                 + (", search again and save a new report" if tools.tool_list() else "") + ". "
                 "If it follows up on the last answer, stay with that answer: change an earlier recommendation only when you say what changed.")
    return text


def ask_model(messages, tool_list, client=None):
    client = client or OpenAI(api_key=config.MODEL_KEY, base_url=config.MODEL_URL)
    options = {"temperature": STEADY, **({"tools": tool_list} if tool_list else {})}
    # Part 1: Call the model with the messages and return its reply message.
    response = client.chat.completions.create(model=config.MODEL_NAME, messages=messages, **options)
    return response.choices[0].message


def is_new_case(question, earlier, last_answer="", client=None):
    """True when a message brings its own case (another idea, product, company or student) and does not follow up on the chat.
    The model decides, in one short call. The old chat is then left out, so that two cases never mix."""
    ask = (f"You sort messages for an assistant. Its job: {mission.TAGLINE}\n\nEarlier questions in the chat:\n" + "\n".join(f"- {q}" for q in earlier) +
           f"\n\nThe last answer, in short:\n{last_answer[:900]}" +
           f"\n\nNew message:\n{question}\n\nDoes the new message bring a different case of its own to work on, "
           "instead of asking more about the same one? Words such as \"it\", \"that\" or \"the first one\" mean the same one. When unsure, answer no. "
           "Answer with one word: yes or no.")
    try:
        return (ask_model([{"role": "user", "content": ask}], [], client).content or "").strip().lower().startswith("yes")
    except Exception:
        return False


def as_message(reply):
    """The model's reply in the shape it must have when we send it back."""
    return {"role": "assistant", "content": reply.content or "", "tool_calls": [
        {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
        for c in reply.tool_calls]}


def run(question, history, on_step=lambda title, detail: None, my_details="", client=None):
    """Answer one question. on_step(title, detail) reports each step to the screen."""
    tools.start_question()
    # Part 2: Find the passages for this question and report the step with on_step.
    passages = docs.find_passages(question, my_details)
    on_step("Read your details", f"{len(passages)} passages")
    messages = [{"role": "system", "content": system_prompt(passages, bool(history))}, *history, {"role": "user", "content": question}]
    for _ in range(MAX_STEPS):
        reply = ask_model(messages, tools.tool_list(), client)
        # Part 3: The agent loop. No tool calls: return the answer. Otherwise run each tool, report it, and give the result back to the model.
        if not reply.tool_calls:
            return reply.content or ""
        messages.append(as_message(reply))
        for call in reply.tool_calls:
            on_step(f"Used {call.function.name}", call.function.arguments)
            result = tools.run_tool(call.function.name, call.function.arguments)
            on_step("Got back", result[:300])
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return "I ran out of steps before finishing. Try a narrower request."
