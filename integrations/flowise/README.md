# Recallic memory node for Flowise

Website: [recallic.com](https://www.recallic.com)

A **Recallic** node for [Flowise](https://github.com/FlowiseAI/Flowise)'s Memory category. It gives a Flowise agent
or chain long-term memory on a self-hosted [Recallic](https://github.com/Recallic/Recallic) server.

* **No LLM calls for memory.** Storing and searching use Recallic's local models.
* **Before each answer**, it recalls what this user said before that bears on their latest message and puts it at
  the start of the chat history, followed by the chat's recent messages.
* **Says when it has no record.** Each memory is dated, and the model is told a fact stays true until a later
  memory changes it. When Recallic declines (it is not sure its memories answer the message), the model still gets
  them, with a note to say it has no record if none does (**Keep Memories On Decline**, on by default); when no
  memory comes back, the model is told there is no record.
* **Then it stores** what the user said (not the assistant's replies). Repeats are skipped by Recallic.
* **Per user, per agent.** One `service` key serves all your users.

Flowise nodes are built inside the Flowise monorepo, so this folder holds the files for a pull request to
Flowise, laid out at the paths they take there:

```
packages/components/credentials/RecallicApi.credential.ts
packages/components/nodes/memory/Recallic/Recallic.ts
packages/components/nodes/memory/Recallic/Recallic.test.ts
packages/components/nodes/memory/Recallic/recallic.svg
```

## Install (until it is part of Flowise)

Copy the files into a Flowise checkout and build it:

```bash
git clone https://github.com/FlowiseAI/Flowise.git && cd Flowise
cp -r /path/to/recallic/integrations/flowise/packages .
pnpm install && pnpm build && pnpm start
```

Run Recallic ([quickstart](../../docs/quickstart.md)) and create a key with role `service`, which acts for each of
your users:

```bash
python -m backend.tools.keys create --user my-flowise --role service
```

In Flowise, add a **Recallic API** credential with that key, then drop the **Recallic** node (Memory) onto an
agent's or chain's memory input.

**Local or private Recallic.** Flowise blocks requests to `localhost` and private networks by default
(`HTTP_SECURITY_CHECK`). To reach a Recallic on your own machine or network, start Flowise with
`HTTP_SECURITY_CHECK=false`, or set `HTTP_DENY_LIST` to the ranges you still want blocked.

## Options

| Input | Default | What it does |
|---|---|---|
| Base URL | `http://127.0.0.1:8000` | The Recallic API. |
| User ID | empty | Whose memory. Required unless Use Flowise Chat ID is on; can be set per request with `overrideConfig`. |
| Use Flowise Chat ID | off | Use the Flowise chat (session) ID as the Recallic user ID. |
| Agent ID | `flowise` | Recallic agent id; an agent reads back its own private memories and any agent's shared ones. |
| Max Memories | 5 | Memories given to the model. |
| Mode | server default | `cautious` declines more (fewer wrong answers to trick questions); `helpful` answers more counting, ordering and "how long between" questions. |
| Keep Memories On Decline | on | When Recallic is not sure its memories answer, still give them to the model with a "not sure" note. Off: give nothing then. |
| Tell Model On Decline | on | When no memory comes back, tell the model not to guess about the user's past. |
| Search Only | off | Recall only; do not store. |
| Recent Messages | 10 | Recent messages of this chat kept in the history, besides the recalled memories. |
| Memory Key | `chat_history` | For chains that read memory by key. |

## Notes

* Like Flowise's other memory nodes, the recalled memories go into the chat history as an AI message, since Flowise
  history holds only user and AI messages.
* **Clear chat** in Flowise clears that chat's messages only. Long-term memories stay in Recallic; delete them
  through the Recallic API (`DELETE /memory/{id}`, which returns a deletion receipt).
* If Recallic cannot be reached, the agent's call fails with the error; it does not silently go on without memory.
* Needs Recallic server 0.2.5 or newer.

## Tests

`Recallic.test.ts` is a Jest test in Flowise's style (co-located, run by `pnpm --filter flowise-components test`).
It mocks `secureFetch` and checks the requests, the decline handling and what is stored. With
`RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... HTTP_SECURITY_CHECK=false`, it also stores and
recalls against a running Recallic through Flowise's real `secureFetch`.

These tests were run outside the Flowise monorepo, in a minimal harness with Flowise's own `src/Interface.ts` and
`src/httpSecurity.ts`, its Jest config and its dependency versions (`@langchain/classic` 1.0.15,
`@langchain/core` 1.1.20). A full `pnpm build`, Flowise's ESLint, and a run in the Flowise UI have not been done.

Licence: Apache-2.0.
