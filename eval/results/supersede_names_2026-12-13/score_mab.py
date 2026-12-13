"""Recallic's own answer (no LLM) on fresh MemoryAgentBench sets 1-5, before vs after: correct / wrong / declined
(benchmark sub-EM), plus every question whose result changed.  python score_mab.py PREPARED_DIR OUT_DIR"""
import collections, json, re, string, sys


def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())


S, OUT = sys.argv[1], sys.argv[2]
summary, per = {}, collections.defaultdict(dict)
for arm in ("before", "after"):
    tot = collections.Counter()
    for n in (1, 2, 3, 4, 5):
        data = json.load(open(f"{S}/mab/set{n}/data.json"))
        res = json.load(open(f"{OUT}/mab_set{n}_{arm}/recallic_fact.json"))["questions"]
        for name, d in data.items():
            hop = name.rsplit("_", 1)[1]
            for i, golds in enumerate(d["answers"]):
                a = res.get(f"{name}|{i}", {}).get("own_answer")
                golds = golds if isinstance(golds, list) else [golds]
                r = "declined" if not a else "correct" if any(norm(g) in norm(a) for g in golds) else "wrong"
                tot[f"set{n}_{hop}", r] += 1
                tot[hop, r] += 1
                per[f"{name}|{i}"][arm] = (r, a, d["questions"][i], golds)
    summary[arm] = {f"{h}_{k}": v for (h, k), v in sorted(tot.items())}
changes = collections.Counter()
changed = []
for k, v in sorted(per.items()):
    b, a = v["before"], v["after"]
    if b[0] != a[0] or b[1] != a[1]:
        changes[f"{b[0]} -> {a[0]}"] += 1
        changed.append({"id": k, "q": b[2], "gold": b[3], "before": b[1], "after": a[1], "change": f"{b[0]} -> {a[0]}"})
out = {"summary": summary, "changes": dict(changes), "changed": changed}
json.dump(out, open(f"{OUT}/mab_own_answer_summary.json", "w"), indent=1)
print(json.dumps({"summary": summary, "changes": dict(changes)}, indent=1))
