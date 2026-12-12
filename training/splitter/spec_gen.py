"""
More training questions for the splitter, built from relation spec files (training/splitter/specs/*.txt) instead of
generate.py's own tables: fresh set 6's wordings (development data since 12 Dec 2026) and wordings written by Gemini.

Spec lines:  T type noun | E type name; name; ... (or "E name; ..." after its T line) | @ [id] subject object |
             N noun phrase with {s} | Q question with {s}

A question is one sentence ("Who founded the company that makes {x}?") or an opening sentence and a question that
points back at it ("Start with the company that makes {x}. Who founded that company?"). The label is the innermost
nested phrase (the first lookup), or nothing for a one-step question.
"""
import pathlib
import re

import generate as G

HERE = pathlib.Path(__file__).parent
LEADS = ["Think about {np}.", "Consider {np}.", "Take {np}.", "Start with {np}.", "I have a question about {np}.",
         "Let's look at {np}.", "About {np}.", "So, {np}.", "First find {np}.", "I was reading about {np}.",
         "You know {np}?", "Here's one about {np}.", "Look up {np}.", "Regarding {np}.", "Picture {np}.",
         "It's about {np}.", "OK, {np}."]
PERSON = {"person", "employee", "manager", "author", "chef", "coach", "athlete", "developer", "monarch", "explorer",
          "investor", "doctor", "relative", "friend", "artist", "singer", "actor", "director", "scientist", "founder"}


class Rel:
    def __init__(self, rid, st, ot, src):
        self.id, self.st, self.ot, self.src, self.N, self.Q = rid, st, ot, src, [], []


def load(folder=HERE / "specs"):
    """(relations, type -> anaphor noun, type -> names)."""
    rels, noun, names = [], {}, {}
    for f in sorted(pathlib.Path(folder).glob("*.txt")):
        mine, last_t = [], None
        for line in f.read_text(encoding="utf-8").split("\n"):
            line = line.strip()
            if not line or line[0] == "#" or " " not in line:
                continue
            tag, rest = line.split(" ", 1)
            if tag == "@":
                p = rest.split()
                if len(p) < 2:
                    continue
                mine.append(Rel(f"{f.stem}:{len(mine)}", p[-2].lower(), p[-1].lower(), f.stem))
                mine[-1].loose = len(p) == 2          # no id given: the order of the two types is checked below
            elif tag == "T":
                p = rest.split(None, 1)
                last_t = p[0].lower()
                noun.setdefault(last_t, (p[1] if len(p) > 1 else p[0]).strip().lower())
            elif tag == "E":
                p = rest.split(None, 1)
                t, body = (p[0].lower(), p[1]) if len(p) > 1 and ";" not in p[0] and p[0].lower() in noun \
                    else (last_t, rest)
                if t:
                    names.setdefault(t, [])
                    names[t] += [n.strip() for n in body.split(";") if 1 < len(n.strip()) < 60]
            elif tag in ("N", "Q") and mine:
                t = rest.strip()
                ok = t.count("{s}") == 1 and "{o}" not in t and (tag == "N" or t.endswith("?"))
                if ok and tag == "N" and not t.lower().startswith(("the ", "{s}'s", "a ", "an ")):
                    ok = False
                if ok:
                    getattr(mine[-1], tag).append(t)
        for r in mine:
            if getattr(r, "loose", False) and any(re.search(r"\b%s\b" % re.escape(r.st), n) for n in r.N) \
                    and not any(re.search(r"\b%s\b" % re.escape(r.ot), n) for n in r.N):
                r.st, r.ot = r.ot, r.st               # "@ manager employee" with "N {s}'s manager"
        rels += [r for r in mine if r.N and r.Q]
    for t in list(names):
        names[t] = list(dict.fromkeys(names[t]))
    return rels, noun, names


def held_out(rels, share=0.15):
    """Relations kept out of training, picked by position so the choice is stable."""
    return {r.id for i, r in enumerate(rels) if (i * 7919) % 100 < share * 100}


