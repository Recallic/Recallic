"""Amendment 6: own answer on fresh set 5, chain on vs off, per hop count."""
import json, re, string, sys, collections
def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())
L = "/private/tmp/claude-501/-Users-ayishikdas-Projects-recallix/817f4239-91dd-4505-90f8-b66051b326da/scratchpad/set5"
R = "/Users/ayishikdas/Projects/recallix/eval/results/chain_set5_2026-12-11"
src = json.load(open("/Users/ayishikdas/Projects/recallix/eval/data/fresh/memoryagentbench/set5.json"))
hops = {f"fresh5_sh|{i}": 1 for i in range(len(src["single_hop"]))}
hops.update({f"fresh5_mh|{i}": q.get("hops", 2) for i, q in enumerate(src["multi_hop"])})
data = json.load(open(f"{L}/mab/data.json"))
tot, ms, moves = collections.Counter(), collections.defaultdict(list), collections.Counter()
res = {a: json.load(open(f"{R}/mab_set5_{a}/recallic_fact.json"))["questions"] for a in ("on", "off")}
for name, d in data.items():
    for i, golds in enumerate(d["answers"]):
        k = f"{name}|{i}"; h = hops[k]; g = {}
        for a in ("on", "off"):
            r = res[a][k]; x = r.get("own_answer")
            g[a] = "declined" if not x else ("correct" if any(norm(y) in norm(x) for y in golds) else "wrong")
            tot[a, h, g[a]] += 1; ms[a, "sh" if h == 1 else "mh"].append(r["ms"])
        if g["on"] != g["off"]:
            moves[f"{h}-hop {g['off']}->{g['on']}"] += 1
out = {a: {f"{h}-hop": {k: tot[a, h, k] for k in ("correct", "wrong", "declined")} for h in (1, 2, 3)} for a in ("off", "on")}
for a in ("off", "on"):
    for h in ("sh", "mh"):
        v = sorted(ms[a, h]); out[a][f"{h}_median_ms"] = v[len(v) // 2]
out["changes_off_to_on"] = dict(sorted(moves.items()))
print(json.dumps(out, indent=1))
json.dump(out, open(f"{R}/own_answer_summary.json", "w"), indent=1)
