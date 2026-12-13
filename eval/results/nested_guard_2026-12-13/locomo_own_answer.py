"""LoCoMo dev: Recallic's own (top-level) answer per question, for comparing recall.nested_guard off/on.
Run from the repo whose code is measured:  python locomo_own_answer.py LOCOMO_JSON OUT_JSON [dev|test]"""
import collections, contextlib, io, json, re, sys
sys.path[:0] = [".", "eval", "eval/benchmarks"]
import run_eval, locomo
env = run_eval.Env("st:BAAI/bge-small-en-v1.5")
from backend.api.deps import get_memory_manager, reset
from backend.brain.features import chain
reset()
with contextlib.redirect_stdout(io.StringIO()):
    mm = get_memory_manager()


def f1(a, g):
    tk = lambda x: [t for t in re.sub(r"[^a-z0-9 ]", " ", str(x).lower()).split()
                    if t not in ("a", "an", "the", "of", "to", "in", "on", "and", "her", "his", "their")]
    a, g = tk(a or ""), tk(g)
    common = sum((collections.Counter(a) & collections.Counter(g)).values())
    return 0.0 if not common else 2 * common / (len(a) + len(g))


rows = []
for sample in locomo.split_samples(json.load(open(sys.argv[1])), sys.argv[3] if len(sys.argv) > 3 else "dev"):
    user, _ = locomo.ingest(mm, sample)
    for qa in sample["qa"]:
        with contextlib.redirect_stdout(io.StringIO()):
            out = mm.retrieve(user, qa["question"], limit=10)
        a = (out.get("answer") or {}).get("text")
        rows.append({"q": qa["question"], "cat": qa["category"], "status": out["status"], "answer": a,
                     "gold": qa.get("answer"), "f1": f1(a, qa.get("answer")) if a and qa["category"] != 5 else None,
                     "nested": hasattr(chain, "nested") and chain.nested(qa["question"])})
ans = [r for r in rows if r["cat"] != 5]
summary = {"questions": len(rows), "answerable": len(ans),
           "own_answer_given": sum(1 for r in ans if r["answer"]),
           "own_answer_f1_mean_over_answerable": round(sum(r["f1"] or 0 for r in ans) / len(ans), 4),
           "adversarial_with_own_answer": sum(1 for r in rows if r["cat"] == 5 and r["answer"]),
           "status": dict(collections.Counter(r["status"] for r in rows))}
json.dump({"summary": summary, "rows": rows}, open(sys.argv[2], "w"), indent=1)
print(json.dumps(summary, indent=1))
