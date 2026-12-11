"""Ceiling for a splitter: perfect splits (from the generator's templates) + Recallic's own answer, no LLM.
   python oracle_run.py DATA_JSON OUT_JSON"""
import contextlib, io, json, pathlib, sys, time
ROOT = pathlib.Path("/Users/ayishikdas/Projects/recallix")
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "memoryagentbench"), str(pathlib.Path(__file__).parent)]
from answer_score import sub_em
from oracle_spans import Parser, load
T0 = 1767225600.0
data = json.load(open(sys.argv[1]))
raw = json.load(open(ROOT / "eval/data/fresh/memoryagentbench/set5.json"))
hops = {it["q"]: it["hops"] for it in raw["multi_hop"]}
P = Parser(load(5))
import run_eval
env = run_eval.Env("st:BAAI/bge-small-en-v1.5")
from backend.api.deps import get_memory_manager, reset
reset()
with contextlib.redirect_stdout(io.StringIO()):
    mm = get_memory_manager()
user = "oracle"
facts = data["fresh5_mh"]["arms"]["fact"]
for i, msg in enumerate(facts):
    with contextlib.redirect_stdout(io.StringIO()):
        mm.store(user, msg, timestamp=T0 + 60 * i)
print("stored", len(facts), flush=True)

def recall(q):
    with contextlib.redirect_stdout(io.StringIO()):
        r = mm.retrieve(user, q, limit=10, keep_on_decline=True)
    own = (r.get("answer") or {}).get("text") if r.get("status") == "CONSISTENT" else None
    return own, r.get("status"), [m.get("content") or "" for m in r.get("memories", [])][:3]

out = {}
S = data["fresh5_mh"]
t = time.time()
for qi, q in enumerate(S["questions"]):
    golds = S["answers"][qi]
    chain = P.parse(q, hops[q])[0]
    cur, steps, ans = q, [], None
    for np in chain:
        # the phrase as it stands now (earlier phrases already replaced by their answers)
        sub = np
        for s in steps:
            sub = sub.replace(s["phrase"], s["answer"])
        ask = "What is " + sub + "?"
        own, status, mems = recall(ask)
        steps.append({"phrase": sub, "ask": ask, "answer": own, "status": status, "memories": mems})
        if not own:
            break
        cur = cur.replace(sub, own)
    else:
        if not cur.endswith("?"): cur += "?"
        cur = cur[0].upper() + cur[1:]
        ans, status, mems = recall(cur)
        steps.append({"ask": cur, "answer": ans, "status": status, "memories": mems})
    res = "declined" if not ans else "correct" if sub_em(ans, golds) else "wrong"
    out[str(qi)] = {"q": q, "hops": hops[q], "gold": golds, "answer": ans, "result": res, "steps": steps}
    if (qi + 1) % 20 == 0: print(qi + 1, round(time.time() - t), flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
for h in (None, 2, 3):
    rows = [v for v in out.values() if h is None or v["hops"] == h]
    print(h or "all", len(rows), {r: sum(v["result"] == r for v in rows) for r in ("correct", "wrong", "declined")})
