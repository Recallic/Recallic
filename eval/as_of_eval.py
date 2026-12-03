"""
"As of" questions (prototype 3 Dec 2026): eval/data/dev/as_of/scenarios.jsonl (dev) and eval/data/fresh/as_of (held
out, written independently of the rules by a separate agent that did not see the code).

    RECALLIC_CONFIG=<config> python eval/as_of_eval.py OUT.json [--data ...] [--embedder st:BAAI/bge-small-en-v1.5]

Each scenario stores dated first-person messages under its own user and asks 1-3 questions. The top-level answer is
scored against expected / forbidden values:
  correct   contains an expected value and none of the forbidden ones; for a question with no expected value
            (nothing on record: group no_record), a decline is correct
  wrong     contains a forbidden value (the outdated or later fact, someone else's, or an answer where none exists)
  declined  no answer although one was expected
  other     an answer with neither
Wrong answers are the number to keep at zero. No LLM is called.
"""
import argparse
import collections
import contextlib
import io
import json
import pathlib
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]


def score(answer, must, must_not):
    a = (answer or "").lower()
    must, must_not = [m.lower() for m in must], [m.lower() for m in must_not]
    if not a:
        return "correct" if not must else "declined"
    if any(x in a for x in must_not):
        return "wrong"
    if not must:
        return "wrong"  # answered although nothing is on record
    return "correct" if any(x in a for x in must) else "other"


def ts(date):
    return datetime.strptime(date, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc).timestamp()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--embedder", default="st:BAAI/bge-small-en-v1.5")
    ap.add_argument("--data", default=str(ROOT / "eval/data/dev/as_of/scenarios.jsonl"))
    args = ap.parse_args()
    import run_eval
    env = run_eval.Env(args.embedder)  # noqa: F841 (keeps the engine and storage for the run)
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    rows = []
    for i, line in enumerate(open(args.data)):
        s = json.loads(line)
        user = f"asof-{i}"
        for msg in s["messages"]:
            mm.store(user, msg["text"], timestamp=ts(msg["date"]))
        for q in s["questions"]:
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, q["q"], limit=5)
            top = (out.get("answer") or {}).get("text") if out.get("status") == "CONSISTENT" else None
            rows.append({"name": s["name"], "group": s["group"], "question": q["q"], "status": out.get("status"),
                         "answer": top, "expected": q["answer_contains_any"], "forbidden": q["answer_not_contains"],
                         "result": score(top, q["answer_contains_any"], q["answer_not_contains"])})
    summary = {}
    for g in ("as_of", "current", "unchanged", "no_record", "other_person", "all"):
        rs = [r for r in rows if g == "all" or r["group"] == g]
        summary[g] = dict(collections.Counter(r["result"] for r in rs), n=len(rs))
    json.dump({"data": str(pathlib.Path(args.data).resolve().relative_to(ROOT)), "summary": summary, "rows": rows},
              open(args.out, "w"), indent=1)
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
