# recallic (Python)

Website: [recallic.com](https://www.recallic.com)

<!-- mcp-name: com.recallic/recallic -->

Client and MCP server for [Recallic](https://github.com/Recallic/Recallic): an LLM-free memory
layer for AI agents. Recallic runs on your own machine, needs no LLM calls, and declines
instead of guessing.

```bash
pip install recallic
```

You need a running Recallic server. The quickest way is
`docker compose up -d` in the [repository](https://github.com/Recallic/Recallic); see the quickstart there.

```python
from recallic import Memory

mem = Memory(api_key="rx_...")              # base_url defaults to http://localhost:8000
mem.store("I moved to Pune last month for a job at Infosys.")
out = mem.recall("Where do I live?")
print(out["status"], [m["content"] for m in out["memories"]])   # CONSISTENT ['I moved to Pune ...']
print(mem.recall("What is my brother's name?")["status"])        # ABSTAINED: nothing answers it
mem.used(out)                               # one line of feedback: Recallic learns from it on its own
```

How readily recall answers is one option (server 0.2.5 or newer; default `"balanced"`):

```python
mem.recall("Which came first, the Goa trip or the Pune workshop?", mode="helpful")   # fewer refusals, computed_answer
mem.recall("What dose did the doctor prescribe?", mode="cautious")                     # stricter: declines more
mem.recall("What dose did the doctor prescribe?", mode="cautious_lite")                # cautious, with a second try before declining
```

Storing a whole conversation at once (server 0.2.6 or newer; an older server gets one store per message):

```python
mem.store_many(["I moved to Pune in March.", {"content": "Mira got married.", "timestamp": 1717200000}])
```

Correcting a memory keeps when it was said; the memory gets a new id (server 0.2.7 or newer):

```python
mem.update(memory_id, "I moved to Mumbai in March.")
# keep the wrong version as withdrawn (never used to answer): update(..., keep_previous=True, reason="typo"), then mem.corrections()
```

With an LLM: `context()` gives the recalled memories as prompt text, and `answer()` combines your LLM with
Recallic's own checked answer (it asks your LLM first and uses Recallic's answer when the LLM says it does not know):

```python
text = mem.context("Where do I live?")          # dated memories, kept even when Recallic is unsure (with a note)
res = mem.answer("Where do I live?", llm=lambda system, user: my_llm(system, user))
print(res["answer"], res["source"])             # "llm", "recallic" or "none"
```

On questions about facts that change over time (a held-out test of 71 questions, gpt-4o-mini), `answer()` got 61 right
and 2 wrong; Mem0 with the same model 51 / 0, Zep's Graphiti 50 / 3.

Decisions (needs a server with decision memory): record what was chosen, why and over what; a later decision on the
same subject replaces it and the old one stays as history. Who decided is the key that recorded it.

```python
mem.decide("orders database", "PostgreSQL", reasons=["we need transactions"], alternatives=["MongoDB"])
out = mem.why("Why did we pick Postgres?")      # out["answer"]["text"], out["decision"] (current + history)
mem.decisions(subject="orders database")        # every decision, with its history
```

## Changes

* **0.3.11**: `update(..., keep_previous=True, reason=...)` keeps a wrong statement as withdrawn instead of deleting it
  (never used to answer); `corrections()` lists them and `known(at)` shows what was on record at a past moment. Also in
  the MCP `update_memory` tool and in `LocalMemory`. Needs a server from 16 December 2026 or later; check
  `previous_kept` in the result.
* **0.3.7**: `decide()`, `decisions()` and `why()`; the MCP server has `record_decision` and `why` tools.
  `RECALLIC_LOCAL_DIR` runs the MCP server on `LocalMemory` (no server, no key); `recallic-mcp --warmup` downloads the
  models ahead of time.

* **0.3.5**: `context()` and `answer()` (above); the MCP `recall_memory` tool also shows dated memories when Recallic
  is unsure, marked as such; `pip install "recallic[local]"` adds `LocalMemory` (Recallic in your own process, no server).
* **0.3.4**: redirects are never followed (an API key is never sent to another host).
* **0.3.3**: the MCP server takes `RECALLIC_USER_ID`, so one `service` key can serve many users (one server per user).
* **0.3.2**: a `recallic` command (what `uvx recallic` runs); the MCP server reports its real version.
* **0.3.0**: renamed from `recallix` to **`recallic`**: `pip install recallic`, `from recallic import Memory`, `recallic-mcp`.
  Nothing else changed; `RECALLIX_API_KEY` / `RECALLIX_URL` and the `recallix-mcp` command still work.
* **0.2.7**: `update(memory_id, content)` corrects a memory (`PUT /memory/{id}`); the MCP server has an `update_memory` tool.
* **0.2.6**: `store_many(items)` stores many messages in one request per 100 (`POST /memory/store_batch`).
* **0.2.5**: `recall(..., mode="cautious" | "balanced" | "helpful")`; `store(..., timestamp=...)` keeps when a message was originally said.
* **0.2.4**: `requests>=2.33.0`.

## MCP (Claude Desktop, Cursor, any MCP client)

```json
"mcpServers": {
  "recallic": {
    "command": "recallic-mcp",
    "env": {"RECALLIC_API_KEY": "rx_...", "RECALLIC_AGENT_ID": "claude-desktop"}
  }
}
```

Environment: `RECALLIC_API_KEY` (required), `RECALLIC_URL` (default `http://localhost:8000`),
`RECALLIC_AGENT_ID` (default `mcp`), `RECALLIC_USER_ID` (with a `service` key: the end user this server acts for;
default: the key's own user). `uvx recallic` starts the same server.

Tools: `recall_memory`, `store_memory`, `record_decision`, `why`, `confirm_answer`, `relevant_memories`,
`update_memory`, `forget_memory`, `export_memories` (`record_decision` and `why` need a server with decision memory).

### No server: memory in a local folder

`pip install "recallic[local]"` (Python 3.10+), then download the models once (about 630 MB, a few minutes):

```bash
RECALLIC_LOCAL_DIR=~/.recallic-local recallic-mcp --warmup
```

```json
"mcpServers": {
  "recallic": {
    "command": "recallic-mcp",
    "env": {"RECALLIC_LOCAL_DIR": "~/.recallic-local", "RECALLIC_AGENT_ID": "claude-desktop"}
  }
}
```

Memories stay in that folder on your machine; no API key, no LLM. Tools in this mode: `recall_memory`,
`store_memory`, `forget_memory`, `export_memories`. Use the full path to `recallic-mcp` (`which recallic-mcp`) if your
MCP client doesn't see your virtualenv.

Optional: add `"RECALLIC_CHAIN": "1"` to `env` to answer nested questions ("Who founded the company that developed
X?") by following stated facts one step at a time, instead of answering with the middle of the chain. Off by default:
on a held-out test it answered more multi-hop questions correctly and gave fewer wrong answers overall, but made a
few new mistakes ([results](https://github.com/Recallic/Recallic/blob/main/eval/results/chain_set5_2026-12-11/README.md)).
It only follows plain statements of fact, not chat messages. The same variable works with `LocalMemory` and the server.

A second way to answer nested questions, also off by default: `"RECALLIC_SPLIT": "1"` (needs `recallic-engine` 0.1.12
or later). A small model of our own ([Recallic/question-splitter](https://huggingface.co/Recallic/question-splitter),
133 MB, downloaded on first use, no LLM) marks the part of the question to look up first; Recallic answers it, puts
the answer in its place and reads the question again. On a blind test whose questions were worded by a different
kind of model (180 questions), compared with the default: multi-hop correct answers went from 1 to 85 of 120 and
wrong from 14 to 15; single-hop correct from 42 to 47 of 60 and wrong from 4 to 6
([results](https://github.com/Recallic/Recallic/blob/main/eval/results/splitter_set8_2026-12-15/README.md)). In all,
89 more correct answers and 3 more wrong ones, which is why it stays off by default. The new single-hop mistakes come
from possessives the model reads as nested ("What is the country of the Orinoco's source?"). Earlier blind tests:
93 of 120 multi-hop correct with wording close to its training data
([results](https://github.com/Recallic/Recallic/blob/main/eval/results/splitter_set7_2026-12-12/README.md)), 46 of 120
before retraining ([results](https://github.com/Recallic/Recallic/blob/main/eval/results/splitter_set6_2026-12-12/README.md)).
Multi-hop recalls take about twice as long.

License: Apache-2.0.