class Maker:
    def __init__(self, rng, rels, noun, names, own_names, val, allowed=None):
        self.rng, self.noun, self.own = rng, noun, own_names
        self.rels = [r for r in rels if allowed is None or r.id in allowed]
        self.by_st = {}
        for r in self.rels:
            self.by_st.setdefault(r.st, []).append(r)
        # a quarter of every type's names is kept for validation
        self.names = {t: [n for i, n in enumerate(v) if (i % 4 == 3) == val] or v for t, v in names.items()}

    def name(self, t):
        r = self.rng.random()
        if t in PERSON or self.noun.get(t) == "person":
            if r < 0.5 or t not in self.names:
                return self.own.person()
            return self.rng.choice(self.names[t])
        key = {"movie": "film", "novel": "book", "series": "film", "song": "book", "album": "book",
               "game": "film", "podcast": "book", "show": "film", "magazine": "book"}.get(t, t)
        if key in ("film", "book", "band") and r < 0.35:
            # the tricky real titles, often written "the film X": a title is never a phrase to look up
            n = self.rng.choice(self.own.real[key])
            return "the %s %s" % (self.noun.get(t, t), n) if self.rng.random() < 0.4 else n
        if t in self.names and r < 0.7:
            return self.rng.choice(self.names[t])
        if t in self.own.real and r < 0.9:
            return self.own.of(t)
        return self.own.invented(t)

    def np(self, rel, s, kind):
        """A noun phrase for the relation over s. kind: 0 a plain name, 1 a light phrase, 2 a heavy one."""
        strict = self.rng.random() > 0.15
        c = [t for t in rel.N if (kind == 0 or "{s}'s" not in t) and (kind < 2 or not strict or t.endswith("{s}"))]
        if not c:
            return None, 0
        t = self.rng.choice(c)
        light = kind == 0 and (t.endswith("{s}") or t.startswith("{s}'s"))
        return t.replace("{s}", s), (1 if light else 2)

    def ask(self, rel, s, kind):
        strict = self.rng.random() > 0.15
        c = [t for t in rel.Q if (kind == 0 or "{s}'s" not in t) and (kind < 2 or not strict or t.endswith("{s}?"))]
        return self.rng.choice(c).replace("{s}", s) if c else None

    def chain(self, depth):
        r = [self.rng.choice(self.rels)]
        while len(r) < depth:
            nxt = [x for x in self.by_st.get(r[-1].ot, []) if x.id not in {y.id for y in r}]
            if not nxt:
                return None
            r.append(self.rng.choice(nxt))
        return r

    def that(self, t):
        return self.rng.choice(["that ", "that ", "that ", "that ", "this "]) + self.noun.get(t, t)

    def example(self, depth, must=None):
        rels = self.chain(depth)
        if not rels or (must and not any(r.id in must for r in rels)):
            return None
        rng, x = self.rng, self.name(rels[0].st)
        cap = lambda s: s[0].upper() + s[1:]
        lead = lambda np: rng.choice(LEADS).replace("{np}", np)
        if depth == 1:
            if rng.random() < 0.04:      # an opening sentence that only names the thing: still one step
                q = lead(x) + " " + cap(self.ask(rels[0], self.that(rels[0].st), 0))
            else:
                q = cap(self.ask(rels[0], x, 0))
            return G.labelled(*G.style(rng, q, None), 0, 1, "spec")
        n1, k1 = self.np(rels[0], x, 0)
        if n1 is None:
            return None
        who = int(rels[0].ot in PERSON or self.noun.get(rels[0].ot) == "person")
        u = rng.random()
        if depth == 2:
            if u < 0.62:
                body = self.ask(rels[1], n1, k1)
                q = cap(body) if body else None
            else:
                q = lead(n1) + " " + cap(self.ask(rels[1], self.that(rels[0].ot), 0))
        else:
            if u < 0.45:
                n2, k2 = self.np(rels[1], n1, k1)
                body = self.ask(rels[2], n2, k2) if n2 else None
                q = cap(body) if body else None
            elif u < 0.75:
                n2, k2 = self.np(rels[1], self.that(rels[0].ot), 0)
                body = self.ask(rels[2], n2, k2) if n2 else None
                q = lead(n1) + " " + cap(body) if body else None
            else:
                n2, _ = self.np(rels[1], n1, k1)
                q = lead(n2) + " " + cap(self.ask(rels[2], self.that(rels[1].ot), 0)) if n2 else None
        if not q or q.count(n1) != 1:
            return None
        q, span = G.style(rng, q, n1)
        return G.labelled(q, span, who, depth, "spec")

    def make(self, n, must=None):
        out, seen, tries = [], set(), 0
        while len(out) < n and tries < n * 60:
            tries += 1
            row = self.example(self.rng.choices([1, 2, 3], [40, 38, 22])[0], must)
            if row and self.rng.random() < 0.05:
                if row["span"]:
                    a, b, c = row["q"][:row["start"]], row["span"], row["q"][row["end"]:]
                    part = self.rng.randrange(3)
                    a, b, c = (G.typo(self.rng, a) if part == 0 else a, G.typo(self.rng, b) if part == 1 else b,
                               G.typo(self.rng, c) if part == 2 else c)
                    row = G.labelled(a + b + c, b, row["who"], row["depth"], row["kind"])
                else:
                    row["q"] = G.typo(self.rng, row["q"])
            if row and row["q"] not in seen:
                seen.add(row["q"])
                out.append(row)
        return out
