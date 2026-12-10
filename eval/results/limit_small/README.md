# LIMIT-small (10 Dec 2026)

LIMIT is from "On the Theoretical Limitations of Embedding-Based Retrieval" (Weller et al., arXiv 2508.21038). Every document reads "X likes A, B, C, …", every query reads "Who likes A?", and each query has exactly 2 relevant documents. The paper uses it to show that single-vector embeddings break down on simple queries whose answers come in many combinations.

- **Data:** [orionweller/LIMIT-small](https://huggingface.co/datasets/orionweller/LIMIT-small), revision `956e57a6`, CC BY 4.0. It has 46 documents and 1000 queries, and is copied in `eval/data/limit_small/`.
- **Command:**
  ```
  python eval/harness.py --dataset limit --data eval/data/limit_small --k 2,10,20 \
      --embedder st:BAAI/bge-small-en-v1.5 --json eval/results/limit_small/results.json
  ```
- **Setup:** default `config.yaml`, no LLM calls, no tuning on LIMIT. This is the first and only run, so the result is untuned.

## Results (1000 queries; from `results.json`)

| System | recall@2 | recall@10 | recall@20 | Declined (of 1000 answerable) |
|---|---|---|---|---|
| Recallic (what it serves) | 0.985 | 0.995 | 0.995 | 0.5% |
| Recallic (full ranking) | 0.989 | 1.000 | 1.000 | 0 |
| Vector search, same embedder (bge-small) | 0.111 | 0.375 | 0.629 | 0 |
| BM25 | 0.992 | 1.000 | 1.000 | 0 |

Query time over the 1000 queries: Recallic 149 s (about 0.15 s a query, including its answer check), vector search 7 s, BM25 0.05 s.

## What it shows

- **Vector search fails, as the paper predicts:** bge-small on its own puts a right document in the top 2 for only 11% of the relevant documents.
- **Recallic doesn't depend on that vector:** it finds candidates through keyword search (SQLite FTS5) and an entity index as well as vectors, and ranks them on all of these signals. That's why it reaches the same level as BM25.
- **Where we lose:**
  - BM25 is slightly ahead at recall@2 (0.992 vs 0.985 served).
  - Recallic declined 5 of the 1000 questions even though all of them have answers. Those are its wrong declines.
  - Recallic is much slower than BM25 on this test, because it runs more steps per query.
- **Caveats:**
  - LIMIT is a word-matching test, so any system with keyword search does well on it. It does not show that Recallic beats embeddings in general.
  - The paper's model results use its own embedders, not bge-small, so the vector-search row here is not the paper's number.
