"""Recover the nesting of a generated question from the generator's own templates: innermost noun phrase first."""
import importlib.util, pathlib, re, sys
ROOT = pathlib.Path("/Users/ayishikdas/Projects/recallix")

def load(n=5):
    p = ROOT / "eval/data/fresh/memoryagentbench" / f"generate{n}.py"
    spec = importlib.util.spec_from_file_location(f"gen{n}", p); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m

def rx(t):
    out = re.escape(t).replace(re.escape("{x}'s"), "(?P<x>.+?)(?:'s|(?<=s)')").replace(re.escape("{x}"), "(?P<x>.+)")
    return re.compile("^" + out + "$")

class Parser:
    def __init__(self, gen):
        self.names = set(gen.DISP.values()) | {re.sub(r"^the ", "", n) for n in gen.DISP.values()} | {"the " + n for n in gen.DISP.values()}
        self.np = [rx(t) for t in sorted({t for v in gen.REL.values() for t in v["np"]})]
        self.q = [rx(t) for t in sorted({t for v in gen.REL.values() for t in v["q"]})]
    def nps(self, text, depth):
        """Chains of nested noun phrases, outermost first, exactly `depth` deep, ending at a name."""
        if depth == 0:
            return [[]] if text in self.names else []
        out = []
        for r in self.np:
            m = r.match(text)
            if m:
                out += [[text] + rest for rest in self.nps(m.group("x"), depth - 1)]
        return out
    def parse(self, q, hops):
        cands = []
        for v in {q, q[0].lower() + q[1:]}:
            for r in self.q:
                m = r.match(v)
                if m:
                    cands += self.nps(m.group("x"), hops - 1)
            m = re.match(r"^(?:[Ww]ho|[Ww]hat) is (.+)\?$", v)
            if m:
                cands += [c[1:] for c in self.nps(m.group(1), hops)]
        cands = [c for c in cands if all(x in q for x in c)]
        uniq = {tuple(c) for c in cands}
        out = [list(reversed(c)) for c in uniq]   # innermost first
        if len(out) > 1:                             # "the R of X's Y": the generator binds the possessive first
            tight = [c for c in out if c and re.search(r"(?:'s|s')", c[0])]
            out = tight or out
        return out

if __name__ == "__main__":
    import json
    gen = load(5); P = Parser(gen)
    d = json.load(open(ROOT / "eval/data/fresh/memoryagentbench/set5.json"))
    bad = amb = 0
    for it in d["multi_hop"]:
        c = P.parse(it["q"], it["hops"])
        if not c: bad += 1; print("NO PARSE", it["hops"], it["q"])
        elif len(c) > 1: amb += 1; print("AMBIG", it["q"], c)
    print("multi", len(d["multi_hop"]), "no parse", bad, "ambiguous", amb)
    for it in d["multi_hop"][:6]: print(it["q"], "->", P.parse(it["q"], it["hops"]))
