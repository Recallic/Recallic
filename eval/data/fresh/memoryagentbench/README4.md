# Fresh "facts that change" set 4 (multi-hop heavy)

Written independently in the style of MemoryAgentBench FactConsolidation. Nothing here comes from that dataset or from the other sets in this folder.

- `generate4.py`: standard library only, fixed seed (`SEED = 20261204`). It uses hand-written lists of real-world entities (people, cities, countries, languages, companies, universities, books, films, albums, bands, football clubs, products, buildings, rivers) and 54 relation templates. The generator checks its own output and then writes `set4.json`. Run it with `python3 generate4.py`.
- `set4.json`: `{"facts": [...], "single_hop": [...], "multi_hop": [...]}`.

## Rule
Facts are numbered `0. ...`, `1. ...`. When two facts share the same subject and relation, the one with the larger serial number is current. Updates are counterfactual. A fact and its update always use the same sentence template. Every value is synthetic and assigned at random, so a question can be answered only from the list, not from world knowledge.

## Contents
- About 6,000 facts across 54 relation types. Templates are varied: active, passive, possessive, "the X of Y is Z", and value-first forms.
- 160 subject+relation pairs are updated. 30 of them are updated twice. Some updates follow soon after the original fact; others come much later.
- Distractors: each subject has other relations, the same relation appears for many other subjects, and the lists include similar names (for example Liverpool / Liverpool FC, Niger / Niger River / Nigeria, Columbia University / Columbia Pictures / Columbia Records, Emma Stone / Emma Watson / Emma Thompson, Amazon / the Amazon River).
- `single_hop`: 50 questions about updated pairs.
- `multi_hop`: 100 chains, 70 with two hops and 30 with three. At least one hop in every chain was updated. Gold uses the newest value at every hop. Many chains contain an outdated intermediate that has its own next-hop fact, so following the stale value gives a wrong answer that still looks reasonable.
- Each question has `answers` (gold plus obvious aliases) and `outdated` (every final value reachable through any outdated value at any hop, minus gold).

## Validation (inside generate4.py)
The generator checks that serials are consecutive and fact text is unique; that the newest value is re-derived from serial order; that update counts match; that single-hop gold is the newest value; that every chain resolves through newest values and every hop's fact exists in the list; that gold never appears in `outdated`; that question counts and question uniqueness hold; and that entity names are unique across types.
