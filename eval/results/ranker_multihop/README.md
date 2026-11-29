# Why the ranker ranks multi-hop evidence below plain vector search (2026-11-29, LoCoMo dev)

Follow-up to eval/results/pool_audit. `eval/ranker_multihop.py .phase6_data/locomo/locomo10.json locomo_dev.json`:
749 answerable dev questions whose evidence is among the candidates. Ranks of the best evidence memory by vector
similarity alone, by the learned ranker (logistic, ranker_model.default.json), and in recall's final order; and,
per question, each feature's push = weight x (evidence feature - feature of the top wrong memory ranked above it).

| category | n | vector @1 / @10 | ranker @1 / @10 | ranker worse / better than vector |
|---|---|---|---|---|
| 1 multi-hop | 141 | 21.3% / 67.4% | 19.1% / 64.5% | 45.4% / 39.0% |
| 2 temporal | 154 | 48.1% / 76.0% | 52.6% / 85.1% | 23.4% / 35.1% |
| 3 open-domain | 40 | 12.5% / 47.5% | 17.5% / 57.5% | 40.0% / 42.5% |
| 4 single-hop | 414 | 30.0% / 65.5% | 39.1% / 76.8% | 29.5% / 43.7% |

Recall's final order equals the ranker's (later stages do not move the evidence). In every category the feature
that pushes the evidence below a wrong memory most is `lexical` (keyword overlap, weight +4.04): mean push -2.15
(multi-hop), -1.44, -2.25, -1.92.

Ranker with only the lexical weight scaled (all other weights and features unchanged):

| lexical weight x | multi-hop @1 / @10 | temporal | open-domain | single-hop | all @1 / @10 |
|---|---|---|---|---|---|
| 1 (current) | 19.1% / 64.5% | 52.6% / 85.1% | 17.5% / 57.5% | 39.1% / 76.8% | 37.0% / 75.2% |
| 0.75 | 23.4% / 64.5% | 53.9% / 85.7% | 17.5% / 60.0% | 38.6% / 77.3% | 37.8% / 75.7% |
| **0.5** | **24.8% / 68.1%** | **55.2% / 85.7%** | 17.5% / **65.0%** | 38.6% / 76.6% | **38.3% / 76.2%** |
| 0.25 | 25.5% / 73.8% | 53.2% / 83.8% | 25.0% / 62.5% | 36.0% / 74.6% | 37.0% / 75.7% |
| 0 | 23.4% / 68.8% | 40.9% / 75.3% | 22.5% / 52.5% | 28.0% / 62.1% | 29.5% / 65.6% |

Reading: keyword overlap is overweighted for LoCoMo (the shipped ranker was fitted on our dev scenarios plus five
LoCoMo dev conversations; the short dev scenarios favour keyword matches). Halving it helps multi-hop most and costs
single-hop almost nothing. Caveats: this is the data the ranker was partly fitted on, and the scale is chosen on it;
rescaling also moves the relevance threshold that decides declines. Not applied. Before any change: end to end
(declines included) on our dev scenarios, the Gemini retrieval batches and LoCoMo dev, then once on LoCoMo test.
