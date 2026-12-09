"""Replay every non-correct as-of case and sort it by cause (dev diagnosis, no code changes)."""
import sys, json, contextlib, io, pathlib, re, collections
ROOT = pathlib.Path("/Users/ayishikdas/Projects/recallix"); sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
import run_eval, as_of_eval
from datetime import datetime, timezone
env = run_eval.Env("st:BAAI/bge-small-en-v1.5")
from backend.api.deps import get_memory_manager, reset
from backend.brain.features import as_of
reset()
with contextlib.redirect_stdout(io.StringIO()):
    mm = get_memory_manager()

S = pathlib.Path(__file__).parent
FILES = {"set8": "eval/data/fresh/as_of/scenarios8.jsonl", "set9": "eval/data/fresh/as_of/scenarios9.jsonl",
         "fut": "eval/data/dev/as_of/scenarios_future.jsonl", "fut2": "eval/data/dev/as_of/scenarios_future2.jsonl",
         "rq": "eval/data/dev/as_of/scenarios_relative_q.jsonl"}
cases = json.load(open(S / "reader_cases.json"))
want = collections.defaultdict(list)
for k, name, q, res, ans, exp in cases:
    want[(k, name)].append((q, res, ans))
run_start = datetime.now(timezone.utc)
out = []
for k, path in FILES.items():
    for i, line in enumerate(open(ROOT / path)):
        s = json.loads(line)
        if (k, s["name"]) not in want:
            continue
        user = f"diag-{k}-{i}"
        msgs = []
        for msg in s["messages"]:
            t, w = as_of_eval.said(msg, run_start)
            mm.store(user, t, timestamp=w)
            msgs.append({"text": t, "said": w, "eff": as_of.effective_time({"content": t, "timestamp": w})})
        qs = {q["q"]: q for q in s["questions"]}
        for q, res, ans in want[(k, s["name"])]:
            spec = qs[q]
            with contextlib.redirect_stdout(io.StringIO()):
                r = mm.retrieve(user, q, limit=10, keep_on_decline=True)
            parsed = as_of.parse(q, run_start.timestamp())
            exp = [e.lower() for e in spec["answer_contains_any"]]
            forb = [e.lower() for e in spec["answer_not_contains"]]
            has = lambda text, words: any(w in (text or "").lower() for w in words)
            mems = [{"content": m.get("content"), "answer": m.get("answer"), "margin": m.get("answer_margin"),
                     "truth": m.get("truth_status")} for m in (r.get("memories") or [])]
            # the message(s) holding the expected value, and whether they come back
            exp_msgs = [m for m in msgs if exp and has(m["text"], exp)]
            exp_back = [m for m in mems if exp and has(m["content"], exp)]
            at = (parsed or {}).get("at")
            out.append({"set": k, "name": s["name"], "group": s["group"], "q": q, "result": res, "answer": ans,
                        "expected": spec["answer_contains_any"], "forbidden": spec["answer_not_contains"],
                        "status": r.get("status"), "reason": (r.get("receipt") or {}).get("reason"),
                        "parsed_at": datetime.fromtimestamp(at, tz=timezone.utc).strftime("%Y-%m-%d") if at else None,
                        "parsed": {kk: vv for kk, vv in (parsed or {}).items() if kk != "at"},
                        "messages": [{"text": m["text"][:160],
                                      "said": datetime.fromtimestamp(m["said"], tz=timezone.utc).strftime("%Y-%m-%d"),
                                      "eff": datetime.fromtimestamp(m["eff"], tz=timezone.utc).strftime("%Y-%m-%d")}
                                     for m in msgs],
                        "exp_in_messages": len(exp_msgs), "exp_retrieved": len(exp_back),
                        "exp_margins": [m["margin"] for m in exp_back], "exp_answers": [m["answer"] for m in exp_back],
                        "top": mems[:4]})
json.dump(out, open(S / "reader_diag.json", "w"), indent=1, default=str)
print(len(out), "cases written")
