"""Amendment 9: own answer on fresh set 8, arms A (default: guard on, split off), B (guard off, split off),
C (split on), per hop count, and per-question moves B->C and A->C.   python score.py SCRATCH_DIR"""
import json, re, string, sys, collections, pathlib
def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())
L = sys.argv[1]
R = pathlib.Path(__file__).parent
src = json.load(open(R.parents[1] / "data/fresh/memoryagentbench/set8.json"))
hops = {f"fresh8_sh|{i}": 1 for i in range(len(src["single_hop"]))}
hops.update({f"fresh8_mh|{i}": q.get("hops", 2) for i, q in enumerate(src["multi_hop"])})
data = json.load(open(f"{L}/mab/data.json"))
ARMS = {"A": "A_default", "B": "B_guard_off", "C": "C_split"}
tot, ms, moves = collections.Counter(), collections.defaultdict(list), {p: collections.Counter() for p in ("B->C", "A->C")}
res = {a: json.load(open(R / f"mab_set8_{d}/recallic_fact.json"))["questions"] for a, d in ARMS.items()}
for name, d in data.items():
    for i, golds in enumerate(d["answers"]):
        k = f"{name}|{i}"; h = hops[k]; g = {}
        for a in ARMS:
            r = res[a][k]; x = r.get("own_answer")
            g[a] = "declined" if not x else ("correct" if any(norm(y) in norm(x) for y in golds) else "wrong")
            tot[a, h, g[a]] += 1; ms[a, "sh" if h == 1 else "mh"].append(r["ms"])
        for p in moves:
            f, t = p.split("->")
            if g[f] != g[t]:
                moves[p][f"{h}-hop {g[f]}->{g[t]}"] += 1
out = {}
for a in ARMS:
    o = {f"{h}-hop": {k: tot[a, h, k] for k in ("correct", "wrong", "declined")} for h in (1, 2, 3)}
    o["multi-hop"] = {k: tot[a, 2, k] + tot[a, 3, k] for k in ("correct", "wrong", "declined")}
    for h in ("sh", "mh"):
        v = sorted(ms[a, h]); o[f"{h}_median_ms"] = v[len(v) // 2]
    out[ARMS[a]] = o
out["changes"] = {p: dict(sorted(c.items())) for p, c in moves.items()}
sh = lambda a: out[ARMS[a]]["1-hop"]; mh = lambda a: out[ARMS[a]]["multi-hop"]
def sh_ok(f): return sh("C")["correct"] >= sh(f)["correct"] and sh("C")["wrong"] <= sh(f)["wrong"]
out["rule1_opt_in_stands"] = sh_ok("B") and mh("C")["wrong"] <= mh("B")["wrong"]
out["rule2_default_on"] = sh_ok("A") and mh("C")["wrong"] <= mh("A")["wrong"]
print(json.dumps(out, indent=1))
json.dump(out, open(R / "own_answer_summary.json", "w"), indent=1)
