Hi, my fellow developers. I have built Recallic, an agent memory without any big LLM. To be honest, it wasn't my go-to idea from the start; when I built it in March, Recallic was LLM-based, like Mem0 and Zep, because I thought memory storage and recall would need an LLM. However, after further research and with increasing token cost, I thought, why not try something crazy and remove token dependency. That's how modern Recallic was born.

People change jobs, cities, and managers. An agent that remembers them should know that "I joined Zoho last week"
replaces "I work at Infosys", and it should still answer "Where did I work in 2024?" correctly.

The popular memory layers I tested, Mem0 and Zep, handle this the same way: they send each new message to an LLM, which extracts facts and
decides what to update. That costs a call (often several) per message, takes seconds, and when the LLM misreads a
change, the wrong fact is stored without anyone noticing.

Recallic tries the opposite: memory for agents that never calls an LLM, neither to save nor to search. This post
is the test I ran against Mem0 and Zep on exactly this problem (facts that change over time), including the first runs
where Recallic lost and what changed.

## What "no LLM" means here

- **Messages are stored as they were said**, append-only. Nothing is rewritten or summarised, so nothing is lost at
  write time.
- **Facts are derived from them with rules and small local models**, and versioned: a new value for the same thing
  ("I joined Zoho") supersedes the old one instead of sitting next to it as a contradiction. "Since March I've been in
  Lisbon" counts from March, not from the day it was said.
- **Every recalled memory comes back dated**, so "as of" questions ("Where did I live in 2024?", "Who was my manager
  before Arjun?") get the value that held then.
- **A small reader model checks whether anything stored actually answers the question.** If nothing does, recall says so
  instead of handing your model the nearest miss.

Storing a message takes about 10 ms and costs nothing per call. The three models together are about 700 MB and run on a
CPU. With 100,000 memories stored, recall's median was 179 ms (the 0.03 s in the test below is for that set's 178
messages).

![Mem0 and Zep call an LLM on every saved message; Recallic stores the message as said and derives versioned, dated facts with rules and small local models, so an LLM is used only at the end to write the answer.](/blog/agent-memory-architecture.png)

## The test

Each test set is a list of short scenarios, each a few dated messages one person sent to an assistant over months or
years, with 1-3 questions:

```
2022-01-10  Joined Stripe as a support engineer, remote from home
2025-02-03  Left Stripe for Plaid, start date is next week
2025-05-21  kids have a half day on friday, need to sort pickup
2025-09-15  Plaid didn't work out, I'm at Brex now

Q: Where was I working in April 2025?   (expected: Plaid; wrong: Stripe, Brex)
```

Questions ask about now, about a past time, about facts that never changed, about things never said (the right answer
is "I don't know"), and about the user when another person's fact sits next to theirs.

The rules, written down before every run:

- **The sets were written by separate AI agents that never saw any system's code**, and each final comparison used a
  set nobody had looked at before.
- **The same AI answers for every system**: gpt-4o-mini, temperature 0, the same prompt. Each system hands it its top
  10 results in its own format.
