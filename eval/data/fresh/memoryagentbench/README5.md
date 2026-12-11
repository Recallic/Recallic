# Fresh MemoryAgentBench-style set 5 (FactConsolidation)

Built by `generate5.py` (Python 3, standard library only, `SEED = 20261211`).
Running it rebuilds `set5.json` byte for byte and rewrites this file.
The set was written without looking at the system under test, the earlier
fresh sets, or the original MemoryAgentBench data.

## How it was made

- Hand-written tables of real entities: person 292, city 149, country 84, language 44, currency 42, company 132, product 50, university 61, book 60, film 60, album 42, band 40, club 51, league 27, river 41, building 49; plus value-only tables
  (fields, sports, genres, continents, currency subunits, industries,
  scripts, language families, seas) and generated years, populations and
  lengths.
- 60 relation names over 73 subject-type/relation pairs, each with one to
  three hand-written sentence templates (active, passive, possessive,
  "the X of Y is Z", value-first).
- One base fact per subject+relation with a random value of the right type
  (counterfactual on purpose; every answer comes only from the list). Some
  leaf facts (years, numbers, value-only objects) are dropped at random to
  reach the target size.
- Updates are counterfactual random values of the same type, rendered with
  the same template as the original. Base facts are shuffled; each update is
  placed after its predecessor at a log-uniform gap (2 to 5,000 lines).
- Built-in distractors: other relations of the same subjects; the same
  relation for every other subject; confusable names (Michael Jordan /
  Michael B. Jordan, Thomas Hardy / Tom Hardy, General Motors / General
  Electric / General Mills, Tata Motors / Tata Steel, Mexico City / Mexico,
  Kuwait City / Kuwait, Niger / the Niger River, Amazon / the Amazon River,
  Celtic / the Boston Celtics, Serie A / Campeonato Brasileiro Serie A, a
  novel and a film sharing a title, Casablanca the city and the film, ...).
- Single-hop questions ask about updated pairs (one per relation where
  possible). Multi-hop chains are anchored on updated pairs placed at the
  first, middle or last hop; an updated intermediate hop means the stale
  value has its own next-hop fact and leads to a plausible wrong answer.
- Questions are built from separate noun-phrase and question templates
  (nested "the X of the Y of Z", possessives, relative clauses, questions
  ending in a preposition, direct questions), never from fact templates.

## Counts

- facts: 6000
- single_hop: 60
- multi_hop: 120 (2 hops: 80, 3 hops: 40)
- updated subject+relation pairs: 160 (updated twice: 30)
- gap between a fact and its update: min 3, median 71, max 3802 lines
- chains where a stale intermediate value leads to a different answer: 84

## Schema

`facts` is a numbered list ("N. sentence"); when two facts share subject and
relation, the larger serial is current. Each question has `q`, `answers`
(gold first, then obvious aliases) and `outdated` (every final value
reachable through any outdated value at any hop, minus gold); multi-hop
items also have `hops`.

## Validation (run before writing and again on the re-read file)

- serials consecutive from 0; fact texts unique; fact count in 5,800-6,200
- per-pair history and newest value re-derived from serial order and
  compared with the generator's own history; one template per pair
- 150-170 updated pairs, 25-35 updated twice, none more than twice; gaps
  span from <= 10 to >= 2,000 lines
- single-hop: pair was updated; gold is the newest value; outdated = older
  values
- multi-hop: 80 two-hop and 40 three-hop chains; every hop's fact exists;
  chain resolves through newest values; at least one hop updated; no entity
  visited twice; outdated recomputed from all values at every hop; at least
  40 chains with a stale intermediate value leading elsewhere
- gold and aliases never in outdated; outdated never empty; gold not named
  in its question; no duplicate questions; no question equals or contains a
  fact sentence
