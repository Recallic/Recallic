# Recallic vs Mem0 on LoCoMo: protocol

Written 2026-11-23, before any run. Not edited after results exist (changes would be appended with a reason).

## Question
On the same conversations and questions, how do Recallic and Mem0 compare on:

- answer accuracy;
- declining questions that have no answer;
- cost to store;
- speed?

## Data
- **Conversations:** LoCoMo (locomo10.json), the held-out **test** split, conversations 5-9 (conv-44, -47, -48, -49, -50):
  3,122 messages and 987 questions. Of the questions, 763 are answerable (categories 1-4) and 224 are adversarial
  (category 5, no answer in the conversation).
- **Who has seen it:** Recallic was never tuned on this split. Mem0 is used as shipped.
- **Input text:** every message is given to both systems as the same text, `[session date] Speaker: message`
  (plus any image caption), as eval/benchmarks/locomo.py builds it. Both therefore see the dates in the text.
  - This avoids a known pitfall: Mem0 otherwise stamps memories with today's date (mem0 issue #3944).

## Systems
- **Recallic:** as shipped (config.yaml, 2026-11-23): local embeddings BAAI/bge-small-en-v1.5, answer check on,
  no LLM. One user per conversation. Recall `limit=10`.
- **Mem0:** open source `mem0ai` 2.2.1, `Memory.from_config` with library defaults except:
  - LLM `gpt-4o-mini`. The library default is `gpt-5-mini`. gpt-4o-mini is what Mem0's own benchmark
    harness (github.com/mem0ai/memory-benchmarks) runs its open-source server with, and it fits the budget.
  - Embedder `text-embedding-3-small` (the library default).
  - Local Qdrant and history database in a scratch folder.
  - Telemetry off.
  - Each message is added as one user message (`m.add([{"role": "user", "content": text}], user_id=conv)`),
    with inference left on (the default). Search uses `limit=10`.

## Answering and judging (identical for both systems)
- **Answer model:** `gpt-4o-mini`, temperature 0, with this prompt:
  - system: "You answer questions about a user's conversations using only the memories provided. If the memories
    do not contain the answer, reply exactly: I don't know. Otherwise answer in a short phrase."
  - user: "Memories:\n- <memory 1>\n- ...\n\nQuestion: <question>\nAnswer:"
  - A system that returns no memories (Recallic ABSTAINED / NO_MATCH) gets the answer "I don't know" with no call.
- **Answerable questions (categories 1-4):**
  - Judge `gpt-4o-mini`, temperature 0: "Question, gold answer, generated answer. Is the generated answer
    correct, i.e. it states the same fact as the gold answer (dates and numbers may be written differently)?
    Reply CORRECT or WRONG."
  - "I don't know" counts as WRONG with no call.
- **Adversarial questions (category 5):** correct means the answer is "I don't know" (case-insensitive prefix
  "i don't know" or "i do not know"). No judge call.

## Measured
- **Accuracy:** overall, per category, answerable only, and adversarial declined.
- **Cost to store:** LLM calls, tokens and dollars. Recallic: 0 LLM calls.
- **Speed:** median and p95 milliseconds to store one message and to recall one question. Wall-clock includes
  network for Mem0; Recallic runs on an Apple M4.
- **Answer and judge cost:** reported separately; this is the same for both systems by design.

