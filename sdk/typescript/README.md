# recallic (TypeScript)

Website: [recallic.com](https://www.recallic.com)

Client for [Recallic](https://github.com/Recallic/Recallic): an LLM-free memory layer for AI
agents. Recallic runs on your own machine, needs no LLM calls, and declines instead of guessing.

```bash
npm install recallic
```

You need a running Recallic server. The quickest way is
`docker compose up -d` in the [repository](https://github.com/Recallic/Recallic); see the quickstart there.

```ts
import { Memory } from "recallic";

const mem = new Memory({ apiKey: process.env.RECALLIC_API_KEY! });   // baseUrl defaults to http://localhost:8000
await mem.store("I moved to Pune last month for a job at Infosys.");
const out = await mem.recall("Where do I live?");
console.log(out.status, out.memories.map((m) => m.content));
await mem.used(out);                                                  // one line of feedback: Recallic learns from it on its own
```

How readily recall answers is one option (server 0.2.5 or newer; default `"balanced"`):

```ts
await mem.recall("Which came first, the Goa trip or the Pune workshop?", { mode: "helpful" });  // fewer refusals, computed_answer
await mem.recall("What dose did the doctor prescribe?", { mode: "cautious" });                    // stricter: declines more
await mem.recall("What dose did the doctor prescribe?", { mode: "cautious_lite" });               // cautious, with a second try before declining
```

Storing a whole conversation at once (server 0.2.6 or newer; an older server gets one store per message):

```ts
await mem.storeMany(["I moved to Pune in March.", { content: "Mira got married.", timestamp: 1717200000 }]);
```

Correcting a memory keeps when it was said; the memory gets a new id (server 0.2.7 or newer):

```ts
await mem.update(memoryId, "I moved to Mumbai in March.");
// keep the wrong version as withdrawn (never used to answer): update(..., { keepPrevious: true, reason: "typo" }), then mem.corrections()
```

With an LLM: `context()` gives the recalled memories as prompt text, and `answer()` combines your LLM with
Recallic's own checked answer (your LLM first; Recallic's answer when the LLM says it does not know):

```ts
const text = await mem.context("Where do I live?");
const res = await mem.answer("Where do I live?", (system, user) => myLlm(system, user));
console.log(res.answer, res.source);   // "llm" | "recallic" | "none"
```

On questions about facts that change over time (a held-out test of 71 questions, gpt-4o-mini), `answer()` got 61 right
and 2 wrong; Mem0 with the same model 51 / 0, Zep's Graphiti 50 / 3.

Decisions (needs a server with decision memory): record what was chosen, why and over what; a later decision on the
same subject replaces it and the old one stays as history. Who decided is the key that recorded it.

```ts
await mem.decide("orders database", "PostgreSQL", { reasons: ["we need transactions"], alternatives: ["MongoDB"] });
const out = await mem.why("Why did we pick Postgres?");   // out.answer.text, out.decision (current + history)
const all = await mem.decisions({ subject: "orders database" });
```

## Changes

* **0.3.5**: `decide()`, `decisions()` and `why()`, with the `Decision` and `DecisionGroup` types.
  `update(id, content, { keepPrevious: true, reason })` keeps a wrong statement as withdrawn instead of deleting it (never
  used to answer); `corrections()` lists them and `known(at)` shows what was on record at a past moment. Needs a server
  from 16 December 2026 or later; check `previous_kept` in the result.
* **0.3.3**: `context()` and `answer()` (above), plus `formatContext()` and `combine()` for your own prompts.
* **0.3.0**: renamed from `recallix` to **`recallic`**: `npm install recallic`, `import { Memory } from "recallic"`.
  Nothing else changed.
* **0.2.7**: `update(memoryId, content)` corrects a memory (`PUT /memory/{id}`).
* **0.2.6**: `storeMany(items)` stores many messages in one request per 100 (`POST /memory/store_batch`);
  `store(content, { timestamp })` keeps when a message was originally said.
* **0.2.5**: `recall(query, { mode: "cautious" | "balanced" | "helpful" })`. (Version aligned with the Python SDK.)

Node 18+ (uses the built-in `fetch`). License: Apache-2.0.
