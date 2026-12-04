"""
MemoryAgentBench FactConsolidation (PROTOCOL.md): builds the three arms' messages and the questions.

    uvx --with pyarrow --with tiktoken --with nltk python eval/memoryagentbench/prepare.py PARQUET OUT_DIR

PARQUET = data/Conflict_Resolution-00000-of-00001.parquet from ai-hyz/MemoryAgentBench.
Writes OUT_DIR/data.json: {set: {"questions": [...], "answers": [...], "arms": {arm: [message, ...]}}}.
The chunker is copied from MemoryAgentBench utils/eval_other_utils.py (MIT, commit 538026089d1a).
"""
import json
import pathlib
import sys

import nltk
import pyarrow.parquet as pq
import tiktoken

SETS = ("factconsolidation_sh_262k", "factconsolidation_mh_262k")


def chunk_text_into_sentences(text, model_name="gpt-4o-mini", chunk_size=4096):  # MemoryAgentBench, verbatim logic
    nltk.download("punkt", quiet=True)
    nltk.download("punkt_tab", quiet=True)
    try:
        encoding = tiktoken.encoding_for_model(model_name)
    except KeyError:
        encoding = tiktoken.encoding_for_model("gpt-4o-mini")
    sentences = nltk.sent_tokenize(text)
    text_chunks, current, count = [], [], 0
    for sentence in sentences:
        n = len(encoding.encode(sentence, allowed_special={"<|endoftext|>"}))
        if count + n > chunk_size:
            text_chunks.append(" ".join(current))
            current, count = [sentence], n
        else:
            current.append(sentence)
            count += n
    if current:
        text_chunks.append(" ".join(current))
    return text_chunks


def main():
    rows = {r["metadata"]["source"]: r for r in pq.read_table(sys.argv[1]).to_pylist()}
    out_dir = pathlib.Path(sys.argv[2]); out_dir.mkdir(parents=True, exist_ok=True)
    data = {}
    for name in SETS:
        r = rows[name]
        ctx = r["context"]
        facts = [ln.strip() for ln in ctx.split("\n")[1:] if ln.strip()]  # line 0 is "Here is a list of facts:"
        data[name] = {"questions": r["questions"], "answers": r["answers"],
                      "arms": {"chunk4096": chunk_text_into_sentences(ctx, chunk_size=4096),
                               "chunk512": chunk_text_into_sentences(ctx, chunk_size=512),
                               "fact": facts}}
        print(name, {k: len(v) for k, v in data[name]["arms"].items()}, len(r["questions"]))
    same = rows[SETS[0]]["context"] == rows[SETS[1]]["context"]
    print("sh and mh share one context:", same)
    json.dump(data, open(out_dir / "data.json", "w"))


if __name__ == "__main__":
    main()
