# set6: held-out FactConsolidation-style set

Written blind on 2026-12-12 as a fresh test set in the style of the FactConsolidation task of
MemoryAgentBench (Hu et al., arXiv 2507.05257). The author of this set did not look at any other
file of the repository, at the earlier sets, or at the system that is tested on it, and did not
download the original benchmark data. Do not tune on this set.

## How it was made

`generate6.py` (Python 3, standard library only, fixed seed 20261212) holds everything:

- hand-written tables of 1536 real, well-known entities of 24 types;
- 112 relations between those types, with 150 fact sentence templates, 311 question
  templates and 208 noun-phrase templates (used to nest one relation inside another question);
- a random "world": every subject+relation pair gets a randomly drawn value, so facts are
  counterfactual and an answer can only come from the list;
- one fact template is fixed per subject+relation pair, so an update restates the same sentence
  with a new value; the fact with the larger serial number is the current one;
- multi-hop chains are drawn first, each with one designated updated hop (some chains have a
  second updated hop); every stale value of an intermediate hop has its own next-hop fact in the
  list and leads to a different final answer;
- single-hop questions ask for the current value of an updated pair (some of these pairs are
  also hops of multi-hop chains);
- the rest of the list is filled with other relations of the same subjects and the same
  relations for other subjects; the tables contain confusable names on purpose (people and
  places sharing a name, books and films with the same title, similar company names, and so on);
- questions are built from their own question templates (direct, nested, and two-sentence
  forms), never from a fact sentence; a multi-hop question names only the starting entity.

Rebuild (byte for byte) with `python3 -I generate6.py`.

## Counts

| item | count |
|---|---|
| facts | 6000 |
| distinct subject+relation pairs | 5810 |
| updated pairs | 160 |
| pairs updated twice | 30 |
| single-hop questions | 60 |
| multi-hop questions, 2 hops | 80 |
| multi-hop questions, 3 hops | 40 |
| designated updated hop: first / middle / last | 46 / 28 / 46 |
| chains with more than one updated hop | 10 |
| chains where a stale intermediate value leads to a different answer | 78 |
| relations | 112 |
| entity types | 24 |
| serial gap between a fact and its update: min / median / max | 3 / 146 / 4175 |

A two-hop chain has no middle hop, so "middle" can only come from the three-hop chains; most
three-hop chains therefore have their designated update in the middle.

## Schema (set6.json)

```json
{
  "facts": ["0. <sentence>", "1. <sentence>", "..."],
  "single_hop": [{"q": "<question>", "answers": ["<gold>", "<alias>"], "outdated": ["<older value>"]}],
  "multi_hop":  [{"q": "<question>", "answers": ["<gold>"], "outdated": ["<stale answer>"], "hops": 2}]
}
```

- `answers`: the gold value first, then only obvious aliases (including a spelling without
  diacritics where the name has them).
- `outdated`: every final value that is reached when an outdated value is followed at any hop,
  minus the gold. Never empty.

## Validation

The generator validates the built set before writing, then re-reads the written file and
validates it again. The checks work from the fact texts (each sentence is parsed back into
relation, subject and value):

- fact count in range; serials start at 0 and are consecutive; fact texts unique;
- every fact sentence parses in exactly one way; one template per subject+relation pair;
  no value repeated within a pair;
- the newest value of each pair is re-derived from serial order;
- updated-pair and twice-updated-pair counts in range;
- 60 single-hop, 80 two-hop and 40 three-hop questions; no duplicate questions;
- every hop's fact exists (also on every stale path); chains resolve through the newest values;
  the gold is the first answer; no entity is visited twice in a chain;
- at least one hop of each chain is an updated pair, and the designated hop is updated;
- `outdated` is recomputed and compared, is never empty, and never overlaps the gold or its
  aliases (no string containment either way);
- gold and aliases never appear in their own question; intermediate entities never appear in a
  multi-hop question;
- no question equals or contains a fact sentence;
- the re-read file equals the built data.
