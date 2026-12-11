"""Trained splitter + Recallic's own answer, no LLM, against a plain single recall.
   python model_run.py DATA_JSON MODEL_DIR OUT_JSON [margin]"""
import contextlib, io, json, pathlib, sys, time
ROOT = pathlib.Path("/Users/ayishikdas/Projects/recallix")
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "memoryagentbench"), str(ROOT / "training" / "splitter")]
import torch
from transformers import AutoTokenizer
import train_splitter as T
from answer_score import sub_em
T0 = 1767225600.0
data = json.load(open(sys.argv[1]))
margin = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
cfg = json.load(open(pathlib.Path(sys.argv[2]) / "splitter.json"))
tok = AutoTokenizer.from_pretrained(cfg["base"])
sp = T.Splitter(cfg["base"]); sp.load_state_dict(torch.load(pathlib.Path(sys.argv[2]) / "splitter.pt", map_location="cpu")); sp.eval()

def phrase(q):
    (span, m), = T.predict(sp, tok, [{"q": q}], "cpu", margin)
    return (q[span[0]:span[1]] if span else None), m

import run_eval
env = run_eval.Env("st:BAAI/bge-small-en-v1.5")
from backend.api.deps import get_memory_manager, reset
reset()
with contextlib.redirect_stdout(io.StringIO()):
    mm = get_memory_manager()
user = "splitter"
sets = sorted(data)
facts = data[sets[0]]["arms"]["fact"]
for i, msg in enumerate(facts):
    with contextlib.redirect_stdout(io.StringIO()):
        mm.store(user, msg, timestamp=T0 + 60 * i)
print("stored", len(facts), flush=True)

def recall(q):
    with contextlib.redirect_stdout(io.StringIO()):
        r = mm.retrieve(user, q, limit=10, keep_on_decline=True)
    return (r.get("answer") or {}).get("text") if r.get("status") == "CONSISTENT" else None

grade = lambda a, g: "declined" if not a else "correct" if sub_em(a, g) else "wrong"
out, t = {}, time.time()
for s in sets:
    for qi, q in enumerate(data[s]["questions"]):
        golds = data[s]["answers"][qi]
        plain = recall(q)
        cur, steps, ans = q, [], None
        for _ in range(4):
            ph, m = phrase(cur)
            if not ph:
                ans = plain if cur == q else recall(cur)
                break
            ask = "What is " + ph + "?"
            own = recall(ask)
            steps.append({"phrase": ph, "margin": round(m, 1), "answer": own})
            if not own:
                break
            cur = cur.replace(ph, own)
        out[f"{s}|{qi}"] = {"q": q, "gold": golds, "plain": plain, "plain_result": grade(plain, golds),
                            "split": ans, "split_result": grade(ans, golds), "steps": steps}
    rows = [v for k, v in out.items() if k.startswith(s + "|")]
    print(s, len(rows), {a: {r: sum(v[a + "_result"] == r for v in rows) for r in ("correct", "wrong", "declined")}
                         for a in ("plain", "split")}, "with steps", sum(bool(v["steps"]) for v in rows),
          round(time.time() - t), flush=True)
json.dump(out, open(sys.argv[3], "w"), indent=1)
