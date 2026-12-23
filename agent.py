"""The agent: one model, your documents, two tools and a loop."""
from openai import OpenAI

import config
import docs
import mission
import tools

MAX_STEPS = 8


class NotDone(Exception):
    """Raised when a part of the workshop is not written yet."""


def system_prompt(passages):
    text = f"You are {mission.NAME}. {mission.VOICE}\n\n{mission.JOB}"
    if passages:
        text += "\n\nThe user's own documents:\n" + "\n\n".join(f"[{p['source']}] {p['text']}" for p in passages)
        text += "\n\nIf the user's message gives its own details, work from the message instead of the documents, without asking which to use."
    if tools.tool_list():
        text += f"\n\nYou may search at most {tools.MAX_SEARCHES} times for one question, so choose each search carefully.\n\n" + mission.NOTE_RULE
    else:
        text += "\n\nYou have no tools yet: you cannot search the web or save notes. Never say that you searched. Say that you cannot search yet, then answer from the documents and mark anything from memory as unverified."
    return text


def ask_model(messages, tool_list, client=None):
    client = client or OpenAI(api_key=config.MODEL_KEY, base_url=config.MODEL_URL)
    options = {"tools": tool_list} if tool_list else {}
    # Part 1: Call the model with the messages and return its reply message.
    response = client.chat.completions.create(model=config.MODEL_NAME, messages=messages, **options)
    return response.choices[0].message


def as_message(reply):
    """The model's reply in the shape it must have when we send it back."""
    return {"role": "assistant", "content": reply.content or "", "tool_calls": [
        {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
        for c in reply.tool_calls]}


def run(question, history, on_step=lambda title, detail: None, client=None):
    """Answer one question. on_step(title, detail) reports each step to the panel on screen."""
    # Part 2: Find the passages for this question and report the step with on_step.
    passages = docs.find_passages(question)
    on_step("Read your documents", ", ".join(sorted({p["source"] for p in passages})))
    tools.searches_left = tools.MAX_SEARCHES
    messages = [{"role": "system", "content": system_prompt(passages)}, *history, {"role": "user", "content": question}]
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
    return "I stopped after too many steps. Try a narrower request."
