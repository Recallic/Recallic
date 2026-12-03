# Embedded mode (3 Dec 2026; released as `recallic[local]`)

`pip install` + `LocalMemory("./data")`: Recallic in the caller's process, with no server, no Docker, no C++ engine
and, optionally, no torch.

- `backend/utils/local_engine.py`: in-process vector index speaking the engine protocol (exact cosine search per
  user). Switched on with `engine.mode: embedded` / `RECALLIC_ENGINE=embedded`; SQLite stays the source of truth.
- `backend/embedded.py`: `LocalMemory(path)` with store / store_many / recall / delete / export (the API's `data`).
- `backend/brain/models/onnx_runtime.py`: the embedder, re-ranker and answer-check reader through onnxruntime
  (`models.runtime: onnx | auto`); `backend/tools/export_onnx.py` exports them once (optimum, export time only).

## Same answers

| Check | Result |
|---|---|
| In-process index vs the brute-force engine every benchmark used | same top 50 ids and scores (`tests/test_embedded.py`) |
| Embeddings, 300 LoCoMo turns | cosine 1.000000; same top 10 for 60 of 60 questions |
| Re-ranker scores, 300 pairs | max difference 0.00001, rank correlation 1.0 |
| Answer check, 400 question/memory pairs | same answer/decline decision 400 of 400 (7 differing spans were all far below the threshold) |
| LoCoMo dev, ONNX re-ranker + reader (`locomo_dev_onnx.json`) | identical to `ranking/locomo_dev_c100.json`: recall@10 0.673 in every category, 33/762 wrongly declined, 69/237 trick declined |

## Size and speed

| | torch | ONNX |
|---|---|---|
| Runtime package | torch 598 MB | onnxruntime 81 MB |
| Whole environment (requirements + model runtime) | (with torch) | 237 MB, no torch |
| Re-ranker, 100 pairs, Apple M-series | 283 ms (GPU, mps) | 469 ms (CPU) |
| LoCoMo dev total recall time | 511 s | 1,434 s (partly overlapping other runs; CPU only) |

CoreML acceleration fails on these models; an 8-bit re-ranker changes the top 10 (rejected). On a CPU-only machine
ONNX and torch are comparable (embedder and reader faster, re-ranker slower). Hence `models.runtime: auto`: torch
when installed, ONNX otherwise; `LocalMemory` uses auto.

## End to end without torch

A fresh environment with `requirements.txt` + onnxruntime + transformers (no torch, no sentence-transformers):
LocalMemory stored three messages and answered "Where do I live?" Pune, "What am I allergic to?" peanuts,
"Where do I work?" Zoho (the update), and declined "What is my dentist's name?". Warm recalls 42-71 ms; 4.9 s in
total including model loading; torch never imported.

## Packaged (3 Dec 2026, night): `pip install "recallic[local]"`

`recallic-engine` 0.1.0 (FSL, built by `packaging/engine/build.py`) carries the pipeline; `recallic[local]` installs it and
`from recallic import LocalMemory` imports it. On first use the three models download from the Hugging Face Hub, pinned
to a revision: the embedder and re-ranker as their authors' own ONNX files (checked identical to our exports), the
reader as our export (`Recallic/roberta-base-squad2-onnx`, same weights, CC BY 4.0).

Installed from PyPI into a fresh Python 3.11 environment on an Apple M-series Mac, no torch (`package_2026-12-03.json`):
225 MB environment, 690 MB of models downloaded once (first start 29 s), then 0.9 s to start, 5.7 ms median to store a
message, 23.8 ms median to recall; answers Pune / peanuts / Zoho (after "I joined Zoho") / Kavya / Honda City, and declines
the dentist question. One process per data folder.
