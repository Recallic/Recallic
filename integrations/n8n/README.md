# n8n-nodes-recallic: Recallic memory for n8n

Website: [recallic.com](https://www.recallic.com)

This is an n8n community node. It lets a workflow, or an n8n AI Agent, store and recall a user's long-term
memory on a self-hosted [Recallic](https://github.com/Recallic/Recallic) server.

* **No LLM calls for memory.** Storing and searching use Recallic's local models.
* **Says when it has no record.** When none of the stored memories answers a question, Recallic declines and the
  node returns `answered: false`. The dated memories it found still come back, with a message that Recallic is not
  sure they answer (so an agent can use an older fact that still holds, or say it has no record); with no memories,
  or with **Keep Memories on Decline** off, a plain "no stored memory answers this" message and no memories.
* **Per user, per agent.** One `service` key serves all your users: set **User ID** on the node (an expression
  such as `{{ $json.userId }}` works).
* **Your data stays on your server.**

[n8n](https://n8n.io/) is a [fair-code licensed](https://docs.n8n.io/sustainable-use-license/) workflow
automation platform.

## Install

In n8n: **Settings → Community Nodes → Install**, and enter `n8n-nodes-recallic`. See n8n's
[installation guide](https://docs.n8n.io/integrations/community-nodes/installation/).

Run Recallic ([quickstart](../../docs/quickstart.md)) and create a key with role `service`, which acts for each of
your users:

```bash
python -m backend.tools.keys create --user my-n8n --role service
```

## Credentials

Create a **Recallic API** credential:

| Field | What to enter |
|---|---|
| URL | Where Recallic runs, e.g. `http://localhost:8000` (from n8n in Docker: `http://host.docker.internal:8000`). |
| API Key | A Recallic key. Role `service` acts for each User ID; a user's own key acts only for that user. |

n8n checks the credential with `GET /memory/stats`. The key is sent as the `X-API-Key` header.

## Operations

**Memory → Store** stores one message (`POST /memory/store`). Output: `status` (`stored` or
`skipped_duplicate`), `memoryId`, and `conflicts` (facts this message changes, with the previous value).

**Memory → Recall** answers a question from the user's memory (`POST /memory/recall`). Output:

| Field | Meaning |
|---|---|
| `answered` | `true` only when Recallic found a memory that answers the question (status `CONSISTENT`). |
| `status` | `CONSISTENT`, `ABSTAINED` (it declined) or `NO_MATCH`. |
| `answer` | The answer span Recallic read from the best memory, or `null`. |
| `message` | Only when `answered` is `false`: "Recallic is not sure these answer..." when memories came back, else "No stored memory answers this...". |
| `note` | When memories came back: "(Each memory is dated. A fact stays true until a later memory changes it.)" |
| `memories` | `id`, `content`, `date` (e.g. `01 Mar 2024`, UTC), `relevance`, `trust`, `timestamp`. On a decline: the memories Recallic kept, or empty. |
| `recallId` | For feedback through the Recallic API. |

### Fields

| Field | Default | What it does |
|---|---|---|
| Query / Content | (required) | The question to recall for, or the message to store. |
| User ID | empty | Whose memory. Needed with a `service` key; leave empty with a user's own key. |
| Agent ID | `n8n` | Recallic agent id. An agent reads back its own private memories and any agent's shared ones. |
| Max Memories | 5 | Recall: at most this many memories (1 to 100). |
| Mode | server default | Recall: `cautious` declines more (fewer wrong answers to trick questions); `helpful` answers more counting, ordering and "how long between" questions. |
| Simplify Output | on | Off returns Recallic's full response (receipts, explanations, debug). |
| Options → Memory Type | `private` | Store: `shared` makes the memory readable by every agent of this user. |
| Options → Keep Memories on Decline | on | Recall: when Recallic declines, still return its memories with the "not sure" message. Off: none, only "no record". |
| Options → Deep | off | Recall: re-read the candidates with a re-ranker; better when the answer is spread over several memories, slower. |

## Use with an AI Agent

The node is marked usable as a tool, so it can be attached to n8n's **AI Agent** node as a tool (Recall for
looking things up, Store for remembering). Let the model fill Query or Content with `$fromAI()`, and set User ID
from the chat trigger, e.g. `{{ $('When chat message received').item.json.sessionId }}`, so each user only
reaches their own memory. When the tool returns `answered: false`, the agent is told Recallic is not sure the
memories answer (or that there is no record), and to say so rather than guess.

## Compatibility

Built with `@n8n/node-cli` 0.58.9 against `n8n-workflow` 2.49.7 (n8n 2.x). Needs a Recallic server with
`mode` support on recall (0.2.5 or newer).

## Tests

```bash
npm install
npm run build
npm run lint
npm test
```

`npm test` runs the built node with a minimal stand-in for n8n's execution context. With a running Recallic,
`RECALLIC_URL=http://localhost:8000 RECALLIC_SERVICE_KEY=rx_... npm test` also stores and recalls against it,
through the credential's own header and test request.

Licence: MIT. This package alone uses MIT, because n8n requires it for verified community nodes; the other
Recallic integrations are Apache-2.0 and the Recallic server is source-available.
