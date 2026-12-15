# Fresh set 8 - FactConsolidation style (blind, held out)

Written on 2026-12-12 as a blind test set in the style of the FactConsolidation task of
MemoryAgentBench (Hu et al., arXiv 2507.05257). It was written without looking at the system under
test, at any earlier set in this directory, or at the original benchmark data.

Files: `generate8.py` (generator, standard library only, seed 20261215), `set8.json` (the set),
`README8.md` (this file, rewritten by the generator).

Rebuild: `python3 -I generate8.py` - the output is byte-for-byte reproducible.
sha256 of `set8.json`: `00f4cbde72b22dbc4b81a15416bd3bf9d68fbf59f8c39028e83063ea814d880a`

## How it was made

- Hand-written tables of real, well-known entities: 1970 names over 26 entity types
  (people, places, organisations, works and several kinds of common nouns). Some names are confusable
  on purpose (a person and a place sharing a name, a book and a film with the same title, companies
  and clubs with similar names, a river and a country or company with the same name).
- 89 hand-written relations, each with one fact template (active, passive, possessive and
  value-first forms), two to four question templates and noun-phrase templates used to nest hops.
  A subject+relation pair always uses the same sentence, so an update restates it with a new value.
- Values are assigned at random, so the facts are counterfactual and the answers can only come from
  the list. Where a pair is stated more than once, the fact with the larger serial is current.
- Chains are built around one updated pair placed at a chosen hop. Every value that pair ever had
  (and every value of any other updated pair met on the way) gets its own next-hop facts, so a
  reader that follows a stale value arrives at a plausible but wrong answer.
- Multi-hop questions name only the starting entity. They are either one nested question or a short
  lead-in sentence followed by a question. Questions are built from question templates, never from
  fact sentences.
- Distractors: up to two more relations for every entity a question touches, then random facts
  (half drawn evenly over relations, half evenly over subjects) up to the target size.
- Serials: updated pairs are placed first with gaps drawn in turn from five ranges
  (2-12, 13-80, 81-600, 601-2500, 2501-5600 lines); all other facts are shuffled into the free lines.

## Counts

| item | count |
|---|---|
| facts | 6000 |
| distinct subject+relation pairs | 5810 |
| updated pairs | 160 |
| pairs updated twice | 30 |
| updated pairs asked about (as the designated hop) | 160 |
| single-hop questions | 60 |
| two-hop questions | 80 |
| three-hop questions | 40 |
| multi-hop: updated hop first / middle / last | 48 / 24 / 48 |
| multi-hop chains where a stale intermediate value leads to a different answer | 72 |
| relations defined / present in facts / used in questions | 89 / 89 / 87 |
| entity types | 26 |
| gap between a fact and its update: min / median / max | 2 / 267 / 5464 |
| gaps of 2-12 / 13-600 / 601-2500 / over 2500 lines | 41 / 79 / 35 / 35 |

Two-hop chains have no middle hop, so the updated hop is first in 40 and last in 40 of them; the
three-hop chains put it first in 8, in the middle in 24 and last in 8.

## Schema

```json
{
  "facts": ["0. <sentence>", "1. <sentence>", "..."],
  "single_hop": [{"q": "<question>", "answers": ["<gold>", "<alias>"], "outdated": ["<older value>"]}],
  "multi_hop":  [{"q": "<question>", "answers": ["<gold>"], "outdated": ["<wrong final>"], "hops": 2}]
}
```

- `answers`: the gold value first, then only obvious aliases (the form with "the", a common short form).
- `outdated`: every final value reachable through an outdated value at any hop, minus the gold. Never empty.

## Validation

Run by the generator on the built data before writing, and again on the file after reading it back.
The check works from the fact texts: each sentence is parsed back to (relation, subject, value).

- serials start at 0 and are consecutive
- fact texts are unique and each parses in exactly one way
- the newest value of each pair is re-derived from serial order; no value repeats inside a pair
- size limits: facts 5800-6200, 60 single-hop, 80 two-hop, 40 three-hop, 150-170 updated pairs,
  25-35 of them updated twice
- every hop of every chain has a fact, on the current path and on every stale path
- chains resolve through newest values to the stored gold answer
- no entity (or name) is visited twice in a chain; no relation is used twice in a chain
- every chain has an updated pair at its designated hop
- where an intermediate hop is updated, the stale value leads to a different final answer
- `outdated` equals the re-derived set, is never empty and never holds the gold or an alias
- no gold, alias, outdated value or intermediate entity appears in its question
- no gold/alias is a substring of an outdated value or the other way round
- no duplicate questions
- no question equals or contains a fact sentence
- the file read back equals the data built, and a second build gives the same bytes

## Set 8 differences (PROTOCOL.md amendment 9)

Question templates, single-hop-only templates, nesting noun phrases and lead-in sentences were written by gpt-4.1 (OpenAI) from each relation's types and fact sentence only (write_templates8.py, gpt_templates8.json). Entity tables, relations, fact sentences and the chain machinery are set 7's; the seed is new.
