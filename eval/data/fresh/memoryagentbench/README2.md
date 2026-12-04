# Fresh "facts that change" set 2 (`set2.json`)

A FactConsolidation-style memory test written independently of the system under test
and of set 1 (the author did not see `set1.json`, `generate.py`, the system code, or the
MemoryAgentBench data).

## How it was made

`generate2.py` (Python 3, standard library only, seed `20261204`) builds the set from
hand-written entity tables and relation templates. Run `python3 generate2.py` to
regenerate `set2.json`. The output is deterministic, and the script validates the set
before writing it.

- **Entities**: real people (scientists, writers, directors, musicians, politicians,
  business people, athletes, artists, philosophers, actors), companies, products,
  countries, cities, books, films, bands, sports teams, universities, languages,
  religions and religious movements, and inventions. There are 1,463 distinct subjects.
- **Relations**: 51 relation types. Each has three phrasings in different grammatical
  forms, such as "X was written by Y", "Y wrote X", "The author of X is Y", "X has Y as
  its capital" and "X dates back to Y". A subject+relation pair keeps the same phrasing
  for its original fact and for every update.
- **Base values**: most relations use roughly real-world values, for example capitals,
  authors, directors, headquarters and founding years. A few secondary relations get
  values drawn at random from a plausible pool: alma mater, employer, award, residence,
  CEO, head of state, mayor, twin town, record label and coach.
- **Updates**: 160 subject+relation pairs are re-stated later with a different value
  from the same kind of pool (a city for a capital, a writer for an author, a nearby
  year for a year, and so on). 30 of these pairs are updated twice, so they have three
  values. Every relation type gets at least one update, and updates favour real-valued
  relations. Because the new values are counterfactual, world knowledge gives the old
  answer. About 30% of updates land within about 80 facts of the previous statement;
  the rest land anywhere later. The gap from the original fact to its first update
  ranges from 2 to 5,527 serials (median 478), and 60 of the 160 updates fall within
  100 facts.
- **Distractors**: every subject has several other relations, and every relation covers
  many subjects. Some entities have similar names, for example Thomas/Heinrich Mann,
  John/John Quincy Adams, Cambridge/Cambridge, Massachusetts, Celtic/Boston Celtics,
  Boeing 747/737, Hyundai Motor Company/Hyundai Heavy Industries, ETH Zurich/University
  of Zurich, and Louis Vuitton the person and the company.
- **Order**: the base facts are shuffled, and each update is placed after the
  statement it replaces. Facts are numbered `0. ...` to `5999. ...`. The rule is that a
  larger serial wins.

## Counts

| item | count |
|---|---|
| facts | 6,000 (5,810 base + 190 update statements) |
| relation types | 51 |
| updated pairs | 160 (30 of them updated twice) |
| single-hop questions | 100 (covering all 51 relation types; 29 are about twice-updated pairs) |
| multi-hop questions | 50 (50 distinct relation-pair chain types) |

## Questions

- **Single-hop**: one question per updated pair, worded differently from the facts,
  for example "Which city is the seat of government of X?" for a capital fact. The
  gold answer is the value in the highest-serial fact for that pair. `outdated` lists
  every earlier value.
- **Multi-hop**: these are 2-hop chains such as "Of which country is the author of X a
  national?" At least one hop was updated: the first hop in 35 questions and the second
  hop in 17 (a few have both). The gold answer uses the newest value at every hop, and
  every hop's fact exists in the list. `outdated` lists every answer you would get by
  following an older value at either hop, minus the gold answer.
- **Answers**: `answers` is a list of acceptable strings. It usually has one entry, plus
  a short alias where an obvious one exists (USA, UK, MIT, Mandarin, ...). The gold
  answer never appears among the outdated values.

## Validation in `generate2.py`

- Serial numbers are consecutive from 0.
- No two facts have the same text.
- The update history read back from the list matches the planned values.
- Each single-hop gold answer is the value of the highest-serial fact for its
  subject+relation pair.
- Each multi-hop chain resolves with the newest values, both hop facts exist, and at
  least one hop was updated.
- The gold answer and its aliases never appear among the outdated values.
- Counts check: 160 updated pairs, 30 of them twice; 100 single-hop and 50 multi-hop
  questions; at least 30 relation types; no duplicate questions.

Schema: `{"facts": [...], "single_hop": [{"q", "answers", "outdated"}], "multi_hop": [...]}`.
