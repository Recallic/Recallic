# recallic-engine

Recallic's memory pipeline inside your own Python process: no server, no Docker, no vector engine, no torch.
Usually installed through the client: `pip install "recallic[local]"`.

```python
from recallic import LocalMemory

mem = LocalMemory("./recallic-data")       # a folder; created on first use
mem.store("I moved to Pune last month.")
mem.recall("Where do I live?")
mem.update(1, "I moved to Nagpur last month.")   # by memory id; keeps the original time
mem.delete(2)
```

The same pipeline as the Recallic server (facts, dates, answer check, re-ranking, deletion receipts), with no LLM
calls. On first use it downloads three small models (about 700 MB in all) from the Hugging Face Hub and runs them with
ONNX Runtime on the CPU (`mem.warm_up()` loads the two that every recall needs ahead of time). If torch is installed, it
is used instead (faster on a GPU). A few processes on one machine can share a data folder, and one process can open
several folders. For many users or several machines, run the server.

Optional, off by default: set `RECALLIC_SPLIT=1` to answer nested questions ("Where was the head coach of Arsenal
born?") one lookup at a time. It uses a fourth small model,
[Recallic/question-splitter](https://huggingface.co/Recallic/question-splitter) (133 MB, downloaded on first use, no
LLM). On a blind test worded by a different kind of model (180 questions), against the default it gave 89 more correct
answers and 3 more wrong ones (multi-hop correct 1 -> 85 of 120; single-hop wrong 4 -> 6 of 60, from possessives
read as nested), so it stays off by default
([results](https://github.com/Recallic/Recallic/blob/main/eval/results/splitter_set8_2026-12-15/README.md)).

Licence: Functional Source License 1.1, ALv2 Future License (FSL-1.1-ALv2): use it for anything except offering it,
or something substantially similar, as a competing commercial product or service; each version becomes Apache 2.0
two years after release. The client SDK `recallic` is Apache 2.0. Model licences: bge-small-en-v1.5 (MIT),
ms-marco-MiniLM-L-6-v2 (Apache 2.0), roberta-base-squad2 by deepset (CC BY 4.0).

Website: https://www.recallic.com
