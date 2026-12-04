"""
MemoryAgentBench FactConsolidation (PROTOCOL.md), Recallic side. Repo environment, no LLM.

    python eval/memoryagentbench/run_recallic.py DATA_JSON OUT_DIR [arm ...]

Stores each arm's messages in order (one user per arm; sh and mh share the context) and recalls the top 10 for every
question. Writes OUT_DIR/recallic_<arm>.json: per question the memories (text as stored, rank order), status,
Recallic's own answer, and timings.
"""
import contextlib
import io
import json
import pathlib
import re
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
T0 = 1767225600.0  # 2026-01-01 UTC; message i is stored at T0 + 60 * i (order only; dates are not shown to the AI)


def query_of(question):
    return question  # the benchmark's retrieval query is the text after "Now Answer the Question:", i.e. this


def main():
    data = json.load(open(sys.argv[1]))
    out_dir = pathlib.Path(sys.argv[2]); out_dir.mkdir(parents=True, exist_ok=True)
    arms = sys.argv[3:] or ["chunk4096", "chunk512", "fact"]
    import run_eval
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    sets = list(data)
    for arm in arms:
        out = {"store_ms_median": {}, "n_messages": {}, "questions": {}}
        groups = {}  # sets that share one context (sh and mh of the same length) are stored once
        for s in sets:
            groups.setdefault(json.dumps(data[s]["arms"][arm][:3]) + str(len(data[s]["arms"][arm])), []).append(s)
        for gi, group in enumerate(groups.values()):
            user = f"mab-{arm}-{gi}"
            messages = data[group[0]]["arms"][arm]
            assert all(data[s]["arms"][arm] == messages for s in group)
            store_ms = []
            for i, msg in enumerate(messages):
                t = time.perf_counter()
                with contextlib.redirect_stdout(io.StringIO()):
                    mm.store(user, msg, timestamp=T0 + 60 * i)
                store_ms.append((time.perf_counter() - t) * 1000)
            print(f"{arm} {group}: stored {len(messages)} in {sum(store_ms) / 1000:.0f} s", flush=True)
            for s in group:
                out["store_ms_median"][s] = round(statistics.median(store_ms), 1)
                out["n_messages"][s] = len(messages)
                for qi, q in enumerate(data[s]["questions"]):
                    t = time.perf_counter()
                    with contextlib.redirect_stdout(io.StringIO()):
                        r = mm.retrieve(user, query_of(q), limit=10, keep_on_decline=True)
                    ms = round((time.perf_counter() - t) * 1000, 1)
                    mems = [m.get("content") or "" for m in r.get("memories", [])][:10]
                    own = (r.get("answer") or {}).get("text") if r.get("status") == "CONSISTENT" else None
                    out["questions"][f"{s}|{qi}"] = {"status": r.get("status"), "memories": mems, "own_answer": own,
                                                     "ms": ms}
        json.dump(out, open(out_dir / f"recallic_{arm}.json", "w"), indent=1)
        # free diagnostic (PROTOCOL.md): single-hop, does a retrieved memory contain the gold answer?
        norm = lambda x: " ".join(re.sub(r"\b(a|an|the)\b", " ",
                                         "".join(c for c in x.lower() if c.isalnum() or c.isspace())).split())
        for sh in [s for s in sets if "_sh_" in s]:
            hit = sum(any(norm(a) in norm(m) for a in data[sh]["answers"][qi]
                          for m in out["questions"][f"{sh}|{qi}"]["memories"]) for qi in range(len(data[sh]["questions"])))
            print(f"{arm} {sh}: gold answer in top 10: {hit} / {len(data[sh]['questions'])}", flush=True)
        print(f"{arm}: recall median {statistics.median(v['ms'] for v in out['questions'].values()):.0f} ms", flush=True)


if __name__ == "__main__":
    main()
