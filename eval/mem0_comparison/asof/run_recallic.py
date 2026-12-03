"""
Recallic side of PROTOCOL.md amendment 9 (facts that change over time). Repo environment, no LLM.

    python eval/mem0_comparison/asof/run_recallic.py OUT_DIR

Writes OUT_DIR/recallic.json: per question the top-10 memories as the answer model sees them ("[date] content"),
the status, and Recallic's own extractive answer.
"""
import contextlib
import io
import json
import pathlib
import sys
import time
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
import os
SETS = [ROOT / p for p in os.environ.get("ASOF_SETS", "eval/data/fresh/as_of/scenarios.jsonl,"
                                         "eval/data/fresh/as_of/scenarios2.jsonl").split(",")]


def ts(date):
    return datetime.strptime(date, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc).timestamp()


def main():
    out_dir = pathlib.Path(sys.argv[1]); out_dir.mkdir(parents=True, exist_ok=True)
    import run_eval
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    out = {}
    for si, path in enumerate(SETS):
        for i, line in enumerate(open(path)):
            s = json.loads(line)
            user = f"s{si}-{i}"
            store_ms = []
            for msg in s["messages"]:
                t0 = time.perf_counter()
                with contextlib.redirect_stdout(io.StringIO()):
                    mm.store(user, msg["text"], timestamp=ts(msg["date"]))
                store_ms.append(round((time.perf_counter() - t0) * 1000, 1))
            for qi, q in enumerate(s["questions"]):
                t0 = time.perf_counter()
                with contextlib.redirect_stdout(io.StringIO()):
                    r = mm.retrieve(user, q["q"], limit=10,
                                    keep_on_decline=bool(os.environ.get("ASOF_KEEP")))  # amendment 11: memories even on a decline
                ms = round((time.perf_counter() - t0) * 1000, 1)
                mems = [f"[{datetime.fromtimestamp(float(m.get('timestamp') or 0), timezone.utc):%Y-%m-%d}] "
                        f"{m.get('content_resolved') or m.get('content')}" for m in r.get("memories", [])]
                own = (r.get("answer") or {}).get("text") if r.get("status") == "CONSISTENT" else None
                margin = (r.get("answer") or {}).get("margin") if own else None
                out[f"{user}|{qi}"] = {"status": r.get("status"), "memories": mems[:10], "own_answer": own,
                                       "own_margin": margin,
                                       "ms": ms, "store_ms": store_ms if qi == 0 else None}
    json.dump(out, open(out_dir / "recallic.json", "w"), indent=1)
    print(f"recallic: {len(out)} questions")


if __name__ == "__main__":
    main()
