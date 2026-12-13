"""recall.nested_guard off vs on, Recallic's own answer on fresh MemoryAgentBench sets 1-7 (benchmark sub-EM).
Off for sets 1-5 is the supersede run's "after" arm (same code, eval/results/supersede_names_2026-12-13).
python score_mab.py PREPARED_DIR"""
import collections, json, re, string, sys


def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())


S = sys.argv[1]
def off_dir(n):
    return f"../supersede_names_2026-12-13/mab_set{n}_after" if n <= 5 else f"mab_set{n}_off"
summary, per = {}, collections.defaultdict(dict)
for arm in ("off", "on"):
    tot = collections.Counter()
    for n in range(1, 8):
        data = json.load(open(f"{S}/mab/set{n}/data.json"))
        res = json.load(open(f"{off_dir(n) if arm == 'off' else f'mab_set{n}_on'}/recallic_fact.json"))["questions"]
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
    b, a = v["off"], v["on"]
    if b[0] != a[0] or b[1] != a[1]:
        hop = k.split("|")[0].rsplit("_", 1)[1]
        changes[f"{hop}: {b[0]} -> {a[0]}"] += 1
        changed.append({"id": k, "q": b[2], "gold": b[3], "off": b[1], "on": a[1], "change": f"{b[0]} -> {a[0]}"})
json.dump({"summary": summary, "changes": dict(changes), "changed": changed},
          open("mab_own_answer_summary.json", "w"), indent=1)
for arm in summary:
    s = summary[arm]
    print(arm, "sh", s.get("sh_correct"), s.get("sh_wrong"), s.get("sh_declined"), "| mh", s.get("mh_correct"), s.get("mh_wrong"), s.get("mh_declined"))
print(json.dumps(dict(changes), indent=1))
