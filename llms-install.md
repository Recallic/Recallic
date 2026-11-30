# Installing the Recallic MCP server (for AI assistants such as Cline)

The Recallic MCP server is a small local process that talks to a **Recallic server**. The Recallic server must be
running and reachable first; the MCP server stores nothing itself.

## 1. Check for a Recallic server

Ask the user for their Recallic URL (default `http://localhost:8000`) and check it:

```bash
curl -s http://localhost:8000/health
```

`{"status":"ok","api":"ok","engine":"ok"}` means it is running. If not, the user can start one with Docker
(about 700 MB of models download on the first start, then it takes seconds):

```bash
git clone https://github.com/Recallic/Recallic && cd Recallic
docker compose up -d
docker compose logs recallic | grep -A1 "admin API key"      # printed once on the first start
```

## 2. Get an API key

Each user needs a key that starts with `rx_`. Create one on the Recallic server:

```bash
docker compose exec recallic python -m backend.tools.keys create --user <name>
```

Ask the user for the key; never invent one, and never print it back in full.

## 3. Add the MCP server

Requires `uvx` (from uv) or `pip install recallic`. Add to the MCP settings:

```json
{
  "mcpServers": {
    "recallic": {
      "command": "uvx",
      "args": ["recallic"],
      "env": {
        "RECALLIC_API_KEY": "rx_...",
        "RECALLIC_URL": "http://localhost:8000",
        "RECALLIC_AGENT_ID": "cline"
      }
    }
  }
}
```

With `pip install recallic`, use `"command": "recallic-mcp"` and no `args`.

## 4. Check it works

Call `store_memory` with "My favourite editor is VS Code.", then `recall_memory` with "Which editor do I like?".
The answer should mention VS Code. A recall with nothing on record returns status `ABSTAINED` or `NO_MATCH`: that is
Recallic saying it has no record, not an error.

## Tools

`recall_memory`, `store_memory`, `confirm_answer`, `relevant_memories`, `update_memory`, `forget_memory`,
`export_memories`. Memories stored as shared (the default for `store_memory`) are visible to every MCP client of the
same user.
