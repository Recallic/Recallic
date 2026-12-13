"""recall.nested_guard off vs on, Recallic's own answer on the public MemoryAgentBench FactConsolidation sets
(benchmark sub-EM, as eval/memoryagentbench). python score.py PREPARED_DATA_JSON"""
import collections, json, re, string, sys


def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())


data = json.load(open(sys.argv[1]))
summary, per = {}, collections.defaultdict(dict)
for arm in ("off", "on"):
    res = json.load(open(f"mab_{arm}/recallic_fact.json"))["questions"]
    tot = collections.Counter()
    for name, d in data.items():
        hop = name.split("_")[1]
        for i, golds in enumerate(d["answers"]):
            a = res.get(f"{name}|{i}", {}).get("own_answer")
            golds = golds if isinstance(golds, list) else [golds]
            r = "declined" if not a else "correct" if any(norm(g) in norm(a) for g in golds) else "wrong"
            tot[name, r] += 1
            tot[hop, r] += 1
            per[f"{name}|{i}"][arm] = (r, a, d["questions"][i], golds)
    summary[arm] = {f"{h}_{k}": v for (h, k), v in sorted(tot.items())}
changes = collections.Counter(); changed = []
for k, v in sorted(per.items()):
    b, a = v["off"], v["on"]
    if b[0] != a[0] or b[1] != a[1]:
        changes[f"{k.split('_')[1]}: {b[0]} -> {a[0]}"] += 1
        changed.append({"id": k, "q": b[2], "gold": b[3], "off": b[1], "on": a[1], "change": f"{b[0]} -> {a[0]}"})
json.dump({"summary": summary, "changes": dict(changes), "changed": changed}, open("summary.json", "w"), indent=1)
for arm, s in summary.items():
    for h in ("sh", "mh"):
        print(arm, h, s.get(f"{h}_correct", 0), s.get(f"{h}_wrong", 0), s.get(f"{h}_declined", 0))
print(json.dumps(dict(changes), indent=1))
