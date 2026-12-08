"""
Recallic on a free Hugging Face CPU: tell it dated facts, ask about now or the past, and watch it say
"I don't know" when nothing it was told answers the question. No LLM and no API key anywhere in this Space.

Each browser session gets its own user id, so visitors never see each other's memories. Everything lives in
/tmp and is gone when the Space restarts.
"""
import os
import threading
import time
import uuid
from collections import OrderedDict
from datetime import date, datetime, timezone

import gradio as gr
from recallic import LocalMemory

DATA = os.environ.get("RECALLIC_DEMO_DATA", "/tmp/recallic-demo")
MAX_MESSAGES = 30       # per session
MAX_QUESTIONS = 100     # per session
MAX_CHARS = 300         # per message or question
MAX_SESSIONS = int(os.environ.get("RECALLIC_DEMO_SESSIONS", 500))     # sessions kept; past this, the oldest session's memories are deleted

ARTICLE = ("https://dev.to/ayishikd/agent-memory-without-an-llm-testing-it-against-mem0-and-zep-on-facts-that-change"
           "-4l4j")

STORY = [  # (date, message), in time order
    ("2023-02-10", "I work at Infosys as a backend developer."),
    ("2023-02-10", "I live in Mysuru, close to the office."),
    ("2023-06-01", "My manager is Priya."),
    ("2024-09-15", "I moved to Bengaluru last month."),
    ("2025-03-12", "I joined Zoho last week!"),
    ("2025-03-20", "My new manager is Arjun."),
]
QUESTIONS = [
    "Where do I work?",
    "Where did I work in 2024?",
    "Where do I live?",
    "Where was I living in 2023?",
    "Who is my manager?",
    "Who was my manager in 2024?",
    "What is my sister's name?",
    "What car do I drive?",
]

mem = LocalMemory(DATA, user_id="nobody")
mem.warm_up()  # downloads the two small models once, at start-up, instead of on the first visitor's question
_lock = threading.Lock()  # one store or recall at a time; each takes a few hundredths of a second
_sessions = OrderedDict()  # user id -> that session's memory ids, oldest session first


def _epoch(day):
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()


def _day(ts):
    return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%d")


def _new_session(state):
    if state and state.get("user"):
        return state
    with _lock:
        while len(_sessions) >= MAX_SESSIONS:
            old, ids = _sessions.popitem(last=False)
            _forget(old, ids)
        user = "s-" + uuid.uuid4().hex
        _sessions[user] = []
    return {"user": user, "rows": [], "ids": [], "asked": 0}


def _forget(user, ids):
    for mid in list(ids):
        try:
            mem.delete(mid, user_id=user)
        except Exception:
            pass


def _live(state):
    """False when this session was evicted (its memories deleted) to make room for newer visitors."""
    return state["user"] in _sessions


def _table(state):
    return [[r[0], r[1]] for r in (state or {}).get("rows", [])]


def _store(state, day, text):
    text = (text or "").strip()
    if not text:
        raise gr.Error("Type something to remember first.")
    if len(text) > MAX_CHARS:
        raise gr.Error(f"Keep it under {MAX_CHARS} characters.")
    try:
        when = datetime.fromisoformat((day or "").strip()).date()
    except ValueError:
        raise gr.Error("Give the date as YYYY-MM-DD, for example 2025-03-12.")
    if not date(1990, 1, 1) <= when <= date.today():
        raise gr.Error("Use a date between 1990 and today.")
    if state and state.get("user") and not _live(state):
        state = {}  # evicted: its memories are gone, so start a new session instead of writing to an untracked one
    state = _new_session(state)
    if len(state["rows"]) >= MAX_MESSAGES:
        raise gr.Error(f"This demo keeps {MAX_MESSAGES} messages per visit. Press \"Start over\" to clear them.")
    rows = state["rows"]
    if rows and when.isoformat() < rows[-1][0]:
        raise gr.Error(f"Add messages in time order: the last one is dated {rows[-1][0]}.")
    with _lock:
        out = mem.store(text, user_id=state["user"], timestamp=_epoch(when.isoformat()) + 60 * len(rows))
        state["rows"].append([when.isoformat(), text])
        if out.get("memory_id") is not None:
            state["ids"].append(out["memory_id"])
        if state["user"] in _sessions:
            _sessions[state["user"]] = list(state["ids"])
    return state


def remember(state, day, text):
    state = _store(state, day, text)
    return state, _table(state), ""


def load_story(state):
    state = reset(state)[0]
    for day, text in STORY:
        state = _store(state, day, text)
    return state, _table(state)


def reset(state):
    if state and state.get("user") and not _live(state):
        return {}, [], "", "", []  # already evicted and deleted
    if state and state.get("user"):
        with _lock:
            _forget(state["user"], state.get("ids", []))
            if state["user"] in _sessions:
                _sessions[state["user"]] = []
        state = {**state, "rows": [], "ids": []}
    return state, [], "", "", []