- **Scoring needs no judge model.** An answer is right if it contains the expected value and none of the forbidden ones
  (the outdated value, a later one, someone else's).
- Mem0 2.2.1 (open-source, gpt-4o-mini, its default setup otherwise). Zep was tested as Graphiti 0.32.1, the
  open-source engine Zep Cloud is built on, with Neo4j and gpt-4o-mini.

## Round one: Recallic lost

On the first two sets (95 questions), Zep's Graphiti was clearly best:

| 95 questions | Right | Wrong | "I don't know" |
|---|---|---|---|
| Graphiti + the AI | **64** | 3 | 28 |
| Mem0 + the AI | 49 | 5 | 41 |
| Recallic + the AI | 46 | **1** | 48 |

Losing round 1 gave me meaningful insights on where Recallic is lagging and what to improve.

Recallic gave the fewest wrong answers, but its AI said "I don't know" almost half the time. On questions about facts
that never changed, it got **0 of 14**.

The memories were found; that was not the problem. The AI was shown `[2022-04-03] I live in Mysuru` and asked "Where was
I living in March 2025?", and it refused to assume a 2022 statement still held in 2025. Graphiti shows the same fact as
`lives in Mysuru (valid from 2022-04-03 to present)`, which answers that doubt directly.

Recallic's own reader, without any AI, answered 76 of 95, more than anyone, but with 14 wrong. So the question became:
How do you keep the right answers the memory finds, and the caution of the AI?

## What changed

Everything below was found and tuned on two development sets (116 questions), never on a test set.

1. **When Recallic's own check declines, still give the memories to the AI.** In 17 of the dev misses, Recallic had
   declined outright, so the AI received nothing at all, for questions like "What's my dog's name?" that a person
   would answer from the memories in a second. The AI turned out to be good at saying "I don't know" itself: with an AI
   on top, Recallic and Mem0 declined every question about something never said, in every set.
2. **Tell the AI how to read dated memories**: one line, "Each memory is dated. A fact stays true until a later memory
   changes it."
3. **Combine the two answers.** The AI answers first; if it says it doesn't know, Recallic's own checked answer is used,
   but only when its reader is confident.

On dev (116 questions), the first two changes took Recallic + AI from 60 right and 1 wrong to 83 right and 1 wrong;
with the combination, 102 right and 1 wrong.

(One honest note on the way there: a first version of the combination, tested on a fresh set *before* the first two
fixes, did not win; Mem0 got 52 right to Recallic's 48. That is why the final comparison is on yet another new set.)

## The final test

A new set of 60 scenarios and 71 questions, written by a separate agent, run once:

| 71 questions | Right | Wrong | "I don't know" | Past-time questions (of 24) |
|---|---|---|---|---|
| **Recallic** (`answer()`: the AI, then Recallic's own answer) | **61** | 2 | 8 | **17** |
| Recallic as context only | 53 | 1 | 17 | 12 |
| Mem0 + the AI | 51 | **0** | 20 | 8 |
| Graphiti + the AI | 50 | 3 | 18 | 13 |

By question type (same run):

| Question type | Recallic | Recallic as context only | Mem0 + the AI | Graphiti + the AI |
|---|---|---|---|---|
| Past time (24) | **17** | 12 | 8 | 13 |
| Now (13) | 11 | 11 | 11 | 11 |
| Unchanged (13) | 12 | 9 | 12 | 10 |
| Nothing on record (10) | 10 | 10 | 10 | 8 |
| Someone else's fact (11) | 11 | 11 | 10 | 8 |

Against Mem0, 9 of Recallic's 10 extra right answers are past-time questions and 1 is someone else's fact; the other types are tied. Against Graphiti, the gap is spread: past time +4, someone else's fact +3, unchanged +2, nothing on record +2. Thanks to kestrelfield for suggesting the split.

The lead in right answers is statistically significant on this set: Recallic answered 10 questions Mem0 missed and Mem0
none that Recallic missed (exact McNemar test, p = 0.002); against Graphiti, 13 to 2 (p = 0.007). That is on one
small set; see the caveats below.

Was the validity line just a better prompt? I gave Mem0 and Graphiti the same line too. It helped Mem0 (51 to 56 right),
not Graphiti (49), and Recallic still led with 62.

The cost of storing the same 178 messages:

| | Recallic | Mem0 | Graphiti |
|---|---|---|---|
| OpenAI calls to save and search | **0** | 587 | 1,244 |
| Time to save one message (median) | **0.01 s** | 2.1 s | 7.8 s |
| Time to recall (median) | **0.03 s** | 0.3 s | 0.3 s |

Mem0's and Graphiti's times include their OpenAI calls over the network (gpt-4o-mini, and OpenAI embeddings for
storing and searching); Recallic ran in-process on the same Mac with its local models. So the gap is mostly the cost
of having an LLM and a remote embedding API on the memory path, not a faster database.

## A second test: MemoryAgentBench

My own sets could be shaped by what I know Recallic does well, so I also ran a public benchmark:
[MemoryAgentBench](https://arxiv.org/abs/2507.05257) (ICLR 2026), its FactConsolidation task. It is a long stream of
numbered facts where later facts overwrite earlier ones, often against the real world ("AppleWorks was developed by
Boeing"), and the memory has to give the latest value. Single-hop asks one fact; multi-hop chains two or three ("the
country of the author of X").

**First run, untuned, with the paper's own settings** (gpt-4o-mini, the benchmark's prompt and exact-match scoring;
the other rows are the paper's Table 3, run by its authors):

| Single-hop, 262k tokens, 100 questions | Right |
|---|---|
| **Recallic**, 4096-token chunks (the paper's setting for memory systems) | **50** |
| Cognee / MemGPT | 28 / 28 |
| Mem0 | 18 |
| Zep | 7 |
| **Recallic**, 512-token chunks (the paper's setting for search baselines) | **59** |
| HippoRAG-v2 | 54 |
| BM25 | 48 |

Multi-hop was 4 for Recallic and 2-5 for everyone in the paper.

**Then the fix: "same statement, new value".** Looking at the misses, the right fact was almost always found; the AI
was also handed the older value and picked it. So at recall time, when two memories say the same thing about the same
subject with a different value ("The CEO of X is A", later "The CEO of X is B"), only the newer one is shown. No LLM,
just comparing the statements.

It was built on the benchmark's small dev sets, then tested on three new sets written by separate agents that never
saw the code, each run once:

| Single-hop, 100 questions each | Rule off | Rule on |
|---|---|---|
| New set 1 | 25 | **65** |
| New set 2 | 32 | **74** |
| New set 3 | 27 | **83** |

Each set taught me something: set 1 showed the rule was too strict; loosened, it scored 74 on set 2, but there it
also merged different facts about the same subject. A check on the values fixed that, and set 3 tested it. Each fix
was tested only on the next, unseen set. In ordinary
conversations it stays out of the way: over the 1.79 million message pairs of LoCoMo's conversations and my dev sets,
it fired 0 times.

**Multi-hop, also without an LLM.** After the first search, the names the top results add to the question ("The
author of X is **Y**") become a second search for facts about Y. On a fourth new set (answers by Gemini this time),
multi-hop went from **1 to 30** of 100, single-hop stayed at 74, and LoCoMo retrieval was unchanged. A faster version
(keyword search for the name instead of a second full search) cut the hop's recall from 335 ms to 130 ms on that set,
with the right answer in the top 10 for 32 chains instead of 36.

## Where Recallic still loses

- **Mem0 made fewer mistakes** on the final set: 0 wrong answers to Recallic's 2. With 71 questions, that difference is
  within noise, but it is not a win.
- **The small reader is not an answer writer.** On its own it answers a lot (76 of 95 in round one) and gets about one
  in six of its answers wrong. Its job is finding the right memory and deciding when nothing answers; with an AI on
  top, the AI writes the answer.
- **Rules miss phrasings.** "Been going to Anytime Fitness since June" (no "I") or "Daniel and I split up" are not read
  as changes yet. They are still stored and found, just not versioned.
- **Multi-hop is still weak.** 30 of 100 chains is far better than 1, but 70 still fail: in most of them the right
  answer never reached the top 10 (it did for 36).
- **The "same statement" rule needs a verb like "is" or "was".** "X plays the position of Y" is not compared yet, and
  those were most of the remaining misses.
- **71 questions is one small set.** On a public benchmark of a long conversation between two people (LoCoMo, 190
  questions), Recallic + AI and Mem0 + AI are close: 65 and 60 right per 100, not a significant difference, and Mem0
  declined more on the trick questions.

## The lesson

One of the biggest lessons I learnt here is that improving multi-hop on a rule-based engine is a league of its own. And, to be honest, I am still working on it step by step, improving it.

How memory is shown to the model mattered as much as finding it. On the development sets, the same memories went from
60 to 102 right answers out of 116, with no new retrieval, only by changing what the AI was handed: memories even when the memory layer was unsure, dates the AI could reason
about, and one sentence saying a fact holds until something replaces it.

The other lesson: the write path does not need an LLM. Facts that change can be tracked with versioning and dates at
store time, in milliseconds, and an LLM is only needed where it is good, at the end, writing the answer.

## Try it

Inside a Python app, no server:

```bash
pip install "recallic[local]"
```

```python
from recallic import LocalMemory

mem = LocalMemory("./recallic-data")
mem.store("I worked at Infosys for three years.")
mem.store("I joined Zoho last week!")
print(mem.recall("Where do I work?")["answer"]["text"])          # Zoho
print(mem.recall("When is my dentist appointment?")["status"])   # ABSTAINED
```

With your own LLM (the setup measured above), against a Recallic server:

```python
from recallic import Memory

mem = Memory(api_key="rx_...")
res = mem.answer("Where do I work?", llm=lambda system, user: my_llm(system, user))
print(res["answer"], res["source"])   # "llm", "recallic" or "none"
```

There are integrations for LangChain, LlamaIndex, CrewAI, the Vercel AI SDK, n8n, Dify, Open WebUI, Hermes (in its
plugin catalog: `hermes plugins install recallic`) and others, and an MCP server.

## Reproduce it

Every scenario, question, answer and score, plus the protocol written before each run:

- Results: `eval/results/mem0_comparison/` (`asof-2026-12-03`, `asof-fresh3-2026-12-03`, `asof-fresh4-2026-12-03`)
- Protocol: `eval/mem0_comparison/PROTOCOL.md` (amendments 9-11)
- MemoryAgentBench: `eval/results/memoryagentbench/` (results and the new sets), protocol in
  `eval/memoryagentbench/PROTOCOL.md` (amendments 1-5)
- Code: https://github.com/Recallic/Recallic
- Comparison page: https://www.recallic.com/compare
- Try it in your browser, no signup: https://www.recallic.com/demo

Recallic's server is source-available under the Functional Source License (free to use and self-host); the SDKs and
integrations are Apache 2.0.

*Drafted with AI help; the product, experiments and data are mine.*
