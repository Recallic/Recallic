"""Own answer (no LLM): current config (mark_fold on arm) vs recall.chain on. Per question changes too."""
import json, re, string, sys, collections
def norm(t):
    t = "".join(ch for ch in t.lower() if ch not in string.punctuation)
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())
S = "/private/tmp/claude-501/-Users-ayishikdas-Projects-recallix/817f4239-91dd-4505-90f8-b66051b326da/scratchpad/evals"
R = "/Users/ayishikdas/Projects/recallix/eval/results"
arms = {"current": R + "/mark_fold_2026-12-11/mab_set{n}_on", "chain": R + "/chain_2026-12-11/mab_set{n}_chain"}
tot, moves, ms = collections.Counter(), collections.Counter(), collections.defaultdict(list)
for n in (1, 2, 3, 4):
    data = json.load(open(f"{S}/mab/set{n}/data.json"))
    res = {a: json.load(open(p.format(n=n) + "/recallic_fact.json"))["questions"] for a, p in arms.items()}
    for name, d in data.items():
        hop = name.rsplit("_", 1)[1]
        for i, golds in enumerate(d["answers"]):
            g = {}
            for a in arms:
                r = res[a].get(f"{name}|{i}", {})
                x = r.get("own_answer")
                g[a] = "declined" if not x else ("correct" if any(norm(y) in norm(x) for y in golds) else "wrong")
                tot[a, hop, g[a]] += 1
                ms[a, hop].append(r.get("ms", 0))
            if g["current"] != g["chain"]:
                moves[hop, g["current"] + "->" + g["chain"]] += 1
out = {a: {h: {k: tot[a, h, k] for k in ("correct", "wrong", "declined")} for h in ("sh", "mh")} for a in arms}
for a in arms:
    for h in ("sh", "mh"):
        v = sorted(ms[a, h]); out[a][h]["median_ms"] = v[len(v) // 2]
out["changes"] = {f"{h} {k}": v for (h, k), v in sorted(moves.items())}
print(json.dumps(out, indent=1))
if len(sys.argv) > 1:
    json.dump(out, open(sys.argv[1], "w"), indent=1)
