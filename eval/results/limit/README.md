# LIMIT, full set (10 Dec 2026)

This is the full version of LIMIT from Weller et al., "On the Theoretical Limitations of Embedding-Based Retrieval" (arXiv 2508.21038). It has 50,000 documents, each reading "X likes A, B, C, …", and 1000 queries reading "Who likes A?". Each query has exactly 2 relevant documents. The small version is in `../limit_small/`.

- **Data:** [orionweller/LIMIT](https://huggingface.co/datasets/orionweller/LIMIT), revision `21583402`, CC BY 4.0, copied in `eval/data/limit/`. The harness fingerprint is `094f080a0ea7014d`.
- **Command:**
  ```
  python eval/harness.py --dataset limit --data eval/data/limit --k 2,10,100 \
      --embedder st:BAAI/bge-small-en-v1.5 --json eval/results/limit/results.json
  ```
- **Setup:** default `config.yaml`, no LLM calls and nothing tuned on LIMIT. It was run once.

## Results (1000 queries; from `results.json`)

| System | recall@2 | recall@10 | recall@100 | hit@2 | Declined (of 1000 answerable) |
|---|---|---|---|---|---|
| Recallic (what it serves) | 0.901 | 0.946 | 0.946 | 0.958 | 1.3% |
| Recallic (full ranking) | 0.903 | 0.950 | 0.965 | 0.935 | 0 |
| Vector search, same embedder (bge-small) | 0.001 | 0.005 | 0.019 | 0.002 | 0 |
| BM25 | 0.927 | 0.946 | 0.964 | 0.944 | 0 |

recall is the share of the 2 relevant documents found; hit is whether at least one was found.

Time on a 16 GB M-series Mac, single process:

| System | Ingest (50k docs) | 1000 queries |
|---|---|---|
| Recallic | 30 min | 9.8 min (about 0.59 s a query) |
| Vector search | 10.7 min (embedding) | 12 s |
| BM25 | 1 s | 32 s |

## What it shows

- **Vector search fails completely, as the paper predicts:** with bge-small alone, 1.9% of the relevant documents are in the top 100.
- **Recallic gets past the single-vector limit:** it finds candidates through keyword search (SQLite FTS5) and an entity index as well as the vector, so it ends up at the same level as BM25.
- **Where Recallic is ahead:** what it serves has at least one right person in the top 2 for 95.8% of questions, against 94.4% for BM25.
- **Where we lose:**
  - BM25 finds more of the pairs: recall@2 is 0.927 against Recallic's 0.901.
  - Recallic declined 13 of the 1000 questions even though every one has an answer.
  - What Recallic serves is capped below 100 memories, so its recall@100 stays at 0.946 while its full ranking reaches 0.965.
  - Ingest and queries are much slower than BM25.
- **Caveats:**
  - LIMIT is a word-matching test, and any system with keyword search does well on it. It shows that Recallic does not hit the single-vector limit, not that it beats embeddings in general.
  - The vector-search row uses bge-small, not the paper's embedders, so it is not the paper's number.
