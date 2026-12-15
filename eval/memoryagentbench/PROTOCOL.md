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

## Amendment 1: "same statement, new value" (2026-12-04, written before its 262k run)

After the first run (eval/results/memoryagentbench/factconsolidation-2026-12-04), its one-fact arm had the right value
in the top 10 for 100 / 100 single-hop questions, and gpt-4o-mini still picked an older value in 45 of 49 misses.
New, general rule (backend/brain/features/supersede.py, `recall.supersede`, off by default): among the top 50
candidates, a memory that a later memory restates word for word except for a short value at the end is dropped, if the
shared start contains a form of "to be" and neither adds to the other ("also", "and", ...). No relation vocabulary.

- **Built on dev only:** the 6k, 32k and 64k sets (questions disjoint from 262k except one in 32k and one in 64k; the
  facts come from the same pool). Single-hop, one fact per message, gpt-4o-mini: 52 / 64 / 60 -> 93 / 86 / 95;
  multi-hop 18 / 13 / 11 -> 33 / 16 / 14. Six 262k misses were seen in the first run's diagnosis (e.g. AppleWorks).
- **Safety check:** run over every pair of messages in LoCoMo (10 conversations) and the as_of and updates dev sets
  (1,789,894 pairs): it fired 0 times, so recall on that data is unchanged.
- **Second 262k run:** one-fact arm only, rule on, everything else as the first run; run once and published either way.
  Labelled as a second run made after the first results were seen, not a clean held-out test. The chunk arms are not
  re-run: a chunk holds ~25 (512) or ~200 (4096) facts and never restates another chunk, so the rule cannot fire there.

## Amendment 2: clean test on a fresh set (2026-12-04, written before the set exists)

