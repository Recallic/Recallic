# Recallic

**Long-term memory for AI agents that never calls an LLM, keeps facts current when they change, and says "I don't
know" instead of guessing.** Runs inside your Python app or as your own server.

- **No LLM to save or search:** $0 per message, about 10 ms to save one. Mem0 and Zep call an LLM for every message.
- **The most right answers when facts change** ("Where did I work in 2024?", "Who's my manager now?"): 61 of 71 on a
  fresh test, against 51 for Mem0 and 50 for Zep's Graphiti, same AI for all ([compare](https://www.recallic.com/compare)).
- **Says "I don't know"** when nothing it stored answers, instead of handing your model a near miss.
- **Runs anywhere:** `pip install` into your app, or your own server with Docker Compose for any language.

Free to self-host. The server is source-available under FSL-1.1 (each version becomes Apache-2.0 after two years);
the SDKs and integrations are Apache-2.0. Details: [License](#license).

[![PyPI](https://img.shields.io/pypi/v/recallic?label=PyPI)](https://pypi.org/project/recallic/)
[![npm](https://img.shields.io/npm/v/recallic?label=npm)](https://www.npmjs.com/package/recallic)
[![MCP Registry](https://img.shields.io/badge/MCP_Registry-com.recallic%2Frecallic-0A66C2)](https://registry.modelcontextprotocol.io/v0/servers?search=com.recallic/recallic)
[![Dify Marketplace](https://img.shields.io/badge/Dify_Marketplace-Recallic-1C64F2)](https://marketplace.dify.ai/plugins/recallic/recallic)
[![LangChain docs](https://img.shields.io/badge/LangChain_docs-RecallicMiddleware-1C3C3C)](https://docs.langchain.com/oss/python/integrations/middleware)
[![Recallic MCP server](https://glama.ai/mcp/servers/Recallic/Recallic/badges/score.svg)](https://glama.ai/mcp/servers/Recallic/Recallic)
[![Hermes Agent](https://img.shields.io/badge/Hermes_Agent-plugin_catalog-7C3AED)](https://github.com/NousResearch/hermes-agent/blob/main/plugin-catalog/recallic.yaml)
[![awesome-ai-agents](https://img.shields.io/badge/awesome--ai--agents-long--term_memory-FC60A8)](https://github.com/slavakurilyak/awesome-ai-agents/blob/main/catalog/categories/long-term-memory.md)

[![Watch the 50-second demo: a week of messy texting, three answers, and one honest decline](public/videos/recallic-demo-poster.jpg)](https://www.recallic.com/videos/recallic-demo.mp4)

*50-second demo, narrated (click to play). Every message, answer and timing in it comes from a real run.*

## Install

**Inside your Python app** (no server, no Docker; Python 3.10+; [embedded mode](https://www.recallic.com/embedded)):

```bash
pip install "recallic[local]"
```

```python
from recallic import LocalMemory

mem = LocalMemory("./recallic-data")
mem.store("I worked at Infosys for three years.")
mem.store("I joined Zoho last week!")
print(mem.recall("Where do I work?")["answer"]["text"])               # Zoho
print(mem.recall("When is my dentist appointment?")["status"])        # ABSTAINED: nothing answers it
```

Measured from a fresh virtualenv on an Apple M4: about 40 s to install; the first run downloads about 630 MB of
small local models once (under 3 minutes on our connection), after which the script runs in about 3 s. Saving a
memory takes about 5 ms and a recall about 28 ms. Measurement: [`eval/quickstart_timing.py`](eval/quickstart_timing.py),
result: [`eval/results/quickstart/`](eval/results/quickstart/quickstart_2026-12-07.json). On macOS, the built-in
`/usr/bin/python3` is 3.9: use a newer Python (e.g. `brew install python`).

**As a server** (any language, MCP clients, the [integrations](#getting-started)):

```bash
git clone https://github.com/Recallic/Recallic && cd Recallic
docker compose up -d                                     # API on localhost:8000
docker compose exec recallic cat /data/.admin_key        # your admin key (then: rm it)
docker compose exec recallic python -m backend.tools.keys create --user alice
pip install recallic                                     # or: npm install recallic
```

```python
from recallic import Memory
mem = Memory(api_key="rx_...")
mem.store("I moved to Pune last month.")
print(mem.recall("Where do I live?")["memories"][0]["content"])   # I moved to Pune last month.
res = mem.answer("Where do I live?", llm=my_llm)                  # your LLM + Recallic's own checked answer
```

No install: [try it in your browser](https://www.recallic.com/demo). One-click Render, no-Docker setup, MCP and the
LangChain, LlamaIndex, CrewAI, n8n, Dify, Open WebUI and other integrations: [Getting started](#getting-started).

Start from a template:
[Claude Code / Claude Desktop / Cursor](https://github.com/Recallic/recallic-claude-mcp) (local, no server or key),
[Next.js chatbot with the Vercel AI SDK](https://github.com/Recallic/recallic-vercel-ai-chatbot),
[LangChain agent](https://github.com/Recallic/recallic-langchain-agent).

Want it hosted, or team features (shared spaces, permissions, an audit log)? [Join the Cloud / Pro waitlist](https://www.recallic.com/#pricing).

Building an agent and want help setting up its memory? [Start a discussion](https://github.com/Recallic/Recallic/discussions)
or write to hello@recallic.com. Early teams get free hands-on setup help.

## Recallic vs Mem0, Zep and Letta

| | **Recallic** | Mem0 | Zep | Letta |
|---|---|---|---|---|
| Calls an LLM to save memories | **No** | Yes (3.6 calls per message, measured) | Yes (Graphiti extracts facts with an LLM) | Yes (the agent writes memory through tool calls) |
| Right answers when facts change (71 questions, fresh test, same AI) | **61** (2 wrong) | 51 (0 wrong) | 50 (3 wrong, Graphiti) | not tested |
| Right answers on LoCoMo conv-47 (190 questions, same AI) | **65 of 100** | 60 of 100 | not tested | not tested |
| Time to save one message (median) | **0.01 s** | 2.1 s | 7.8 s (Graphiti) | not tested |
| AI cost to save a million messages | **$0** | about $1,500 | an LLM bill per message | an LLM bill per message |
| When nothing stored answers | **Says so** (built-in answer check) | Returns the closest matches | Returns search results | The agent decides |
| Runs | Inside your Python app, or your own server | Library, or managed cloud | Zep Cloud (managed); Graphiti self-hosted with a graph database | Server, or Letta Cloud |
| Licence | Server: FSL-1.1-ALv2 (source available); SDKs and integrations: Apache-2.0 | Apache-2.0 | Graphiti: Apache-2.0; Zep Cloud: commercial | Apache-2.0 |

Where the others do better: Mem0 gave fewer wrong answers on the changing-facts test (0 vs 2, within noise) and
declined more LoCoMo trick questions (39 of 40 vs 36); Zep and Letta offer managed clouds. Every run, question and
answer: [`eval/results/mem0_comparison/`](eval/results/mem0_comparison/); the full comparison:
[recallic.com/compare](https://www.recallic.com/compare). Zep was tested as Graphiti, its open-source engine; Letta
was not benchmarked.

**Several agents and users on one memory:** 9 of 9 readiness checks pass on the real server, with no LLM
(cross-agent sharing, private and cross-user isolation, a changed decision, "why did we pick it?", 8 agents
writing at once, deletion and user erasure, and 100,000 memories with recall at 179 ms median). Not there yet:
memory shared above one user, per-space permissions and an audit log (the next version). Script:
[`eval/readiness/`](eval/readiness/run_readiness.py); results:
[`eval/results/readiness/`](eval/results/readiness/readiness_2026-12-05.json).

## What it is

* **No LLM in the memory pipeline.** Fact extraction, schema tagging, importance, ranking,
  reflections and predictions are rules, embeddings and small fitted models. Nothing generates
  text. Three small encoder models run locally on CPU: the embedding model (bge-small, 33M
  parameters; or Ollama / an API), the answer check (a SQuAD 2.0 reader, 125M) and, for deep
  recall, a re-ranker (MiniLM cross-encoder, 22M). No per-token bill, no API key.
* **Per-user HNSW vector engine in C++** (NEON / AVX2), rebuilt from SQLite on start, so
  the engine can restart at any time without losing anything.
* **Learned, explainable recall.** Each result carries its relevance and the feature
  breakdown behind it, plus a top-level `answer` (the span a local reader found). Weights
  and the abstention threshold are fitted on labelled data, and the ranker refits itself
  nightly from your users' feedback (`mem.used(out)`), keeping a new fit only if it ranks
  better on feedback it was not fitted on.
* **Deep recall for spread-out answers.** `mem.recall(question, deep=True)` re-reads the top 100
  candidates with a small local re-ranker: slower, but finds more of the evidence when the
  answer is spread over several memories. Measurements: [`eval/results/retrieval_fixes/`](eval/results/retrieval_fixes/).
* **You choose how cautious it is.** `mem.recall(question, mode="cautious" | "cautious_lite" | "balanced" | "helpful")`
  (default `balanced`; server-wide `recall.mode`). `cautious` reads with Recallic's own stricter reader and
  says "I don't know" far more often; `cautious_lite` is cautious with one re-ranked second try before it
  declines (fewer refusals, still declines most trick questions:
  [`eval/results/bench_locomo/adaptive_conv44/`](eval/results/bench_locomo/adaptive_conv44/README.md)); `helpful` answers more counting, ordering and "how long between"
  questions and, when it can do so safely, returns the worked-out result (`computed_answer`: "41 days",
  or the order, with the dates in the receipt). Each mode's measured trade-off is in
  [`eval/results/aggregation_check/`](eval/results/aggregation_check/README.md).

## Measured results

Copied from [`eval/results/RESULTS.md`](eval/results/RESULTS.md) (generated 2026-12-02 on an
Apple M4; regenerate with the commands in [`eval/README.md`](eval/README.md)). The website's
Benchmarks page reads the same files. Embeddings: `BAAI/bge-small-en-v1.5`, real engine, no LLM
anywhere, API cost $0.

**LongMemEval_S in a third-party harness (answers graded):** run once in Supermemory's
[MemoryBench](https://github.com/supermemoryai/memorybench), with its questions, answer prompt, judge and scoring, and
gpt-4o-mini answering and judging: **306 of 500 right (61.2%)**, answering session in the top 10 for 87.4%.
By type: something the assistant said 53/56, something the user said 62/70, a fact that changed 50/78, when
something happened 72/133, combining several conversations 59/133, what the user likes 10/30. Not comparable with
published scores that use larger answering models. Setup and how to rerun it:
[`eval/memorybench/`](eval/memorybench/PROTOCOL.md); the harness's report:
[`eval/results/memorybench/`](eval/results/memorybench/longmemeval-s-2026-12-06/README.md).

**LongMemEval_S** (public benchmark: 500 questions over 246,750 chat turns; never used to fit or
choose anything, each run uses a configuration fixed beforehand). Share of each question's
evidence in the top 10:

| recall@10 | overall | multi-session | temporal | knowledge update | single-session user | preference |
|---|---|---|---|---|---|---|
| Recallic ranking | 0.860 | 0.748 | **0.838** | 0.963 | 0.977 | 0.717 |
| Recallic, served (default) | 0.777 | 0.626 | 0.702 | 0.935 | **0.984** | 0.794 |
| Recallic, served (deep recall) | 0.814 | 0.729 | 0.738 | **0.979** | 0.969 | 0.739 |
| Recallic, served, declines keep their results* | 0.834 | 0.704 | 0.791 | 0.935 | **0.984** | 0.794 |
| Recallic, served, deep recall + declines keep their results* | **0.871** | **0.807** | 0.827 | **0.979** | 0.969 | 0.739 |
| Dense vectors (same embeddings) | 0.798 | 0.737 | 0.674 | 0.903 | 0.898 | **0.828** |
| BM25 | 0.767 | 0.636 | 0.753 | 0.889 | 0.930 | 0.444 |

The ranking puts 8% more evidence in the top 10 than dense search with the same embeddings.
What is *served* is lower, because recall declines when its answer check finds no answer: it
declined 43.3% of the 30 unanswerable questions, but also 9.8% of the 470 answerable ones. The
answer check's threshold was set on a different dataset and needs calibrating per deployment.

\* Per-request option `keep_on_decline=True` (off unless asked for; server-wide:
`recall.keep_results_on_decline`): recall declines exactly as often, but a decline still returns its results, marked `ABSTAINED` with no answer, and the agent
decides whether to use them. These rows count those low-confidence results as served.
Earlier runs stay in [`eval/results/`](eval/results/) (`longmemeval_s_*.json`).

**Memory pipeline**: held-out test split, real engine:

| Metric | Result |
|---|---|
| Recall hit@1 / hit@3 (answerable questions) | 0.86 / 0.93 |
| Unanswerable questions correctly declined | 3/4 (false abstention on answerable: 0.07) |
| Fact extraction F1 | 0.93 |
| Schema accuracy | 0.85 |
| Importance ROC AUC | 1.00 |
| Recall / store latency, p50 (incl. embedding) | 41.3 ms / 16.1 ms |
| Legacy adversarial gauntlet v1–v3 | 8/12 |
| Legacy 500-turn retention, recall@1 | 7/8 |

The test split has been evaluated several times during development, so treat it as a
regression check rather than an unseen benchmark.

**LoCoMo** (public benchmark; test split: 5 conversations, 3,122 turns, 987 questions; held out
from fitting, but evaluated repeatedly during development). Evidence retrieved, no LLM involved:

| recall@10 | overall | multi-hop | temporal | open-domain | single-hop |
|---|---|---|---|---|---|
| **Recallic** | **0.764** | **0.467** | **0.769** | **0.420** | **0.896** |
| Dense vectors (same embeddings) | 0.570 | 0.393 | 0.584 | 0.351 | 0.646 |
| BM25 | 0.527 | 0.208 | 0.543 | 0.293 | 0.651 |

Recallic declined 28.7% of LoCoMo's 209 adversarial questions (they attribute something the
conversation did discuss to the wrong person) and wrongly declined 4.2% of the 778 answerable
ones. For conversations between people (memories stored with the speaker's name), recall re-ranks
its top 100 candidates with a small local cross-encoder before deciding (`recall.rerank.first: chat`,
since 1 Dec 2026; user / assistant chats are unaffected). Multi-hop questions, whose answer is
spread over several messages, remain the weak spot. Measurements:
[`eval/results/ranking/`](eval/results/ranking/README.md).

The legacy gauntlet and retention benchmarks are the pre-existing ones from this repository.
Earlier versions of this README reported 10/12 and 75% for them. Those scores depended on
answers hardcoded into the recall code (e.g. a fixed alias table), which has been removed.

**Vector engine** (single thread, recall@10 against exact search, M=16, efConstruction=100, efSearch=50):

| Vectors | Dim | Data | Recall@10 | Search avg / p99 | Build |
|---|---|---|---|---|---|
| 100,000 | 128 | clustered | 0.980 | 0.082 / 0.116 ms | 8.8 s |
| 100,000 | 384 | clustered | 0.956 | 0.164 / 0.274 ms | 25.3 s |
| 1,000,000 | 128 | clustered | 0.921 | 0.173 / 0.648 ms | 127 s |
| 100,000 | 128 | uniform random | 0.189 (hnswlib: 0.190) | 0.149 ms | 17.9 s |

Uniform random vectors are the known worst case for HNSW; the reference implementation
(hnswlib) gets the same recall on the same data, which validates the engine. These numbers exclude
the Python API and the embedding model.

**Limits worth knowing:**
* The eval sets are small and were written by the same author as the extraction rules.
* Fact extraction is rule-based. It misses phrasings such as "we have a…", "rescheduled to"
  and "also called"; unextracted facts are still stored and searchable, just not versioned.

## Architecture

```
client ──X-API-Key──▶ FastAPI (server.py)
                        ├─ store:  dedupe → embed once → facts → schema → importance
                        │          → SQLite (row + embedding + FTS5) → engine /add
                        ├─ recall: aliases → FTS5 + entity index + user's HNSW → learned ranker
                        │          → truth arbitration → multi-hop → abstain below threshold
                        ├─ index sync: SQLite → engine (startup, engine restart, reindex)
                        └─ jobs: world state · next-topic prediction · reflections · forgetting
                      SQLite (system of record)        C++ engine (one HNSW index per user)
```

Diagrams: [`docs/architecture_high_level.puml`](docs/architecture_high_level.puml),
[`docs/architecture_technical_depth.puml`](docs/architecture_technical_depth.puml).

## Getting started

**Docker (recommended):**

```bash
git clone https://github.com/Recallic/Recallic && cd Recallic
docker compose up -d                                       # engine + API on localhost:8000
docker compose exec recallic cat /data/.admin_key    # your admin key (then: rm it)
docker compose exec recallic python -m backend.tools.keys create --user alice
pip install recallic                                       # Python SDK + recallic-mcp
npm install recallic                                       # TypeScript / Node 18+
```

Or the prebuilt image, no clone and no build (linux/amd64 and arm64):

```bash
docker run -d --name recallic -p 127.0.0.1:8000:8000 -v recallic-data:/data ghcr.io/recallic/recallic:latest
docker exec recallic cat /data/.admin_key                  # your admin key (then: rm it)
docker exec recallic python -m backend.tools.keys create --user alice
```

```python
from recallic import Memory
mem = Memory(api_key="rx_...")
mem.store("I moved to Pune last month.")
print(mem.recall("Where do I live?")["memories"][0]["content"])
```

**On a server, in one click:**

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Recallic/Recallic)

It runs in your own Render account, and you pay Render for it directly. It uses a 2 GB instance (Recallic needs
about 0.75 GB measured, so the 512 MB instances are too small) and a 5 GB disk for your data and the models.
Render generates the admin API key for you: copy `RECALLIC_ADMIN_KEY` from the service's Environment tab. On
**Railway**: New project → Deploy from GitHub repo → add a volume mounted at `/data` → set the variables `PORT=8000`
and `RECALLIC_ADMIN_KEY` (a long random value, e.g. from `openssl rand -base64 32`; it becomes your admin key) →
generate a domain. The key is never printed in the logs.
On any VPS with 2 GB of memory, the Docker commands above work as they are.

**Without Docker:**

```bash
pip install -r requirements-local.txt           # API + local embeddings and answer check
python -m backend.tools.get_engine              # prebuilt vector engine for this machine (checksum-verified)
#   or compile it yourself (needs cmake and a C++17 compiler):
#   cmake -S backend/infra_cpp -B backend/infra_cpp/build -DCMAKE_BUILD_TYPE=Release && cmake --build backend/infra_cpp/build -j

python -m backend.tools.setup_env               # writes the engine secret to .env, prints an admin key
set -a; source .env; set +a
./backend/infra_cpp/build/memory_service &      # vector engine
python server.py                                # API on 127.0.0.1:8000
```

Then create a key (`python -m backend.tools.keys create --user alice`) and use the
[Python SDK](sdk/python) or [TypeScript SDK](sdk/typescript).
Integrations: [Open WebUI](integrations/open-webui/README.md) (memory for every chat, one filter, no code),
[LangChain and LangGraph](integrations/langchain/README.md) (`RecallicMiddleware`, retriever, tools),
[Google ADK](integrations/google-adk/README.md) (`RecallicMemoryService`),
[Haystack](integrations/haystack/README.md) (`RecallicMemoryStore`),
[LlamaIndex](integrations/llama-index/README.md) (`RecallicMemoryBlock`) and the
[Vercel AI SDK](integrations/vercel-ai/README.md) (`recallicMemory()` middleware). Full walkthrough:
[`docs/quickstart.md`](docs/quickstart.md). Endpoints: [`docs/api_reference.md`](docs/api_reference.md).
To try every endpoint from the browser, open **http://localhost:8000/docs**, click **Authorize** and
paste your key (no SDK needed).
All settings live in [`config.yaml`](config.yaml). Secrets come only from the environment.

### Packages

| For | Install | Registry |
|---|---|---|
| Python client, `LocalMemory`, MCP server | `pip install recallic` (embedded: `"recallic[local]"`) | [PyPI](https://pypi.org/project/recallic/) |
| The embedded engine (installed by `recallic[local]`) | `pip install recallic-engine` | [PyPI](https://pypi.org/project/recallic-engine/) |
| TypeScript client | `npm install recallic` | [npm](https://www.npmjs.com/package/recallic) |
| LangChain / LangGraph | `pip install langchain-recallic` | [PyPI](https://pypi.org/project/langchain-recallic/) |
| LlamaIndex | `pip install llama-index-memory-recallic` | [PyPI](https://pypi.org/project/llama-index-memory-recallic/) |
| Haystack | `pip install recallic-haystack` | [PyPI](https://pypi.org/project/recallic-haystack/) |
| Google ADK | `pip install recallic-adk` | [PyPI](https://pypi.org/project/recallic-adk/) |
| CrewAI | `pip install crewai-recallic` | [PyPI](https://pypi.org/project/crewai-recallic/) |
| Pydantic AI | `pip install recallic-pydantic-ai` | [PyPI](https://pypi.org/project/recallic-pydantic-ai/) |
| Microsoft Agent Framework | `pip install agent-framework-recallic` | [PyPI](https://pypi.org/project/agent-framework-recallic/) |
| Langflow | `pip install langflow-recallic` | [PyPI](https://pypi.org/project/langflow-recallic/) |
| Vercel AI SDK | `npm install recallic-ai-sdk` | [npm](https://www.npmjs.com/package/recallic-ai-sdk) |
| n8n | Settings → Community nodes → `n8n-nodes-recallic` | [npm](https://www.npmjs.com/package/n8n-nodes-recallic) |
| Dify | Install from the plugin marketplace | [Dify Marketplace](https://marketplace.dify.ai/plugins/recallic/recallic) |
| MCP apps (Claude, Cursor, ...) | Server name `com.recallic/recallic` (command `recallic-mcp`, from `pip install recallic`) | [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=com.recallic/recallic) |

Open WebUI, Flowise, LibreChat and Hermes Agent are set up from their folders in [`integrations/`](integrations).

## Security model

* API keys are random tokens stored only as SHA-256 hashes, with roles: `user` (acts as itself),
  `service` (may act for its end users), `admin` (maintenance endpoints).
* Each user has a separate vector index, and a key only reaches its own user's memories.
  `private` memories are scoped to the agent that wrote them (enforced in SQL), but the
  `agent_id` is named by the caller: this separates a user's cooperating agents, it is not
  access control between agents that don't trust each other.
* Limits against abuse (`api` in `config.yaml`): request size (1 MB; 10 MB for imports),
  metadata size, memories per import (one import per user at a time), and per-user writes
  and recalls per second (a deep recall counts as 4). User and agent ids are at most 128
  printable characters.
* Deleting a memory removes its vector, long-term copy and timeline entry. Clearing a user
  removes their data from every store.
* The engine binds to localhost and refuses to start without `RECALLIC_INTERNAL_KEY`.

## Development

```bash
pip install -r requirements-dev.txt
RECALLIC_ENGINE_BIN=backend/infra_cpp/build/memory_service python -m pytest tests
ctest --test-dir backend/infra_cpp/build --output-on-failure   # includes a ThreadSanitizer run
python eval/run_eval.py --split dev -v
```

CI (`.github/workflows/backend.yml`) builds the engine on Linux (AVX2) and macOS (NEON), runs
the C++ tests under ThreadSanitizer, the API/integration tests against the real engine binary,
and an eval regression gate.

`examples/multi_agent_handover.py` is the multi-agent demo (the agents use an LLM;
Recallic does not).

## License

- **Recallic (server, engine, everything in this repository except the SDKs and integrations):**
  [Functional Source License 1.1, ALv2 Future License](LICENSE) (FSL-1.1-ALv2).
  - **What you may do:** use, modify and self-host it for anything, including inside your own commercial
    products.
  - **What you may not do:** offer it, or a substantially similar product built from it, as a competing
    commercial product or service.
  - **Each version becomes Apache 2.0** two years after release.
- **Client SDKs** ([`sdk/python`](sdk/python), [`sdk/typescript`](sdk/typescript)), published as `recallic` on PyPI and
  npm: [Apache 2.0](sdk/python/LICENSE).
- **Integrations** ([`integrations/`](integrations): LangChain, LlamaIndex, Haystack, Google ADK, Vercel AI SDK, Open WebUI,
  Microsoft Agent Framework, Pydantic AI, CrewAI, Langflow, Dify, Flowise, LibreChat, Hermes Agent): [Apache 2.0](integrations/langchain/LICENSE),
  each folder with its own LICENSE file. The n8n node ([`integrations/n8n`](integrations/n8n)) is MIT, as n8n requires
  for community nodes.
- **Earlier releases:** versions up to commit `e5fddcd0` (2026-11-24) were released under Apache 2.0 and stay available
  under it.

"Recallic" and its logo are trademarks of Ayishik Das; see [NOTICE](NOTICE).

*Formerly Recallix: same project, new name. Old setting names (`RECALLIX_*`), export files and the `recallix-mcp`
command keep working.*
