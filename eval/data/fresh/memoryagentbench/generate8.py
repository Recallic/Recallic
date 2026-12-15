#!/usr/bin/env python3
"""Generator for fresh set 8 (PROTOCOL.md amendment 9): generate7.py's machinery and tables, a new seed, and every
question template, single-hop-only template, nesting noun phrase and lead-in sentence written by an OpenAI GPT model
(gpt_templates8.json, from write_templates8.py).

Run:  python3 -I generate8.py     (rebuilds set8.json and README8.md; deterministic)
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("g7", os.path.join(HERE, "generate7.py"))
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

T = json.load(open(os.path.join(HERE, "gpt_templates8.json"), encoding="utf-8"))
g.RELS = [r._replace(q=T["relations"][r.id]["q"], q1=T["relations"][r.id]["q1"], np=T["relations"][r.id]["np"])
          for r in g.RELS]
g.RID = {r.id: r for r in g.RELS}
g.LEADS = [t.replace("{np}", "{np}") for t in T["leads"]]
g.SEED = 20261215
g.OUT_JSON = os.path.join(HERE, "set8.json")
g.OUT_README = os.path.join(HERE, "README8.md")
g.README = (g.README.replace("Fresh set 7", "Fresh set 8").replace("`generate7.py`", "`generate8.py`")
            .replace("set7.json", "set8.json").replace("README7.md", "README8.md")
            .replace("python3 -I generate7.py", "python3 -I generate8.py")
            + "\n## Set 8 differences (PROTOCOL.md amendment 9)\n\nQuestion templates, single-hop-only templates, "
              "nesting noun phrases and lead-in sentences were written by " + T["model"] + " (OpenAI) from each "
              "relation's types and fact sentence only (write_templates8.py, gpt_templates8.json). Entity tables, "
              "relations, fact sentences and the chain machinery are set 7's; the seed is new.\n")

if __name__ == "__main__":
    sys.argv = [a for a in sys.argv if a != "--sample"]
    g.main()