`recall.supersede` turned on by default (owner's decision, after amendment 1). Clean test of it:

- **Data:** `eval/data/fresh/memoryagentbench/set1.json`, written by a separate agent that is told the benchmark's
  format (a numbered fact list in which later facts override earlier ones; single- and multi-hop questions; gold =
  the newest value) and nothing about Recallic's code, the rule, or our results, and that may not read them. Not looked
  at by us before the run beyond counting facts and questions.
- **Run:** one fact per message, exactly as the first run's one-fact arm (gpt-4o-mini, temperature 0.7, max 10
  tokens, the benchmark's prompt and substring scoring, top 10), twice: rule on (the default) and rule off. Both run
  once; published whichever way they fall. Recallic's own answer (no LLM) recorded for both.

## Amendment 3: looser guards, tested on fresh set 2 (2026-12-04, written before set 2 exists)

Amendment 2's fresh set 1 is now development data (its misses were diagnosed). The rule's guards are loosened on dev
only (MemoryAgentBench 6k/32k/64k and fresh set 1), re-checked for false merges on every message pair of LoCoMo and
the as_of and updates dev sets, then tested once on `eval/data/fresh/memoryagentbench/set2.json`, written by another
separate agent under the same instructions as set 1 (and not allowed to read set 1). Run exactly as amendment 2 (one
fact per message, gpt-4o-mini, the benchmark's prompt and scoring), three ways: old rule, new rule, rule off.
Published whichever way it falls; the default becomes the new rule only if it adds no false merges on the safety data.

## Amendment 4: value guard, tested on fresh set 3 (2026-12-04, written before set 3 exists)

Fresh set 2 is now development data (its 7 false merges were diagnosed: the differing part held the relation as well as
the value). New guard, built on dev only (MemoryAgentBench 6k/32k/64k, fresh sets 1 and 2): a value may not contain a
lowercase linking word (in / at / of / from / to / by / with / for / as / on / into) unless it sits inside a name
("University of Pisa"). Re-checked on every message pair of LoCoMo and the as_of and updates dev sets, then tested once
on `eval/data/fresh/memoryagentbench/set3.json`, written by another separate agent under the same instructions (not
allowed to read sets 1 and 2), three ways: loose + value guard, loose (amendment 3), rule off. Same run setup as
amendment 2. Published whichever way it falls; the guard becomes the default only if it does not lose on set 3 and adds
no firings on the safety data.

## Correction (2026-12-04, after amendment 4)

The paper (arXiv 2507.05257 v4, section 4.1) runs the RAG agents on this task with 512-token chunks and Mem0, Cognee,
Zep and MIRIX with 4096. Arm 1 was called "the main-table input" from the repo's dataset config (4096); it is the
memory agents' setting, and arm 2 (512) is the RAG agents'. No run changes; both arms were registered before the run.

## Amendment 5: LLM-free bridge hop for multi-hop questions (2026-12-04, written before set 4 exists)

Multi-hop stays low for every system (Recallic 16 % on fresh set 3; the paper's best memory agent 5 %). Cause seen on
dev: the second-hop fact shares almost no words with the question, so the first search never returns it. New step,
built on dev only (MemoryAgentBench 6k/32k/64k and fresh sets 1-3, all now development data): after the first search,
the names the top results add to the question become a second search, whose hits get some of the top-10 places; up to
two rounds. No LLM call. Test once on `eval/data/fresh/memoryagentbench/set4.json`, written by another separate agent
(not allowed to read sets 1-3), weighted to multi-hop. Same run setup as amendment 2, two ways: with and without the
new step (supersede on in both). Published whichever way it falls; it becomes the default only if single-hop does not
drop on set 4 and the LoCoMo safety check (below) shows no loss.

### Amendment 5, dev results (written before the set 4 run)

`recall.multi_hop` (recall_engine._multi_hop) as fixed on dev: names in the top 3 results not in the question ->
second search (name + question), facts whose subject is the name first, skipping facts that restate the first fact's
relation; up to 4 names, 2 hits each, 2 rounds; hits take the last 4 of the top 10 and keep them through the second
pass. Two fixes found on dev and applied to both arms: the second pass's neighbouring messages no longer push the hop's
hits out, and recall.supersede is applied again after the second pass (it could bring back a replaced memory).
Dev, gpt-4o-mini, accuracy %, hop off -> on: multi-hop MAB 6k/32k/64k 36/18/14 -> 58/39/44, fresh set 1 28 -> 62,
set 2 12 -> 36, set 3 10 -> 52; single-hop 98/88/97 -> 98/91/96, 87 -> 85, 77 -> 77, 79 -> 77. Recall median about
85 ms -> 250-320 ms. Set 4 is run with exactly this code.

### Amendment 5, final design and test setup (2026-12-05, before the set 4 run)

LoCoMo safety check (dev, retrieval, no LLM): the hop as in the dev results above, always on, lowered recall@10
(multi-hop 0.476 -> 0.455, temporal 0.896 -> 0.845, single-hop 0.892 -> 0.866), so one rule was added on dev: hop hits
must have the name as their subject (the line starts with it, or with "The <role> of <name>"); chat lines start
"[date] Speaker:", so the hop stays quiet in conversations (`recall.multi_hop.subject_only`). With it, LoCoMo dev is
identical to the hop off in every category and in declines, and the dev gains hold (top-10 proxy, multi-hop:
MAB 51/22/15 -> 71/53/46, sets 1-3 15/4/4 -> 33/24/32 of 50). **Answer model for the set 4 test: Gemini
(gemini-3.5-flash-lite, free tier, temperature 0), not gpt-4o-mini: the owner asked not to use the OpenAI key on
5 Dec.** Both arms use the same model, so the on/off comparison holds; the numbers are not comparable with the
gpt-4o-mini runs. The no-LLM top-10 proxy is reported as well.

## Amendment 6: mark/fold and chained answering, tested on fresh set 5 (2026-12-11, written before set 5 exists)

Fresh set 4 is now development data. Three changes were built and tuned on dev only (fresh sets 1-4, Recallic's own
answer, no LLM; eval/results/mark_fold_2026-12-11 and eval/results/chain_2026-12-11): `recall.supersede.mark_loose`
and `recall.fold_duplicates` (single-hop wrong 89 -> 57 of 350, no new wrong), and `recall.chain` (multi-hop own answer
20/172/58 -> 107/59/84 of 250 correct/wrong/declined, 11 questions newly wrong; the question-depth rule was tuned on
these sets' wording). All three are on by the owner's decision (11 Dec). Single-hop, the updates dev set and LoCoMo dev
are identical with `recall.chain` on.

- **Data:** `eval/data/fresh/memoryagentbench/set5.json`, written by another separate agent under the same instructions
  as sets 1-4 (the benchmark's format; told nothing about Recallic's code, rules or results; not allowed to read them
  or sets 1-4), with question wording of its own. Weighted to multi-hop. Not looked at by us before the run beyond
  counting facts and questions.
- **Run:** one fact per message, top 10, `eval/memoryagentbench/run_recallic.py` (fact arm), embedder bge-small. Two
  arms, each run once: current config (all three on), and the same with `recall.chain` off. Measure: Recallic's own
  answer (no LLM), correct / wrong / declined, correct = a gold answer contained in it (normalised, as
  eval/results/chain_2026-12-11/score.py), per hop count; recall median ms. No LLM-answer arm.
- **Published whichever way it falls**, in eval/results/chain_set5_2026-12-11. `recall.chain` stays on only if, on set 5,
  multi-hop wrong answers fall and single-hop does not drop; otherwise it goes back to off and the result says why.

### Amendment 6, result (2026-12-11, 21:10 IST)

Set 5, own answer, chain off -> on: multi-hop 4/86/30 -> 18/52/50 of 120 (correct/wrong/declined); single-hop
45/9/6 -> 44/9/7 of 60. Multi-hop wrong fell, but single-hop dropped by one, so by the rule above `recall.chain` is off
again. mark_loose and fold_duplicates were on in both arms (not compared here). Details:
eval/results/chain_set5_2026-12-11/README.md.

## Amendment 7: question splitter, tested on fresh set 6 (2026-12-12, written before set 6 exists)

Fresh set 5 is now development data. `recall.split` (recall_engine._split, features/splitter.py; a 33M-parameter span
tagger of our own marks the innermost nested phrase, each step is read from the newest stated facts about the names
in it; no LLM) was built and tuned on dev only (fresh sets 1-5: the training wordings, the step update rule and the
settings; eval/results/splitter_2026-12-12). Dev, own answer correct/wrong/declined: multi-hop sets 1-4
20/172/58 -> 210/26/14 of 250, set 5 4/86/30 -> 93/19/8 of 120; single-hop identical. It is off by default.

- **Frozen before the set exists:** repo commit `9ff86c74` (clean tree apart from this amendment), default
  `recall.split` settings in config.yaml, splitter v3 weights (`splitter.pt` sha256 `f6298c8f2779...ddf7e1c0`).
  No code, model or setting changes between now and the run.
- **Data:** `eval/data/fresh/memoryagentbench/set6.json`, written by another separate agent under the same
  instructions as set 5 (the benchmark's format; told nothing about Recallic's code, rules, the splitter, its training
  data or results; not allowed to read them or sets 1-5), with entities, relations and question wording of its own.
  Weighted to multi-hop (two- and three-hop). Not looked at by us before the run beyond counting facts and questions.
- **Run:** one fact per message, top 10, `eval/memoryagentbench/run_recallic.py` (fact arm), embedder bge-small. Two
  arms, each run once: current config (`recall.split` off), and the same with `RECALLIC_SPLIT=1` and the v3 weights.
  Measure: Recallic's own answer (no LLM), correct / wrong / declined, correct = a gold answer contained in it
  (normalised, as eval/results/chain_set5_2026-12-11/score.py), per hop count; recall median ms. No LLM-answer arm.
- **Published whichever way it falls**, in eval/results/splitter_set6_2026-12-12. The set 6 figures are the only
  splitter numbers that may be quoted publicly. `recall.split` is offered as an opt-in only if, on set 6, no
  single-hop answer gets worse (correct does not drop, wrong does not rise) and multi-hop wrong answers do not rise;
  otherwise it stays unreleased and the result says why. It stays off by default either way.

### Amendment 7, result (2026-12-12, 14:35 IST)

Set 6, own answer, split off -> on: multi-hop 5/88/27 -> 46/42/32 of 120 (correct/wrong/declined); single-hop
51/4/5 -> 47/6/7 of 60. Multi-hop wrong fell, but four single-hop answers got worse (2 wrong, 2 declined: one-step
questions read as two steps), so by the rule above `recall.split` is not offered as an opt-in and stays unreleased.
Details: eval/results/splitter_set6_2026-12-12/README.md. Set 6 is development data from here on.

## Amendment 8: splitter round two, tested on fresh set 7 (2026-12-12, written before set 7 exists)

Fresh set 6 is now development data. Changes since amendment 7, all built on dev only (fresh sets 1-6;
eval/results/splitter_round2_2026-12-12): two engine rules (`recall.split.lead_sentence`: an opening sentence that
only introduces a phrase is dropped once answered and the answer replaces "that <noun>";
`recall.split.whole_question`: a marked phrase that is all a "who / what / which ... is" question asks is one step),
and splitter v5, trained on 105,000 questions (the earlier 60,000 plus questions from relation spec files: set 6's
wordings and 160 relations written by Gemini; 15% of spec relations held out). Dev, own answer
correct/wrong/declined, off -> on: multi-hop sets 1-4 20/172/58 -> 212/25/13 of 250, set 5 4/86/30 -> 93/19/8,
set 6 5/88/27 -> 84/21/15 of 120; single-hop identical on all six sets. Phrase marking on held-out relations: 1,468
of 1,495 exact, 19 of 505 one-step questions wrongly marked.

- **Frozen before the set exists:** repo commit `9e134c95`, default `recall.split` settings, splitter v5 weights
  (`splitter.pt` sha256 `638e8762128c317c...`). No code, model or setting changes between now and the run.
- **Data:** `eval/data/fresh/memoryagentbench/set7.json`, written by another separate agent under the same
  instructions as set 6 (the benchmark's format; told nothing about Recallic's code, rules, the splitter, its training
  data or results; not allowed to read them or sets 1-6), with entities, relations and question wording of its own.
  Same sizes as set 6. Not looked at by us before the run beyond counting facts and questions. Caveat stated in
  advance: the writer is the same kind of model that wrote set 6, so its wording may resemble set 6's, which is now
  in the training data; the result may flatter the splitter for that reason.
- **Run:** as amendment 7: one fact per message, top 10, run_recallic.py fact arm, bge-small; two arms, each once:
  current config (`recall.split` off) and `RECALLIC_SPLIT=1` with the v5 weights. Own answer (no LLM),
  correct / wrong / declined per hop count; recall median ms.
- **Published whichever way it falls**, in eval/results/splitter_set7_2026-12-12. Same rule as amendment 7:
  `recall.split` is offered as an opt-in only if, on set 7, no single-hop answer gets worse (correct does not drop,
  wrong does not rise) and multi-hop wrong answers do not rise; otherwise it stays unreleased. Off by default either
  way.

### Amendment 8, result (2026-12-12, 17:36 IST)

Set 7, own answer, split off -> on: multi-hop 6/101/13 -> 93/18/9 of 120 (correct/wrong/declined); single-hop
52/6/2 -> 52/6/2 of 60, no answer changed. Both conditions hold, so `recall.split` may be offered as an opt-in (still
off by default; not shipped until the model is packaged). The caveat registered above applies: 37 of the 120
multi-hop questions use the two-sentence form that set 6 introduced and that v5 was trained on. Details:
eval/results/splitter_set7_2026-12-12/README.md. Set 7 is development data from here on.

## Amendment 9: splitter v5 on fresh set 8, a different kind of writer (2026-12-15, written before set 8 exists)

Why: set 7 passed amendment 8's rule, but its writer was the same kind of model as set 6's (whose wordings v5 was
trained on), and v5's training data also holds 160 Gemini-written relations. Set 8's question wording comes from a
writer of another kind: an OpenAI GPT model (synthetic data only, through the benchmark-only key).

- **Frozen before the set exists:** repo commit `cd96cfec` (backend and config.yaml unchanged at run time), splitter
  v5 as released (`splitter.RELEASE`, Hugging Face `Recallic/question-splitter` revision `53c89958`), default
  `recall.split` settings. No code, model or setting changes between now and the run.
- **Data:** `eval/data/fresh/memoryagentbench/set8.json`, built by `generate8.py`: set 7's generator machinery
  (entity tables, relations, fact sentences, chain building, distractors, serials, validation) with a new seed, and
  with every question template, single-hop question template, noun-phrase (nesting) template and lead-in sentence
  replaced by ones the GPT model wrote (`gpt_templates8.json`). The model is given only each relation's id, types and
  fact sentence; it is told nothing about Recallic, the splitter, its training data, earlier sets or results.
  Checks on its templates are automatic (placeholders, punctuation, counts); we do not read the templates or the
  questions before the run beyond counts. Same sizes as set 7. Caveats stated in advance: the entities, relations and
  fact sentences are set 7's (set 7 is development data, but v5 was trained before set 7 existed); the way phrases
  are nested and the two-sentence form are set 7's machinery, only the words are new.
- **Run:** as amendment 8 (one fact per message, top 10, run_recallic.py fact arm, bge-small, own answer, no LLM),
  three arms, each once: A current default (`recall.nested_guard` on, split off); B guard off, split off
  (amendment 8's "off" arm); C `RECALLIC_SPLIT=1` with v5 (the guard does not act when split is on).
- **Rules (published whichever way it falls, in eval/results/splitter_set8_2026-12-15):**
  1. Opt-in stands (C vs B, amendment 8's rule): no single-hop answer gets worse (correct does not drop, wrong does
     not rise) and multi-hop wrong answers do not rise. If it fails, the opt-in is withdrawn from the docs.
  2. Default-on (C vs A), per the project's rule that a trade adding wrong answers ships off by default: single-hop
     as in 1, and multi-hop wrong under C not above A. (Expected to fail: the public MemoryAgentBench run already
     shows C adding wrong answers against A; recorded so the result is read against the right baseline.)

### Amendment 9, result (2026-12-15, 12:40 IST)

Set 8 (GPT-4.1 wording), own answer correct/wrong/declined: single-hop A 42/4/14, B 50/4/6, C 47/6/7; multi-hop A
1/14/105, B 3/91/26, C 85/15/20 of 120. Rule 1 (opt-in, C vs B) FAILED: single-hop correct 50 -> 47, wrong 4 -> 6
(four possessive one-step wordings read as nested). Rule 2 (default-on, C vs A) FAILED. Per rule 1 the opt-in is to be
withdrawn from the docs. Details: eval/results/splitter_set8_2026-12-15/README.md. Set 8 is development data from here
on.
