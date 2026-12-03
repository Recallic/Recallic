# Recallic: long-term memory for Dify

Website: [recallic.com](https://www.recallic.com)

Author: recallic · Version: 0.0.2 · Type: tool · Source: [github.com/Recallic/Recallic](https://github.com/Recallic/Recallic)
(plugin folder `integrations/dify`) · Contact: [hello@recallic.com](mailto:hello@recallic.com)

Two tools that give Dify agents, chatflows and workflows long-term memory, stored on a
[Recallic](https://github.com/Recallic/Recallic) server you run yourself:

* **Store memory** keeps something a user said, for later conversations.
* **Recall memory** answers a question from that user's stored memories. When no stored memory answers it, the tool
  says so ("No stored memory answers this…") instead of returning near-misses for the model to guess from.

Recallic does not call an LLM to store or recall: it uses its own local models. Memories are kept per user and per
agent on your server.

## Why Recallic

* **It says "no record" instead of feeding the model near-misses.** Most memory tools return the closest matches
  even when none answers the question, and the model guesses from them. Recallic checks whether a stored memory
  actually contains the answer, and declines when none does. On a decline the tool still returns the dated
  memories it found, flagged "not sure", so the model can answer from an older fact that still holds or say it
  has no record (turn off with `keep_on_decline`).
* **No LLM bill for memory.** Storing and recalling run on Recallic's own small local models, so memory adds no
  tokens to your model provider's bill.
* **Your data stays on your server.** Self-hosted; the plugin talks only to the Recallic URL you configure.
* **Measured.** Recall and answer quality on public benchmarks (LoCoMo, LongMemEval), including a head-to-head with
  Mem0, are published with the raw files: [recallic.com/benchmark](https://www.recallic.com/benchmark).

## Example

Real output of the two tools for one user (a fresh Recallic server, default settings):

| Tool | Input | `text` output |
|---|---|---|
| Store memory | "I moved to Lisbon in March." | `Saved.` |
| Store memory | "I'm allergic to peanuts." | `Saved.` |
| Recall memory | "Where do I live now?" | `Answer: Lisbon` followed by the stored memories |
| Recall memory | "What is my dentist's name?" | `No stored memory answers this. Do not guess about the user's past; say you have no record of it.` |

The second recall is the point: nothing stored answers it, so the model is told to say so rather than given the
Lisbon and peanut memories to guess from.

## Requirements

* A running Recallic server (0.2.5 or newer) that the Dify plugin runtime can reach over HTTP(S). See the
  [Recallic repository](https://github.com/Recallic/Recallic) for setup (Docker or Python).
* A Recallic API key with role `service`, which may act for each of your end users. On the Recallic server:

  ```bash
  python -m backend.tools.keys create --user my-dify-app --role service
  ```

## Setup

1. Install the plugin (Dify Marketplace, or upload the `.difypkg` under **Plugins → Install plugin → Local package**).
2. Open **Tools → Recallic → Authorize** and enter:

   | Field | Value |
   |---|---|
   | Recallic URL | Base URL of your server, e.g. `https://recallic.example.com`. Dify in Docker and Recallic on the same machine: `http://host.docker.internal:8000` (not `localhost`, which is the plugin container itself). |
   | API key | The `service` key. Stored by Dify as a secret. |

   Dify checks the pair with one authenticated request (`GET /memory/stats`); a wrong URL or key is rejected here.

## Usage

### Agent apps

Add both tools to the agent. The model decides when to store and when to recall; the tool descriptions tell it to
store facts in the user's own words and to say it has no record when recall finds nothing. Leave **User ID** empty so
each end user of the app gets their own memory (see below).

### Chatflows and workflows

Add a **Store memory** node after the user's message (content: the user's message) and a **Recall memory** node
before the LLM node (query: the user's message), then put the recall node's `text` output in the LLM prompt.

### Parameters

**Recall memory**

| Parameter | Set by | Notes |
|---|---|---|
| `query` | model / variable | The question, e.g. "Where does the user live?". |
| `user_id` | app builder | Whose memories to search. Empty: the Dify user running the app. |
| `agent_id` | app builder | Recall as this agent (its private memories plus shared ones). Empty: Recallic's `default_agent`. |
| `mode` | app builder | `cautious` declines more (fewer wrong answers), `helpful` answers more counting and time questions; empty: the server's `recall.mode`. |
| `limit` | app builder | Maximum memories returned (1–100, default 5). |
| `keep_on_decline` | app builder | On (default): when Recallic is not sure its memories answer, still return them with a "not sure" note. Off: only the no-record message. |

Output: `text` with the answer span (when Recallic found one) and the dated stored memories (plus a "not sure" note
when Recallic declined), or the no-record message when there are none; and
`json`: `{status, found, answer, memories: [{id, content, timestamp, relevance, trust, answer}], recall_id}`.
`status` is Recallic's `CONSISTENT`, `ABSTAINED` (it declined: nothing it found answers the question with enough
confidence) or `NO_MATCH`; `found` is true only for `CONSISTENT`. A declined recall still lists its memories
unless `keep_on_decline` is off.

**Store memory**

| Parameter | Set by | Notes |
|---|---|---|
| `content` | model / variable | The text to keep, ideally the user's own words (up to 20,000 characters). |
| `user_id` | app builder | Whose memory this is. Empty: the Dify user running the app. |
| `agent_id` | app builder | Store as this agent's private memory. Empty: `default_agent`. |

Output: `text` ("Saved.", or "Already saved; not stored again." for an exact duplicate) and `json`:
`{status, memory_id, conflicts}`, where `conflicts` lists earlier facts this message updates.

### Users

`user_id` is set by the app builder, never by the model, so a model cannot read another user's memories by naming
them. When it is empty the plugin uses the user id Dify passes with each tool call (the end user of a published app,
or your account while debugging). Set it explicitly when one Dify user stands for many people, for example a
workflow called through the API with a single key.

## Connection and errors

* All requests go from the Dify plugin runtime to your Recallic URL, with the key in the `X-API-Key` header and a
  30-second timeout. Use `https://` for a server outside your network.
* Errors from Recallic (wrong key: HTTP 403; rate limit: HTTP 429; unreachable server) are shown as the tool's error
  message. The API key never appears in them.

## Privacy

See [PRIVACY.md](PRIVACY.md). In short: the plugin sends queries and content only to the Recallic server you
configure. Nothing is sent to Recallic's makers or any other third party.

## Development

```bash
pip install -r requirements.txt pytest
RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests
dify plugin package .   # the dify CLI from github.com/langgenius/dify-plugin-daemon releases
```

## Licence

This plugin: Apache-2.0 (see [LICENSE](LICENSE)). The Recallic server is source-available under its own licence; see
the [Recallic repository](https://github.com/Recallic/Recallic).
