# Recallic memory provider for Hermes Agent

Website: [recallic.com](https://www.recallic.com)

Long-term memory for [Hermes Agent](https://github.com/NousResearch/hermes-agent). By default
[Recallic](https://github.com/Recallic/Recallic) runs inside Hermes: no server, no Docker, no API key. It can also use
a Recallic server you run. It is a Hermes memory-provider plugin with the same shape as the mem0 provider, so switching
is a few lines of config.

* **No LLM calls for memory.** Storing and recalling use Recallic's local models; there is no extraction prompt
  and no separate LLM, embedder or vector database to configure.
* **Across sessions and gateways.** Each turn, what this user said before that bears on their message is added
  to it, whatever session or chat it was said in.
* **Honest.** Each memory is dated, and the model is told a fact stays true until a later memory changes it.
  When Recallic is not sure its memories answer the message, the model still gets them with a note to say it has
  no record if none does (`keep_on_decline`); when no memory comes back, it is told there is no record.
  `recallic_search` does the same.
* **Your data stays on your machine** (or your server), separated per user and per agent.

## Install

```bash
hermes plugins install recallic     # from the Hermes plugin catalog; answer y to its Python dependencies
hermes memory setup recallic        # choose "On this machine", download the models
hermes                              # start a new session
```

If setup stops after installing the packages and asks you to run it again, do: Hermes loads new packages only when it
starts.

To check it, tell Hermes something about yourself, quit, start again and ask. `hermes memory status` shows whether the
provider is active.

**What it downloads.** Two models from the Hugging Face Hub, once, about 630 MB: `BAAI/bge-small-en-v1.5` (search) and
`Recallic/roberta-base-squad2-onnx` (checks whether a memory answers the question). Setup offers to do it; otherwise
the first session does it in the background, and Hermes works without memory until it is done. What you say in the
meantime is stored once the models are ready. After that nothing leaves your machine for memory: no calls, no
telemetry. Hermes needs about 500 MB more memory while the models are loaded.

**Where things are.** Memories are in `$HERMES_HOME/recallic-data` (included in `hermes backup`); models are in
`$HERMES_HOME/cache/recallic-models` (not in the backup; downloaded again if missing).

Hermes installs memory providers as directory plugins (not from PyPI): it clones this folder into
`$HERMES_HOME/plugins/recallic/` and installs its Python dependencies (`recallic` and `recallic-engine`, which brings
`onnxruntime` and `transformers`, not torch) into its own environment, again after `hermes update`. To install
straight from this repo: `hermes plugins install Recallic/Recallic/integrations/hermes`.

If the question about Python dependencies is skipped (a "no", or an install run from a script), the plugin installs but
cannot run; `hermes plugins enable recallic` installs them then, and `--yes-deps` on `hermes plugins install` answers
yes up front.

### On a Recallic server instead

For several machines, or memory shared with other agents. Run Recallic ([quickstart](../../docs/quickstart.md)) and
create a key with role `service`, which acts for each of your users:

```bash
python -m backend.tools.keys create --user my-hermes --role service
```

Then `hermes memory setup recallic` and choose the server (it asks for the URL and key), or set `RECALLIC_API_KEY` and
`RECALLIC_URL` in the profile's `.env`. An installation that already has them keeps using its server.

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
```

That is all (add `RECALLIC_API_KEY` and `RECALLIC_URL` to use a server). `user_id` and `agent_id` work as in the mem0 provider (same defaults, same precedence: a configured
`user_id`, else the gateway user's id, else `hermes-user`), so each user keeps the same identity. If you set
`MEM0_USER_ID` or `user_id` in `mem0.json`, set `RECALLIC_USER_ID` or `user_id` in `recallic.json` to the same value.
Nothing else from `mem0.json` carries over: there is no `mode`/`oss` block, LLM, embedder or vector store to set up.

The tools are named `recallic_search`, `recallic_add`, `recallic_update` and `recallic_delete` (were `mem0_*`), with
the same arguments; update any skill or prompt that names the old ones.

To bring existing memories across, a Recallic server imports a Mem0 export (not available for memory on this machine yet):
`recallic.Memory(key, url).import_memories(export, format="mem0", agent_id="hermes", user_id="...")`.

## Configuration

Secrets go in the profile's `.env`; other settings in `$HERMES_HOME/recallic.json` (written by
`hermes memory setup recallic`). Environment variables are the defaults; non-empty file settings override them.

| Key (`recallic.json`) | Env var | Default | What it does |
|---|---|---|---|
| `storage` | | `server` if a key or URL is set, else `local` | `local`: the engine runs inside Hermes. `server`: a Recallic server. |
| `local_dir` | `RECALLIC_LOCAL_DIR` | `recallic-data` in `$HERMES_HOME` | Local: the folder with the memories. |
| `api_key` | `RECALLIC_API_KEY` | | Server: Recallic key with role `service` (keep it in `.env`). |
| `base_url` | `RECALLIC_URL` | `http://localhost:8000` | Server: its URL. |
| `user_id` | `RECALLIC_USER_ID` | gateway user's id, then `hermes-user` | Whose memory. Set a fixed id to share one memory across gateways. |
| `agent_id` | `RECALLIC_AGENT_ID` | `hermes` | Recallic agent id; each agent reads back what it wrote (and what any agent shared). |
| `mode` | `RECALLIC_MODE` | `balanced` (the server's `recall.mode`) | `cautious` declines more (more "I don't know"); `helpful` answers more counting, ordering and "how long between" questions. `cautious_lite` needs a third model locally (90 MB, downloaded on first use). |
| `limit` | | 5 | Memories added to the user's message per turn (1 to 50). |
| `memory_type` | | `private` | `shared` makes stored memories visible to the user's other Recallic agents too. |
| `store_turns` | | `true` | Store the user's message after each turn. |
| `keep_on_decline` | | `true` | When Recallic is not sure its memories answer, still add them with a "not sure" note (`false`: add the no-record note instead). |
| `tell_model_on_decline` | | `true` | When no memory comes back, tell the model not to guess about the user's past. |
| `prefetch_wait_secs` | | 5 | How long a turn waits for recall before going ahead without it (Hermes itself stops at 8). |
| `timeout` | | 30 | Server: HTTP timeout, in seconds. Also how long exit waits for queued messages (plus 5). |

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
* The local engine loads in the background in a few seconds when Hermes starts. Its threads: one that loads it, one
  that recalls at the start of each turn, one that stores queued messages.
* The CLI and the gateway of one profile can run at the same time on the same folder; each sees what the other stored.
* Each profile has its own memory folder, also when one gateway serves several profiles (they share the loaded models).
* After five failed calls in a row the provider pauses for two minutes, so a stopped server does not slow every
  turn; turns go ahead without memory meanwhile.
* A server needs to be Recallic 0.2.7 or newer. Tested with Hermes Agent v0.23.5, v1.0.0 and v1.0.4 on macOS.
* Licences: this plugin and the `recallic` client are Apache-2.0; `recallic-engine`, which runs inside Hermes in local
  mode, is source-available under FSL-1.1-ALv2.

## Tests

`python -m pytest tests` runs the offline ones. The others need a running Recallic and Hermes Agent's Python (they
import Hermes):

```bash
RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... python -m pytest tests
```

Those install this folder as a user plugin in a temporary `HERMES_HOME`, load it the way Hermes does at agent start,
and drive it through Hermes's `MemoryManager`.

Licence: Apache-2.0.
