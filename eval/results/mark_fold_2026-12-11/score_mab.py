"""Recallic's own answer (no LLM) on the fresh MemoryAgentBench sets: correct / wrong / declined, benchmark sub-EM."""
import json, re, string, sys, collections
def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())
S, OUT = sys.argv[1], sys.argv[2]
rows = {}
for arm in ("off", "on"):
    tot = collections.Counter()
    for n in (1, 2, 3, 4):
        data = json.load(open(f"{S}/mab/set{n}/data.json"))
        res = json.load(open(f"{OUT}/mab_set{n}_{arm}/recallic_fact.json"))["questions"]
        for name, d in data.items():
            hop = name.rsplit("_", 1)[1]
            for i, golds in enumerate(d["answers"]):
                r = res.get(f"{name}|{i}", {})
                a = r.get("own_answer")
                if not a:
                    tot[hop, "declined"] += 1
                elif any(norm(g) in norm(a) for g in (golds if isinstance(golds, list) else [golds])):
                    tot[hop, "correct"] += 1
                else:
                    tot[hop, "wrong"] += 1
    rows[arm] = {f"{h}_{k}": v for (h, k), v in sorted(tot.items())}
print(json.dumps(rows, indent=1))
json.dump(rows, open(f"{OUT}/mab_own_answer_summary.json", "w"), indent=1)
