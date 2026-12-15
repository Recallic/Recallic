"""Detector only: current chain.nested vs cand.nested_new on fresh_questions2.json, by kind and style."""
import json, sys, pathlib, collections
R = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R.parents[2]))
import cand3 as cand
from backend.brain.features import chain
qs = json.load(open(R / "fresh_questions2.json"))
c = collections.Counter()
for x in qs:
    g = (x["kind"], x["style"]); c[g, "n"] += 1
    c[g, "current"] += chain.nested(x["q"]); c[g, "candidate"] += cand.nested_new(x["q"])
out = {f"{k}/{s}": {m: c[(k, s), m] for m in ("n", "current", "candidate")}
       for k in ("one_step", "nested") for s in ("plain", "opening")}
tot = lambda k, m: sum(v[m] for g, v in out.items() if g.startswith(k + "/"))
out["rule_one_step_flagged_falls"] = tot("one_step", "candidate") < tot("one_step", "current")
out["rule_nested_flagged_does_not_fall"] = tot("nested", "candidate") >= tot("nested", "current")
out["applied"] = out["rule_one_step_flagged_falls"] and out["rule_nested_flagged_does_not_fall"]
print(json.dumps(out, indent=1)); json.dump(out, open(R / "summary_round2.json", "w"), indent=1)
