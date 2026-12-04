# Fresh "facts that change" set (set1)

A from-scratch dataset in the style of the public MemoryAgentBench FactConsolidation task.
It was written without looking at that dataset or at the system under test.

## How it was made

`generate.py` uses only the standard library and a fixed seed (`SEED = 20261204`).
- **Entities.** The entity tables were written by hand: countries, cities, athletes, writers, books, musicians, bands, scientists, politicians, business people, companies, products, sports teams, universities, film directors, films, religions, religious founders and languages. Base facts follow real-world knowledge as closely as possible.
- **Relations.** There are 44 relation types. Each relation has hand-written encyclopedic templates, one to three per relation. Every subject+relation pair picks one template at random, and its later updates reuse that template.
- **Updates.** 160 subject+relation pairs are restated later in the list with a counterfactual value. The new value has the same type as the old one: a city for a city relation, a footballer's team for a footballer, a writer for an author, and so on. Thirty of these pairs are updated twice. In every case the fact with the larger serial number wins. Updates are placed anywhere after the earlier fact, with gaps from a few lines to more than 5,000.
- **Distractors.** The list contains other relations of the same subjects and the same relation for other subjects. It also includes similar-looking names, for example:
  - Lautaro, Lisandro and Emiliano Martínez
  - Adidas and Puma, both in Herzogenaurach
  - Mitsubishi Motors and Mitsubishi Electric
  - Hyundai Motor Company and Hyundai Heavy Industries
  - Athens and Athens, Georgia
  - Melbourne and Melbourne, Florida
  - Kingston and Kingston, Ontario
  - London and London, Ontario
  - The Shining (the book) and the film of the same name
  - Snow and Snow Country
  - Blade Runner and Blade Runner 2049
- **Single-hop questions.** There are 100, each about an updated pair. They cover all 30 twice-updated pairs and the rest are spread across relations. The questions are reworded and never repeat the fact sentence.
- **Multi-hop questions.** There are 50 two-hop chains, such as "Which country is the CEO of X a citizen of?" At least one hop of every chain was updated. The gold answer uses the newest value at each hop, and every hop's fact is in the list.
- **Answers.** `answers` lists the gold answer first, followed by obvious aliases such as "USA" or "NYC". `outdated` holds the superseded values and is meant only for diagnosis.

## Counts (set1.json)

| item | count |
|---|---|
| facts | 6,086 (5,896 base + 190 update lines) |
| relation types | 44 |
| updated subject+relation pairs | 160 |
| of which updated twice | 30 |
| single-hop questions | 100 |
| multi-hop questions | 50 |

## Validation

`python3 generate.py` regenerates `set1.json` and validates it, then validates the written file again. The script checks that:
- serial numbers run consecutively from 0;
- every fact contains its subject and value;
- no value repeats within an update chain;
- every single-hop gold equals the value of the highest-serial fact for that pair;
- every multi-hop chain resolves to its gold through the newest values, and every hop exists;
- the gold answer never appears among the outdated values;
- no question is duplicated or copies a fact sentence;
- the counts are within range.

The output is deterministic: two runs produce the same file.
