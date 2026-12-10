# Recallic memory provider for Hermes Agent

Website: [recallic.com](https://www.recallic.com)

Long-term memory for [Hermes Agent](https://github.com/NousResearch/hermes-agent), backed by a self-hosted
[Recallic](https://github.com/Recallic/Recallic) server. It is a Hermes memory-provider plugin with the same shape as
the mem0 provider, so switching is a few lines of config.

* **No LLM calls for memory.** Storing and recalling use Recallic's local models; there is no extraction prompt
  and no separate LLM, embedder or vector database to configure.
* **Across sessions and gateways.** Each turn, what this user said before that bears on their message is added
  to it, whatever session or chat it was said in.
* **Honest.** Each memory is dated, and the model is told a fact stays true until a later memory changes it.
  When Recallic is not sure its memories answer the message, the model still gets them with a note to say it has
  no record if none does (`keep_on_decline`); when no memory comes back, it is told there is no record.
  `recallic_search` does the same.
* **Your data stays on your server**, separated per user and per agent.

## Install

Hermes installs memory providers as directory plugins (not from PyPI): `hermes plugins install` clones this folder
into `$HERMES_HOME/plugins/recallic/` and installs its one Python dependency, the `recallic` client, into Hermes's
own environment (re-applied on `hermes update`).

```bash
hermes plugins install recallic                              # from the Hermes plugin catalog
hermes plugins install Recallic/Recallic/integrations/hermes # or straight from this repo
```

Hermes 1.0 asks before it installs a plugin's Python dependencies: answer **y**. If the question is skipped (a
"no", or an install run from a script), the plugin installs but cannot reach Recallic ("No module named
'recallic'" in the log); run `hermes plugins enable recallic` to install the dependency then, or pass `--yes-deps`
to `hermes plugins install` to answer yes up front.

Run Recallic ([quickstart](../../docs/quickstart.md)) and create a key with role `service`, which acts for each of
your users:

```bash
python -m backend.tools.keys create --user my-hermes --role service
```

Then `hermes memory setup recallic` (asks for the key, URL, user and agent ids), or configure it by hand as below. Check with
`hermes memory status`.

## Switching from mem0

`$HERMES_HOME/config.yaml` (default `~/.hermes/config.yaml`):

```diff
 memory:
-  provider: mem0
+  provider: recallic
```

`$HERMES_HOME/.env`:

```diff
-MEM0_API_KEY=m0-...
-MEM0_HOST=http://localhost:8888
+RECALLIC_API_KEY=rx_...
+RECALLIC_URL=http://localhost:8000
```

That is all. `user_id` and `agent_id` work as in the mem0 provider (same defaults, same precedence: a configured
`user_id`, else the gateway user's id, else `hermes-user`), so each user keeps the same identity. If you set
`MEM0_USER_ID` or `user_id` in `mem0.json`, set `RECALLIC_USER_ID` or `user_id` in `recallic.json` to the same value.
Nothing else from `mem0.json` carries over: there is no `mode`/`oss` block, LLM, embedder or vector store to set up.

The tools are named `recallic_search`, `recallic_add`, `recallic_update` and `recallic_delete` (were `mem0_*`), with
the same arguments; update any skill or prompt that names the old ones.

To bring existing memories across, Recallic imports a Mem0 export:
`recallic.Memory(key, url).import_memories(export, format="mem0", agent_id="hermes", user_id="...")`.

## Configuration

Secrets go in the profile's `.env`; other settings in `$HERMES_HOME/recallic.json` (written by
`hermes memory setup recallic`). Environment variables are the defaults; non-empty file settings override them.

| Key (`recallic.json`) | Env var | Default | What it does |
|---|---|---|---|
| `api_key` | `RECALLIC_API_KEY` | required | Recallic key with role `service` (keep it in `.env`). |
| `base_url` | `RECALLIC_URL` | `http://localhost:8000` | Recallic server URL. |
| `user_id` | `RECALLIC_USER_ID` | gateway user's id, then `hermes-user` | Whose memory. Set a fixed id to share one memory across gateways. |
| `agent_id` | `RECALLIC_AGENT_ID` | `hermes` | Recallic agent id; each agent reads back what it wrote (and what any agent shared). |
| `mode` | `RECALLIC_MODE` | server's `recall.mode` | `cautious` declines more (more "I don't know"); `helpful` answers more counting, ordering and "how long between" questions. |
| `limit` | | 5 | Memories added to the user's message per turn (1 to 50). |
| `memory_type` | | `private` | `shared` makes stored memories visible to the user's other Recallic agents too. |
| `store_turns` | | `true` | Store the user's message after each turn. |
| `keep_on_decline` | | `true` | When Recallic is not sure its memories answer, still add them with a "not sure" note (`false`: add the no-record note instead). |
| `tell_model_on_decline` | | `true` | When no memory comes back, tell the model not to guess about the user's past. |
| `prefetch_wait_secs` | | 5 | How long a turn waits for recall before going ahead without it (Hermes itself stops at 8). |
| `timeout` | | 30 | HTTP timeout for Recallic calls, in seconds. |

## How it works

| Hermes hook | What the provider does |
|---|---|
| `on_turn_start` / `prefetch` | Recalls on the user's message (in the background, from the start of the turn) and adds the memories to it, or the no-record note. Hermes shows "Recallic — recalled N memories". |
| `sync_turn` | Queues the user's message for storing, in order, off the reply path. The assistant's reply is not stored, so the model's guesses never become memories. |
| `system_prompt_block` | Tells the model it has memory and what the tools are for. |
| tools | `recallic_search(query, top_k)`, `recallic_add(content)`, `recallic_update(memory_id, text)`, `recallic_delete(memory_id)`. Update and delete only reach the current user's memories. |
| `shutdown` | Finishes queued stores, then stops. |

Notes:

* Cron runs, subagents and flush agents read memory but never write to it.
* After five failed calls in a row the provider pauses for two minutes, so a stopped server does not slow every
  turn; turns go ahead without memory meanwhile.
* Needs Recallic server 0.2.7 or newer (`recallic_update`; the rest works on 0.2.5+). Tested with Hermes Agent
  v0.23.5 and `recallic` 0.3.3.

## Tests

Against a running Recallic, with Hermes Agent's Python (the tests import Hermes):

```bash
RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... python -m pytest tests
```

They install this folder as a user plugin in a temporary `HERMES_HOME`, load it the way Hermes does at agent start,
and drive it through Hermes's `MemoryManager`.

Licence: Apache-2.0.
