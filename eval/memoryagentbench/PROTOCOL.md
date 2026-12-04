# MemoryAgentBench FactConsolidation: protocol (written 2026-12-04, before any run)

**Benchmark:** MemoryAgentBench (Hu et al., arXiv 2507.05257). Data: `ai-hyz/MemoryAgentBench` on Hugging Face,
`Conflict_Resolution` split. Code: github.com/HUST-AI-HYZ/MemoryAgentBench, commit `538026089d1a8a8eff05121d0db89b388f360eba`
(MIT). FactConsolidation: a numbered list of facts in which later facts (larger serial number) override earlier ones;
100 questions per set; single-hop (`factconsolidation_sh_*`) and multi-hop (`factconsolidation_mh_*`).

**Sets:** the paper's main-table sets, `factconsolidation_sh_262k` and `factconsolidation_mh_262k` (200 questions).
The 6k, 32k and 64k sets are not run.

**Why:** a public benchmark of the thing Recallic claims (facts that change). Published rows to compare with (paper,
gpt-4o-mini backbone, 262k, accuracy %, single-hop / multi-hop): Mem0 18 / 2, Zep 7 / 3, MemGPT 28 / 3, Cognee 28 / 3,
BM25 48 / 3, HippoRAG-v2 54 / 5, gpt-4o-mini reading the full context 45 / 5. Those were run by the paper's authors;
Recallic is run by us. The comparison is therefore same-protocol, not same-run.

**Recallic is not tuned on this benchmark.** Default config.yaml as of 2026-12-04 (repo commit at run time), embedded
engine (repo `backend`), no code or config change for it. Each arm runs once; results are published whichever way they
fall.

## Setup copied from the benchmark (agent.py `_handle_bm25_rag`, utils/templates.py, configs)

- Answer model **gpt-4o-mini**, **temperature 0.7**, **max_tokens 10** (`generation_max_length`), as every
  gpt-4o-mini config in the repo.
- System message and the `rag_agent` FactConsolidation query template, verbatim. The retrieval query is the text after
  "Now Answer the Question:", as `_extract_retrieval_query`.
- Prompt = `"\n".join(f"Memory {i+1}:\n{text}\n")` over the retrieved memories, then `"\n"`, then the query template;
  as the BM25 agent.
- **Top 10** retrieved (`retrieve_num: 10`, as BM25, Zep, Cognee, HippoRAG-v2 and the embedding baselines).
- Score: substring exact match after the benchmark's `normalize_answer` (lower case, no punctuation, no articles),
  maximum over the gold answers; accuracy = mean x 100.

## Arms (all three run; none is chosen after seeing results)

1. **chunk4096 (primary: the main-table input).** Context split with the benchmark's `chunk_text_into_sentences`
   (tiktoken gpt-4o-mini, NLTK sentences) at 4096 tokens, the dataset config's `chunk_size` that the main-table RAG
   and memory agents used. Each chunk stored as one Recallic memory, in order, timestamps one minute apart.
2. **chunk512.** The same at 512 tokens, the benchmark's own chunk-size ablation setting.
3. **one fact per message.** Each line of the fact list (serial number kept, e.g. "449. The capital of Romania is
   Rajanpur.") stored as its own memory, in order. Not a benchmark setting: it is how an app would hand Recallic
   facts it learned one at a time. Reported as a separate row, never as the main-table comparison.

Recall: `retrieve(user, query, limit=10, keep_on_decline=True)`; the memories' text as stored (no dates added), in
Recallic's rank order. Recallic's own extractive answer is recorded but not used for the score (the benchmark's
answer is the LLM's).

**Free diagnostic (no LLM), single-hop only:** whether any retrieved memory contains the gold answer string.

**Budget:** budget.py ledger, cap $3 (estimate: chunk4096 ~8M input tokens, about $1.2; the others well under $0.2).
OpenAI is used only for these public benchmark questions and memories (no project information).
