import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from oracle_spans import Parser, load, ROOT
out = []
for n in (1, 2, 3, 4, 5):
    d = json.load(open(ROOT / f"eval/data/fresh/memoryagentbench/set{n if n > 1 else 1}.json")) if n > 1 else json.load(open(ROOT / "eval/data/fresh/memoryagentbench/set1.json"))
    for it in d.get("single_hop", []):
        out.append({"q": it["q"], "start": -1, "end": -1, "span": None, "depth": 1, "kind": f"set{n}_sh"})
    try:
        if n != 5: continue
        P = Parser(load(5))
    except Exception as e:
        print("set", n, "no parser:", type(e).__name__, e); continue
    ok = 0
    for it in d.get("multi_hop", []):
        c = P.parse(it["q"], it.get("hops", 2))
        if len(c) != 1: continue
        sp = c[0][0]
        if it["q"].count(sp) != 1: continue
        a = it["q"].index(sp); ok += 1
        out.append({"q": it["q"], "start": a, "end": a + len(sp), "span": sp, "depth": it.get("hops", 2), "kind": f"set{n}_mh"})
    print("set", n, "multi-hop with a clear phrase", ok, "of", len(d.get("multi_hop", [])))
with open(sys.argv[1], "w") as f:
    for r in out: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(out), "rows")
