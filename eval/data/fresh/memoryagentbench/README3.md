# Fresh "facts that change" set 3

Files: `generate3.py` (generator), `set3.json` (output), this README.

Written independently of the system under test and of the earlier fresh sets
(no code, data or results from the repository were read, and the public
MemoryAgentBench data was not downloaded). Only the *format* follows the
public FactConsolidation task: a numbered list of short encyclopedic facts;
when two facts give different values for the same subject and relation, the
one with the larger serial number wins.

## How it was made

* `python3 generate3.py` (standard library only), random seed `320261204`.
  Re-running reproduces `set3.json` exactly.
* Entities are hand-written lists of real people (writers, directors, actors,
  musicians, footballers, coaches, scientists, architects, politicians,
  business people), companies, products, countries, cities, books, films,
  albums, bands, football clubs, universities, religions, languages,
  inventions, buildings, rivers and mountains (1333 entities).
  Similar names are included on purpose (e.g. two Manchester clubs, Inter
  Milan / Inter Miami, Thomas / Gerd / Heinrich Mann-style pairs, several
  "Santiago"s, Alien / Aliens, Columbia University / Columbia Pictures /
  Columbia Records, Mount Elbrus / Mount Elbert).
* 87 relation ids (77 distinct sentence templates;
  the eight per-profession "award" relations share one template). Templates
  use mixed forms: active ("X wrote Y"), passive ("Y was directed by X"),
  possessive, "the X of Y is Z", value-first ("Z is the mayor of Y"), and
  deliberately similar phrasings for different relations ("plays for" /
  "plays the" / "plays its home games at"; "was founded in" / "was formed in" /
  "founded"; "is located in" / "is situated in" / "stands in" / "is based in" /
  "lives in"; "is a member of the" for both parties and university networks;
  "was produced by" for both films and albums).
* Base values: real-world values where the lists carry them (capitals,
  currencies, city countries, book authors, film directors, band origins,
  clubs' cities and stadiums, ...); otherwise sampled from a plausible pool
  for the relation (birthplace = a city in the person's country, CEO = a
  business person, etc.). Some relations are kept only for part of the
  subjects so subjects differ in which facts they have.
* Updates: 160 subject+relation pairs get a later counterfactual value
  from the same relation pool (always different from every earlier value;
  capitals move to another city of the same country, cities move to another
  country of the same continent). 30 of them are updated twice (three
  values, last wins). Every update uses the same template as its original.
  Originals sit in the first ~72% of the list; each update is placed either
  shortly after (15-400 lines) or anywhere later. Gap between consecutive
  values of a pair: min 17, median 329, max 5544 lines.
* Facts: 6107 total = 5917 base + 190 update lines.

## Questions

* `single_hop`: 100 questions, one per updated pair (100 distinct pairs,
  20 of them updated twice), worded differently from the fact template
  (checked automatically: no template phrase of 8+ characters appears in the
  question). Gold = value of the highest-serial fact for that pair.
* `multi_hop`: 50 two-hop questions over 39 chain types (e.g.
  film -> director -> birthplace, company -> CEO -> citizenship, city ->
  country -> capital). Update placement: {'h1': 20, 'h2': 20, 'both': 10} (h1 = first hop
  updated, h2 = second hop updated for the current intermediate, both = both).
  10 of the updated hops are updated twice. Gold follows the newest value at
  every hop; every hop fact exists, including the second-hop fact of every
  outdated intermediate.
* Each question has `answers` (gold first, plus an obvious alias when one
  exists, e.g. UK, NYSE, MIT) and `outdated` (all superseded values; for
  multi-hop, every answer reachable by using an outdated value at any hop).
* A pair read by one question is never touched by another question, so
  questions do not interfere with each other.

## Validation (inside generate3.py)

Serials consecutive from 0; every line parses back to exactly one
(relation, subject, value); single-hop gold equals the newest value of the
pair; multi-hop chains resolve with newest values and all hop facts exist;
gold never appears among outdated values (aliases included); counts of
updated / twice-updated pairs match; no value repeats within a pair's
history; no duplicate questions.