def ask(state, question):
    question = (question or "").strip()
    if not question:
        raise gr.Error("Type a question.")
    if len(question) > MAX_CHARS:
        raise gr.Error(f"Keep it under {MAX_CHARS} characters.")
    state = _new_session(state)
    if state["rows"] and not _live(state):
        state = {**state, "rows": [], "ids": []}
        raise gr.Error("This visit was cleared to make room for newer visitors. Press \"Load the example story\" "
                       "to start again.")
    if not state["rows"]:
        raise gr.Error("Nothing is remembered yet. Press \"Load the example story\" or add a message first.")
    if state["asked"] >= MAX_QUESTIONS:
        raise gr.Error(f"This demo answers {MAX_QUESTIONS} questions per visit. Press \"Start over\".")
    state["asked"] += 1
    t = time.perf_counter()
    with _lock:
        out = mem.recall(question, user_id=state["user"], limit=5, keep_on_decline=True)
    ms = (time.perf_counter() - t) * 1000
    answer = out.get("answer") or {}
    receipt = out.get("receipt") or {}
    memories = out.get("memories") or out.get("results") or []
    used = answer.get("memory_id")
    if out.get("status") == "CONSISTENT" and answer.get("text"):
        verdict = answer["text"]
        src = next((m for m in memories if m.get("id") == used), None)
        why = (f"From what you said on {_day(src['timestamp'])}: \"{src['content']}\"" if src
               else "Found in your memories.")
    else:
        verdict = "I don't know."
        why = ("It looked at the memories below, and none of them answers this question, so it declines "
               "instead of guessing.")
    evidence = [[_day(m["timestamp"]), m["content"], "✓" if m.get("id") == used else ""]
                for m in memories[:5] if m.get("timestamp") is not None]
    return state, verdict, f"{why}\n\nRecall took {ms:.0f} ms on this free CPU. Recallic's decision: " \
                           f"{receipt.get('reason', out.get('status', ''))}", evidence


INTRO = f"""
# Recallic: agent memory without an LLM

Tell it dated facts about yourself, then ask about **now** or **the past**. When a later message changes a fact
("I joined Zoho"), the old one still answers questions about earlier dates. When nothing you said answers the
question, it says **"I don't know"** instead of guessing.

Nothing here calls an LLM: storing and answering run on this Space's free CPU with small local models
(an embedder and a reader). In your own agent, your LLM writes the final answer from what Recallic returns.

How it compares with Mem0 and Zep on facts that change: [the full test, with every result file]({ARTICLE}).
Run it yourself: `pip install "recallic[local]"` · [recallic.com](https://www.recallic.com)

*Your messages are only visible to you and are deleted when the Space restarts. Don't type anything private.*
"""

with gr.Blocks(title="Recallic: agent memory without an LLM") as demo:
    state = gr.State({})
    gr.Markdown(INTRO)
    with gr.Row():
        with gr.Column():
            gr.Markdown("### 1. What it remembers")
            with gr.Row():
                story_btn = gr.Button("Load the example story", variant="primary")
                reset_btn = gr.Button("Start over")
            memory_table = gr.Dataframe(headers=["Said on", "Message"], datatype=["str", "str"], interactive=False,
                                        wrap=True, value=[])
            with gr.Row():
                day_in = gr.Textbox(label="Date (YYYY-MM-DD)", value=date.today().isoformat(), max_lines=1, scale=1)
                text_in = gr.Textbox(label="Add a message", placeholder="I moved to Pune.", max_lines=2, scale=3)
            add_btn = gr.Button("Remember it")
        with gr.Column():
            gr.Markdown("### 2. Ask it")
            q_in = gr.Textbox(label="Question", placeholder="Where did I work in 2024?", max_lines=1)
            ask_btn = gr.Button("Ask", variant="primary")
            gr.Examples(QUESTIONS, inputs=q_in, label="Try these (the last two were never said)")
            answer_out = gr.Textbox(label="Answer", interactive=False)
            why_out = gr.Textbox(label="Why", interactive=False, lines=4)
            evidence_out = gr.Dataframe(headers=["Said on", "Memory", "Used"], datatype=["str", "str", "str"],
                                        interactive=False, wrap=True, label="Memories it looked at", value=[])

    story_btn.click(load_story, state, [state, memory_table], concurrency_limit=1, api_visibility="private")
    reset_btn.click(reset, state, [state, memory_table, answer_out, why_out, evidence_out], concurrency_limit=1, api_visibility="private")
    add_btn.click(remember, [state, day_in, text_in], [state, memory_table, text_in], concurrency_limit=1, api_visibility="private")
    text_in.submit(remember, [state, day_in, text_in], [state, memory_table, text_in], concurrency_limit=1, api_visibility="private")
    ask_btn.click(ask, [state, q_in], [state, answer_out, why_out, evidence_out], concurrency_limit=1, api_visibility="private")
    q_in.submit(ask, [state, q_in], [state, answer_out, why_out, evidence_out], concurrency_limit=1, api_visibility="private")

if __name__ == "__main__":
    demo.queue(max_size=64).launch(footer_links=["gradio"])
