"""recall.split variants through the real recall path. python variants.py DATA_JSON MODEL_DIR OUT_JSON name=k:v,k:v ..."""
import contextlib, io, json, pathlib, sys, time
ROOT = pathlib.Path("/Users/ayishikdas/Projects/recallix")
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "memoryagentbench")]
from answer_score import sub_em
T0 = 1767225600.0
data = json.load(open(sys.argv[1]))
import run_eval
env = run_eval.Env("st:BAAI/bge-small-en-v1.5")
from backend import settings
from backend.api.deps import get_memory_manager, reset
reset()
with contextlib.redirect_stdout(io.StringIO()):
    mm = get_memory_manager()
sets = sorted(data)
facts = data[sets[0]]["arms"]["fact"]
for i, msg in enumerate(facts):
    with contextlib.redirect_stdout(io.StringIO()):
        mm.store("v", msg, timestamp=T0 + 60 * i)
print("stored", len(facts), flush=True)
base = dict(settings.config()["recall"]["split"]); base["model"] = sys.argv[2]
out = {}
def val(x):
    try: return json.loads(x)
    except Exception: return x
for spec in ["off=enabled:false"] + sys.argv[4:]:
    name, kv = spec.split("=", 1)
    cfg = dict(base, enabled=True); cfg.update({k: val(v) for k, v in (p.split(":", 1) for p in kv.split(",") if p)})
    settings.config()["recall"]["split"] = cfg
    out[name] = {}
    for s in sets:
        t = time.time(); rows = {}
        for qi, q in enumerate(data[s]["questions"]):
            with contextlib.redirect_stdout(io.StringIO()):
                r = mm.retrieve("v", q, limit=10, keep_on_decline=True)
            a = (r.get("answer") or {}).get("text") if r.get("status") == "CONSISTENT" else None
            g = "declined" if not a else "correct" if sub_em(a, data[s]["answers"][qi]) else "wrong"
            rows[qi] = {"q": q, "gold": data[s]["answers"][qi], "answer": a, "result": g,
                        "chain": ((r.get("debug") or {}).get("answer_check") or {}).get("chain")}
        out[name][s] = rows
        print(name, s, {k: sum(v["result"] == k for v in rows.values()) for k in ("correct", "wrong", "declined")},
              "ms/q", round(1000 * (time.time() - t) / len(rows)), flush=True)
    json.dump(out, open(sys.argv[3], "w"), indent=1)