## Budget
- **Hard cap:** $3 of OpenAI spend, enforced in code. Every OpenAI call (Mem0's internal ones included) is counted
  from the API's own token usage at published prices plus 10%. All calls stop at an estimated $2.85.
- **Scope:** fixed before the main run by a calibration on the first 40 messages of conv-44 (the cost per message
  for Mem0).
  - The run covers the largest number of test conversations, taken in the order above, whose projected cost
    (storage plus answering plus judging, for both systems) is at most $2.60.
  - Both systems are evaluated on exactly that scope.
  - If the cap still trips, results so far are reported as partial.

## Integrity
- Each system is run once.
- No prompt, threshold or setting is changed after seeing results.
- Results are published whichever way they fall, including categories where Mem0 is better.

## Amendment 1 (2026-11-24, before any run)

Corrections from reading mem0ai 2.2.1's source, plus one Recallic change measured on dev data only:

- **Dates for Mem0:** Mem0's open-source `add()` rejects `timestamp` ("Platform-only temporal parameter. Not
  supported in OSS"). Mem0 therefore gets each message's date only inside the text (`[session date] Speaker:
  message`), the same text Recallic gets.
- **Dates for Recallic:** Recallic also receives each message's session time as its `timestamp`, which its API
  accepts, plus one second per turn to keep order.
  - Recallic has resolved relative dates since 2026-11-24 (`memory.resolve_dates`, on by default).
  - Measured on LoCoMo **dev** only (eval/results/date_resolution/).
  - The answer passed to the answer model is each memory's `content_resolved` when present, else `content`:
    what Recallic returns to any caller.
- **Mem0 search:** `m.search(question, filters={"user_id": conv}, top_k=10)`, which is the 2.2.1 signature
  (`limit` is not a parameter). The default threshold of 0.1 is kept.

## Amendment 2: calibration and scope (2026-11-24, before the main run)

- **Calibration** (conv-44, first 40 messages, Mem0 storing): $0.057, 111 OpenAI calls, ~8,400 input tokens per
  message, median 2.2 s per `add()`, 0 errors. Mem0's prompts grow with the number of stored memories, so later
  messages cost more.
- **Scope** under the $2.60 projection rule: the first **2** test conversations (conv-44, conv-47), with 1,364 messages
  and 348 questions (273 answerable, 75 adversarial). The owner kept the $3 cap (not raised).
- **Mem0 install:** `mem0ai[nlp,extras]` (spaCy and fastembed: local, no API cost). Without them Mem0 warns that its
  BM25 keyword search and lemmatisation are disabled, which would handicap it.
- **The calibration's $0.057 counts toward the cap.** The main run stores into fresh storage.

## Amendment 3: aborted first start (2026-11-24)
- **What happened:** the first main-run start was stopped after about 2 minutes, with no results looked at. The
  Recallic side's offline setting (`HF_HUB_OFFLINE=1`) had leaked into the Mem0 processes, so Mem0 could not load its
  BM25 keyword-search model and would have run handicapped.
- **Cost:** about $0.07 was spent and counts toward the cap.
- **Fix:** the restart uses fresh storage, with the offline setting applied to the Recallic process only. Mem0 was
  verified to load BM25 first.

## Amendment 4: cost overrun on conv-47 (2026-11-24, during storage, before any answers)
- **Cost per message:** Mem0 cost more than the calibration showed (about $0.0019 and rising, against $0.0014),
  because its prompts grow with stored memories. Storing both conversations would have reached the $2.85 stop
  with nothing left for answering.
- **conv-47:** stopped after 80 of 689 messages. Its storage is saved and can be resumed.
- **Judging scope:** only conversations both systems fully completed are judged, so Recallic is never scored on
  questions Mem0 did not get.

## Amendment 5: conv-47 with the current Recallic and deep recall (2026-11-24, before any conv-47 answers)
- **Why:** conv-44 was inspected question by question while designing the 2026-11-24 retrieval fixes, so it is
  development data now. conv-47 was never inspected; it is the held-out comparison.
- **Recallic:** the version shipped on 2026-11-24 evening (second pass, non-statement filter, resolved dates),
  default settings (`keep_on_decline` off). A second Recallic system, `recallix_deep`, recalls every question with
  `deep=True`. Each variant stores its own fresh copy of the conversation (a recall reinforces what it returns).
- **Mem0:** unchanged setup, resumed from its saved conv-47 storage (80 of 689 messages).
- **Answering and judging:** unchanged (gpt-4o-mini, same prompts, same rules for all three systems; a decline
  answers "I don't know").
- **Budget:** unchanged cap and ledger; Mem0's storage runs first, and answering starts only if the remaining
  budget covers it.

## Amendment 6: Recallic re-run on conv-47 (2026-11-30)

Recallic had changed since 2026-11-24 (a case-augmented reader for cautious mode, the attribution rule, the
relative/pet question fix, the off-by-default update classifier). Mem0 had not: mem0ai 2.2.1 was still its latest
release.

- **Recallic:** re-run on conv-47 as shipped on 2026-11-30 (default balanced mode, and deep recall), fresh storage,
  same runner (run_recallix.py). Output: eval/results/mem0_comparison/conv-47-recallic-2026-11-30/.
- **Mem0:** not re-run. Its 2026-11-24 searches, answers and grades were copied into the new folder and reused
  unchanged; the answer and judge model and prompts are the same, so its scores are identical by construction.
- **Answering and judging:** unchanged; only Recallic's answers were written and graded (OpenAI spend $0.03, own ledger
  in that folder).
- The 2026-11-24 Recallic run stays in conv-47/ and is reported in summary.json as recallix_as_of_2026_11_24.
- **Modes (same day):** Recallic also re-run in cautious and helpful mode (recall.mode, each on fresh storage),
  answered and judged the same way (recallix_cautious.json, recallix_helpful.json). Total spend for amendment 6:
  $0.06. Reported alongside, not replacing, the default (balanced) headline.

## Amendment 7: Recallic re-run on conv-47 with re-rank first (2026-12-01, before any answers)

Candidate default change: `recall.rerank.first` (every recall re-ranks its top 50 candidates with the cross-encoder
before the answer check reads them; eval/results/ranking). The owner asked for the published benchmarks to be re-run
before the default changes. Mem0 has not changed (mem0ai 2.2.1).

- **Recallic:** re-run on conv-47 with the 2026-12-01 code and config plus `recall.rerank.first: true`, in balanced
  (the candidate default), deep recall, cautious, cautious_lite (new mode) and helpful, each on fresh storage, same
  runner (run_recallix.py). Output: eval/results/mem0_comparison/conv-47-recallic-2026-12-01/.
- **Mem0:** not re-run; its 2026-11-24 searches, answers and grades are copied in unchanged (only Mem0's entries of
  answers.json), as in amendment 6.
- **Answering and judging:** unchanged (gpt-4o-mini, temperature 0, same prompts); own spend ledger in that folder.
- The website keeps the 2026-11-30 figures unless the default is changed; this run is reported in full either way.
- **Same evening:** the default became `recall.rerank.first: chat` (re-rank first only when the top candidates are
  mostly messages between named people). Every LoCoMo memory has a named speaker, so on conv-47 this is the same as
  `true`: Recallic was run again under the new default in all five settings and its recalled memories and statuses
  were identical on all 190 questions in every setting. Those files (with their timings) replace the `true` ones;
  the answers and grades already written apply unchanged (no new OpenAI calls).

## Amendment 8: Recallic re-run on conv-47 with re-rank depth 100 (2026-12-02)

Default change approved by the owner after a held-out LoCoMo test run (eval/results/ranking/README.md):
`recall.rerank.candidates` 50 -> 100 (the cross-encoder re-reads the top 100 instead of the top 50, both for
re-rank first and deep recall). Mem0 has not changed (mem0ai 2.2.1).

- **Recallic:** re-run on conv-47 with the 2026-12-02 config in balanced, deep recall, cautious, cautious_lite and
  helpful, each on fresh storage, same runner. Output: eval/results/mem0_comparison/conv-47-recallic-2026-12-02/.
- **Mem0:** not re-run; its 2026-11-24 entries of answers.json are copied in unchanged, as in amendments 6 and 7.
- **Answers reused only where nothing changed:** a Recallic answer and grade from the 2026-12-01 run is copied in only
  when that setting recalled exactly the same memories with the same status for that question (517 of 950); the
  other 433 were answered and graded afresh (gpt-4o-mini, temperature 0, same prompts; own spend ledger, $0.04).

## Amendment 9: facts that change over time, Recallic vs Mem0 vs Zep's Graphiti (2026-12-03, before any run)

A second comparison on different data, asked for by the owner after the as-of feature (eval/results/as_of).

- **Data:** the two held-out as-of sets, `eval/data/fresh/as_of/scenarios.jsonl` (30 scenarios, 35 questions) and
  `scenarios2.jsonl` (42 scenarios, 60 questions): 154 dated first-person messages about jobs, homes, managers, gyms
  and the like that change over time, written by separate agents that never saw Recallic's rules. Questions ask about
  now, a past time ("in 2024", "before X", "used to"), facts that did not change, things never said (correct answer:
  "I don't know") and other people. **Who has seen it:** Recallic was run on both sets twice (3 Dec, first and final
  as-of version) and its rules were not tuned on them; Mem0 and Graphiti never.
- **Systems** (each scenario is its own user, fresh storage):
  - **Recallic:** as shipped in the working tree on 3 Dec evening (config.yaml: as-of and change verbs on), balanced
    mode, `recall(limit=10)`. Each message is stored with its date as `timestamp`.
  - **Mem0:** mem0ai 2.2.1 with the amendment 1-2 setup (gpt-4o-mini, text-embedding-3-small, local Qdrant, nlp
    extras, inference on). OSS Mem0 has no timestamp parameter, so each message is added as `[YYYY-MM-DD] message`.
    `search(top_k=10)`.
  - **Zep's open-source engine, Graphiti:** graphiti-core 0.32.1 on Neo4j 5.26 (local Docker), LLM and small model
    gpt-4o-mini, embedder text-embedding-3-small, otherwise library defaults. Each message is one
    `add_episode(source=message, episode_body="User: <message>", reference_time=<date>)`. `search(num_results=10)`
    (the default hybrid search). This is Graphiti, not the Zep Cloud service.
- **What the answer model sees:** each system's top 10 results with the dates the system itself returns: Recallic
  `[YYYY-MM-DD] content` (its stored timestamp); Mem0 the memory text (dates only where Mem0 kept them in the text);
  Graphiti `fact (valid from <valid_at> to <invalid_at or "present">)`, the format Zep documents for its context.
- **Answering:** unchanged: gpt-4o-mini, temperature 0, the protocol's answer prompt; no results -> "I don't know"
  with no call.
- **Scoring:** no LLM judge. The sets' own rules decide (eval/as_of_eval.py `score`): correct = contains an expected
  value and no forbidden one (for questions with nothing on record, "I don't know" is correct); wrong = contains a
  forbidden value (the outdated or later fact, someone else's) or answers when nothing is on record; declined = "I
  don't know" when an answer exists; other = neither. Every wrong row is listed in the results.
  Recallic alone (its own extractive answer, no LLM) is reported too.
- **Budget:** the $3 cap and ledger (budget.py), extended to price async calls and the Responses API, which Graphiti
  uses. Graphiti's cost is measured on the first scenario before the rest runs.
- Each system is run once; results are published whichever way they fall.

## Amendment 10: Recallic combo on a fresh held-out set (2026-12-03, before any run on that set)

After amendment 9, the owner asked for a combination that keeps Recallic alone's correct answers and Recallic + the
AI's few wrong ones. Designed on development data only (`eval/data/dev/as_of/scenarios.jsonl` and a second dev set
written by a separate agent, `scenarios_dev2.jsonl`, 116 questions; eval/results/as_of/combo_dev/):

- **Recallic combo:** the AI's answer (amendment 9 setup, unchanged); when the AI says "I don't know", Recallic's own
  checked answer is used if its reader's confidence (`answer.margin`) is at least **0** (fixed on dev: 87 correct /
  2 wrong / 24 declined of 116, against 60/1/54 for Recallic + the AI and 84/9/19 for Recallic alone). Recallic's own
  answer is part of every recall result, so this needs no extra LLM call.
- Tried and rejected on dev: giving the AI Recallic's answer as a hint (no change: the AI still declined).
- The rule was also applied once, without changes, to the amendment 9 answers (eval/results/mem0_comparison/
  asof-2026-12-03; no cut-off: 81 correct / 9 wrong / 5 declined of 95); those sets have now been used four times
  for Recallic and are no longer a clean test.
- **Fresh test:** `eval/data/fresh/as_of/scenarios3.jsonl` (60 scenarios, 68 questions), written by a separate agent
  that saw no code or other data, not looked at before this run. All three systems (amendment 9 setup, same versions,
  fresh storage) plus Recallic alone and the combo, scored by the same rules. Each run once; published either way.

## Amendment 11: Recallic for an AI: memories on a decline, and a validity line (2026-12-03, before any run on set 4)

Development data only (the two dev sets, 116 questions; eval/results/as_of/combo_dev/). On amendment 10's fresh set
Recallic + the AI lost mostly on "now" and "unchanged" questions. On dev, two causes: (1) when Recallic's own check
declines, the AI got no memories at all; (2) shown "[2022-04-03] I live in Mysuru", the AI will not assume the fact
still holds later. Fixes, fixed before the test:

- **Memories even on a decline:** recall with `keep_on_decline=true` (an existing option); the AI sees the memories,
  Recallic's own answer is still withheld when it declines.
- **Validity line:** Recallic's context starts with "(Each memory is dated. A fact stays true until a later memory
  changes it.)".
- Combo rule unchanged (amendment 10: the AI's answer; on "I don't know", Recallic's own answer at margin >= 0).
- Dev, correct / wrong / declined of 116: combo 87 / 2 / 24 -> with both 102 / 1 / 11; Recallic + the AI 60 / 1 / 54
  -> 83 / 1 / 31; nothing-on-record questions still 16 / 16 declined.
- **Test:** a new fresh set, `eval/data/fresh/as_of/scenarios4.jsonl`, written by a separate agent that saw no code or
  data, not looked at before the run. All three systems with amendment 9's setup and each system's own context
  format (primary result), and, as a check that the validity line is not just a better prompt, Mem0 and Graphiti
  answered again with the same line added. Run once; published either way.

## Amendment 12: "where" questions about work, and location facts that answer them (2026-12-06, before any run on set 5)

Found while dogfooding (not on any test set): with "I worked at Infosys for three years." (old), "I moved to Pune
yesterday" and "I joined Zoho last week!" stored, Recallic alone answered "Where do I work?" with **Pune**, and
engine 0.1.2 did the same. Two causes, two fixes:

- **Question analysis** (`features/query.py`): "where" added the whole location relation group to every question, so
  "Where do I work?" asked for an employer *or* a location. With a job word in the question ("work", "job",
  "company", "employer"...) "where" no longer adds location; alone ("Where do I live?", "Where is my phone?",
  "Where did I spend the holiday?") it still does. Always on.
- **Answer check** (`recall.answer_check.relation_conflict`, on): a memory whose facts are a location (lives, moved,
  city) and conflict with the asked relation does not count as answering while another candidate has the asked
  relation ("Where am I working now?" no longer falls through to "I moved to Pune" when the reader is unsure of the
  Zoho memory; it declines). First built for any relation; on dev it declined "Where do I work?" with "I'm a product
  designer at Grab" (read as a role, next to a husband's job wrongly read as the user's), so it was narrowed to
  location facts before this amendment.

Development data only (Recallic alone, no LLM; before = commit 4d4ba75e, after = commit 0b50a29a):

| Set | before (correct / wrong / declined) | after |
|---|---|---|
| As-of dev + fresh sets 1-4 (all development data now), 350 questions | 259 / 34 / 52 | 259 / 34 / 52 (no question changed) |
| LoCoMo dev (conversations 1-5), 999 questions: served recall@10, answerable wrongly declined, traps declined | 0.784, 33 / 762, 69 / 237 | identical (no question changed) |

- **Test:** `eval/data/fresh/as_of/scenarios5.jsonl` (60 scenarios, 87 questions; SHA-256 in eval/data/fresh/README.md),
  written by a separate agent that could not open the repository, asked for at least 20 scenarios that mix two or
  more kinds of changing fact. Not read before this run. Recallic alone (its own answer), before and after, scored by
  eval/as_of_eval.py; each run once; published either way.
- **Decision rule, fixed now:** the fix stays on by default if it adds **no wrong answer** on set 5 (wrong after <=
  wrong before). If it adds any, `relation_conflict` ships off and the question-analysis change is reviewed. Correct
  and declined counts are reported whichever way they fall.
- **Result on set 5 (run once, 6 Dec 11:54):** before 58 correct / 15 wrong / 10 declined / 4 other of 87; after 57 /
  15 / 11 / 4. No wrong answer added, so by the rule above the fix stays on, but it gained nothing on this set and lost
  one: "Which company am I at?" (cur_bank_and_salary) went from Razorpay to a decline, because "Moved to Razorpay. CTC
  34 LPA." is read as a location fact and the guard blocked it next to "joined Flipkart". Files:
  eval/results/as_of/where_relation/. Set 5 is development data from now on; the follow-up is amendment 13.

## Amendment 13: the location guard only for "where" questions (2026-12-06, before any run on set 6)

Set 5 (now development data) showed the guard of amendment 12 blocking "Moved to Razorpay." (a job change read as a
location fact) for "Which company am I at?". The guard is for the ambiguity of "where", so it now applies only when the
question contains "where"; everything else in amendment 12 is unchanged.

Development data only (Recallic alone, no LLM; before = commit 4d4ba75e):

| Set | before (correct / wrong / declined) | after |
|---|---|---|
| As-of dev + fresh sets 1-5, 437 questions | 317 / 49 / 62 | 317 / 49 / 62 (no question changed) |
| LoCoMo dev, 999 questions | served recall@10 0.784, 33 / 762 wrongly declined, 69 / 237 traps declined | identical (no question changed) |

- **Test:** `eval/data/fresh/as_of/scenarios6.jsonl` (60 scenarios, 90 questions; SHA-256 in eval/data/fresh/README.md),
  written by a separate agent that could not open the repository; asked for at least 25 scenarios mixing kinds of
  changing fact, many "where" questions about different things and varied verbs for job and home changes. Not read
  before this run. Recallic alone, before (4d4ba75e) and after (this amendment), each run once; published either way.
- **Decision rule, fixed now:** the change stays on by default if it adds no wrong answer on set 6 and loses no correct
  answer. If it adds a wrong answer, `relation_conflict` ships off. If it only loses correct answers (more declines,
  no new wrong ones), it stays on and the losses are listed.
- **Result on set 6 (run once, 6 Dec 12:06):** before 52 correct / 6 wrong / 25 declined / 7 other of 90; after
  identical, no question changed. By the rule above the change stays on. Summary of amendments 12-13: the dogfooding
  case is fixed ("Where do I work?" -> Zoho; "Where am I working now?" declines instead of "Pune"), and across 1,526
  development and fresh questions no answer got worse; no gain was measured outside the case itself, because none of
  these sets triggers it. Files: eval/results/as_of/where_relation/.

## Amendment 14: past-time questions answered with no answer (2026-12-06, before any run on set 7)

Found while dogfooding: "Where did I work in 2024?" with "I worked at Infosys for three years." (said in 2025) stored
returned status CONSISTENT with no top-level answer. Three changes (`recall.as_of.durations`,
`recall.as_of.decline_without_answer`, and the outdated-memory rule in `RecallEngine._best_answer`):
a duration or "ago" said later ("for three years", "two years ago") counts from when the fact began; an update
outdates the value it replaces only from the time the update was said; and when every answer the reader found was
said after the time asked about, the recall declines (ABSTAINED, with that reason) instead of answering with no answer.

Development data only (Recallic alone, no LLM; before = commit ac6caf66):

| Set | before (correct / wrong / declined / other) | after |
|---|---|---|
| As-of dev + fresh sets 1-6, 527 questions | 369 / 55 / 87 / 16 | 376 / 55 / 79 / 17 (7 declines now correct; 1 decline now "Gangnam" for expected "Seoul") |
| LoCoMo dev, 999 questions | served recall@10 0.784, 33 / 760 wrongly declined, 69 / 237 traps declined | identical |

- **Test:** `eval/data/fresh/as_of/scenarios7.jsonl` (60 scenarios, 84 questions; SHA-256 in eval/data/fresh/README.md),
  written by a separate agent that could not open the repository; asked for at least 10 as-of scenarios where a later
  update replaces the value after the time asked about, at least 6 where the past value is only given as a duration or
  "ago", and at least 4 where nothing was said before the time asked about. Not read before this run. Recallic alone,
  before (ac6caf66) and after (this amendment), each run once; published either way.
- **Decision rule, fixed now:** the changes stay on by default if they add no wrong answer on set 7. If they add wrong
  answers, the change(s) responsible ship off. Lost correct answers (more declines, no new wrong ones) are listed and
  the changes stay on.
- **Result on set 7 (run once, 6 Dec):** before 51 correct / 7 wrong / 26 declined of 84; after (all three changes)
  58 / 8 / 18: 7 declines became correct, and 1 became wrong ("Which city did I live in during 2024?" -> "Lisbon"
  for "can't believe we moved to Porto 3 years ago already. lived in Lisbon basically my whole life before that": the
  duration rule made the memory count from 2023, and the reader took the wrong city from it). By the rule above the
  change responsible ships off: `recall.as_of.durations: false`. Measured afterwards with it off (development
  measurement; set 7 had had its run): set 7 55 / 7 / 22 (+4 correct, no new wrong answer, vs before), development
  527 questions unchanged at 376 / 55 / 79 / 17. The other two changes stay on. The dogfooding case itself
  ("worked at Infosys for three years") now declines with a reason instead of answering with no answer; answering it
  needs the duration rule plus a reader that picks the right value. Files: eval/results/as_of/past_answer/.
