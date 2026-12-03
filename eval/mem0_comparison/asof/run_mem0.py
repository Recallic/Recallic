"""
Mem0 side of PROTOCOL.md amendment 9. Mem0 environment (mem0ai 2.2.1).

    python eval/mem0_comparison/asof/run_mem0.py OUT_DIR LEDGER

Each scenario is its own user; each message one add() of "[YYYY-MM-DD] message" (OSS Mem0 has no timestamp).
Writes OUT_DIR/mem0.json (resumable per scenario).
"""
import json
import os
import pathlib
import sys
import time

os.environ.setdefault("MEM0_TELEMETRY", "False")
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import budget  # noqa: E402

import os
SETS = [ROOT / p for p in os.environ.get("ASOF_SETS", "eval/data/fresh/as_of/scenarios.jsonl,"
                                         "eval/data/fresh/as_of/scenarios2.jsonl").split(",")]


def main():
    out_dir, ledger_path = pathlib.Path(sys.argv[1]), sys.argv[2]
    ledger = budget.install(ledger_path)
    from mem0 import Memory
    base = out_dir / "mem0_store"; base.mkdir(parents=True, exist_ok=True)
    m = Memory.from_config({
        "llm": {"provider": "openai", "config": {"model": "gpt-4o-mini"}},
        "embedder": {"provider": "openai", "config": {"model": "text-embedding-3-small"}},
        "vector_store": {"provider": "qdrant", "config": {"collection_name": "asof", "path": str(base / "qdrant"),
                                                          "embedding_model_dims": 1536}},
        "history_db_path": str(base / "history.db"),
    })
    path = out_dir / "mem0.json"
    out = json.load(open(path)) if path.exists() else {}
    for si, p in enumerate(SETS):
        for i, line in enumerate(open(p)):
            s = json.loads(line)
            user = f"s{si}-{i}"
            if f"{user}|0" in out:
                continue
            store_ms, errors = [], 0
            budget.PURPOSE["value"] = "mem0-store"
            for msg in s["messages"]:
                t0 = time.perf_counter()
                try:
                    m.add([{"role": "user", "content": f"[{msg['date']}] {msg['text']}"}], user_id=user)
                except budget.BudgetExceeded:
                    raise
                except Exception as e:
                    if "budget stop" in str(e):
                        raise
                    errors += 1; print(f"add error {user}: {type(e).__name__}: {str(e)[:100]}")
                store_ms.append(round((time.perf_counter() - t0) * 1000, 1))
            budget.PURPOSE["value"] = "mem0-search"
            for qi, q in enumerate(s["questions"]):
                t0 = time.perf_counter()
                res = m.search(q["q"], filters={"user_id": user}, top_k=10)
                hits = res.get("results", res) if isinstance(res, dict) else res
                out[f"{user}|{qi}"] = {"memories": [h.get("memory", "") for h in hits][:10],
                                       "ms": round((time.perf_counter() - t0) * 1000, 1),
                                       "store_ms": store_ms if qi == 0 else None, "store_errors": errors}
            json.dump(out, open(path, "w"), indent=1)
            print(f"{user}: done, spent ${ledger.spent():.3f}", flush=True)
    print(f"mem0: {len(out)} questions, spent ${ledger.spent():.3f}")


if __name__ == "__main__":
    main()
