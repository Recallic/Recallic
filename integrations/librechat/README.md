# Recallic memory for LibreChat

Website: [recallic.com](https://www.recallic.com)

Long-term memory for [LibreChat](https://www.librechat.ai) from your own Recallic server, through Recallic's MCP
server. No code to install in LibreChat: you add one entry to `librechat.yaml`. Storing and recalling make no LLM
calls, and when nothing stored answers a question, recall says so instead of returning near-misses.

The model gets these tools: `recall_memory`, `store_memory`, `relevant_memories`, `update_memory`, `forget_memory`,
`confirm_answer`, `export_memories`.

## Requirements

* A running Recallic server ([quickstart](../../docs/quickstart.md)) that LibreChat can reach.
* `uvx` (from [uv](https://docs.astral.sh/uv/)) or `pip install recallic` on the machine where LibreChat runs. LibreChat
  starts the MCP server itself as a local process. The stock LibreChat Docker image is Node-only, so with Docker you
  need an image that also has Python and `uv` (or run LibreChat outside Docker).

## Setup: each user brings their own key (recommended)

Each LibreChat user creates their own Recallic key (`python -m backend.tools.keys create --user <name>`) and pastes it
into LibreChat once. Memories stay separate because every key belongs to one user.

```yaml
# librechat.yaml
mcpServers:
  recallic:
    type: stdio
    command: uvx
    args: ["recallic"]
    title: "Recallic memory"
    description: "Long-term memory from your Recallic server"
    env:
      RECALLIC_URL: "http://localhost:8000"          # from a container: http://host.docker.internal:8000
      RECALLIC_API_KEY: "{{RECALLIC_API_KEY}}"
      RECALLIC_AGENT_ID: "librechat"
    customUserVars:
      RECALLIC_API_KEY:
        title: "Recallic API key"
        description: "Your personal Recallic key (starts with rx_)."
        sensitive: true
```

Restart LibreChat after editing `librechat.yaml`. Each user is asked for the key the first time they use the server,
and can change it later under *Configure* in the chat composer or in *MCP Settings*. LibreChat connects servers that
use `customUserVars` per user.

## Setup: one service key for everyone (check before relying on it)

With a key of role `service`, the MCP server can act for each LibreChat user through `RECALLIC_USER_ID` (recallic
0.3.3 or newer):

```yaml
mcpServers:
  recallic:
    type: stdio
    command: uvx
    args: ["recallic"]
    env:
      RECALLIC_URL: "http://localhost:8000"
      RECALLIC_API_KEY: "${RECALLIC_SERVICE_KEY}"     # from LibreChat's server environment
      RECALLIC_USER_ID: "{{LIBRECHAT_USER_ID}}"
      RECALLIC_AGENT_ID: "librechat"
```

**Check this first.** It is only safe if your LibreChat version starts a separate MCP process for each user;
LibreChat's documentation does not say so for stdio servers that use `{{LIBRECHAT_USER_ID}}`. Test with two accounts:
store a fact as one user and ask for it as the other. The second user must get no answer. If they get the first
user's fact, use per-user keys instead.

## Notes

* `RECALLIC_AGENT_ID` keeps LibreChat's memories apart from other clients' unless they are stored as shared;
  `store_memory` stores as shared by default, so Claude Desktop or Cursor with the same user see them too.
* LibreChat's own "Memories" feature is separate and uses an LLM; this setup does not change it.
* Tested: the Recallic MCP server with `RECALLIC_USER_ID` (one service key, two users kept apart) against a live
  Recallic server. The LibreChat configuration itself follows LibreChat's documentation and was not run here.

Licence: Apache-2.0 (the `recallic` package). The Recallic server is source-available (FSL-1.1-ALv2).
