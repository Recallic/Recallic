#!/usr/bin/env python3
"""PROTOCOL.md amendment 9: an OpenAI GPT model writes set 8's question wording (gpt_templates8.json).

    .venv/bin/python eval/data/fresh/memoryagentbench/write_templates8.py

The model sees only each relation's id, subject/object types and fact sentence (from generate7.py's tables), never
Recallic, the splitter or earlier sets. Checks are automatic; only counts and failure codes are printed, so the
wording is not read before the run. Synthetic data only (benchmark key).
"""
import importlib.util
import json
import os
import pathlib
import re
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = HERE / "gpt_templates8.json"
MODELS = ("gpt-4.1", "gpt-4o")
BATCH = 12


def key():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("OPENAI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("OPENAI_API_KEY missing")


def chat(k, model, prompt):
    body = {"model": model, "temperature": 0.9, "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + k, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(json.loads(r.read())["choices"][0]["message"]["content"])


REL_PROMPT = """You are writing question templates for a reading-comprehension quiz built from a list of simple facts.
Each relation below links a SUBJECT to an OBJECT, and comes with the sentence used to state the fact
({s} = subject, {o} or {oa} = object).

For each relation, write in your own natural, varied English:
- "questions": 3 different questions that ask for the OBJECT. Use {x} for the subject. {x} may be a plain name
  ("Marie Curie") OR a long descriptive noun phrase ("the city where the author of some book was born"), so each
  question must read naturally with either. Do not use possessive forms of {x} here.
- "single_only": 1 more question asking for the OBJECT, which only needs to work when {x} is a plain name
  (a possessive like "{x}'s" is fine here).
- "noun_phrases": 2 noun phrases that DESCRIBE the object in terms of the subject, using {x}, e.g. for a
  birthplace relation something like "the city where {x} was born". They must start with a lowercase word, have no
  final punctuation, and work when {x} is itself a long noun phrase. %s

Rules: every template contains {x} exactly once and no other braces; questions end with "?"; do not copy the
fact sentence's wording more than you need to; do not mention any specific name or value.

Return JSON: {"relations": {"<id>": {"questions": [...], "single_only": [...], "noun_phrases": [...]}, ...}}

Relations:
%s"""

LEAD_PROMPT = """Write 6 different short opening sentences that introduce something before a question is asked
about it, for a quiz. Use {np} for a descriptive noun phrase such as "the city where a certain author was born".
The question that follows will refer back to it as "that city" / "that person" etc. Each opening is one sentence,
contains {np} exactly once, no other braces, and ends with a period. Vary the wording; your own style.
Return JSON: {"leads": [...]}"""


def ok_t(t, end=None):
    if not isinstance(t, str) or t.count("{x}") != 1 or len(re.findall(r"[{}]", t)) != 2:
        return False
    return t.rstrip().endswith(end) if end else True


def check(rel, got):
    q = [t for t in got.get("questions", []) if ok_t(t, "?")]
    q1 = [t for t in got.get("single_only", []) if ok_t(t, "?")]
    np = [t for t in got.get("noun_phrases", []) if ok_t(t) and t[:1].islower() and not re.search(r"[.?!]$", t.strip())]
    errs = []
    if len(q) < 2:
        errs.append("q")
    if len(q1) < 1:
        errs.append("q1")
    if rel.np and len(np) < 2:
        errs.append("np")
    return errs, {"q": q[:4], "q1": q1[:2], "np": np[:3] if rel.np else []}


def main():
    spec = importlib.util.spec_from_file_location("g7", HERE / "generate7.py")
    g7 = importlib.util.module_from_spec(spec)
    sys.argv = sys.argv[:1]
    spec.loader.exec_module(g7)
    k = key()
    model = None
    for mname in MODELS:
        try:
            chat(k, mname, 'Return JSON {"ok": true}')
            model = mname
            break
        except Exception as e:  # noqa: BLE001
            print("model", mname, "unavailable:", type(e).__name__)
    if not model:
        sys.exit("no model")
    out = {"model": model, "relations": {}, "leads": []}
    todo = list(g7.RELS)
    for attempt in range(3):
        failed = []
        for i in range(0, len(todo), BATCH):
            batch = todo[i:i + BATCH]
            lines = []
            for r in batch:
                note = "" if r.np else "(noun_phrases may be [] for this one)"
                lines.append(f"- id {r.id}: subject type {r.s}, object type {r.o}, fact sentence: \"{r.f}\" {note}")
            need = "" if all(r.np for r in batch) else "Where a relation is marked, noun_phrases may be []."
            try:
                res = chat(k, model, REL_PROMPT % (need, "\n".join(lines))).get("relations", {})
            except Exception as e:  # noqa: BLE001
                print("batch error", type(e).__name__)
                failed += batch
                continue
            for r in batch:
                errs, t = check(r, res.get(r.id, {}))
                if errs:
                    failed.append(r)
                    print("retry", r.id, ",".join(errs))
                else:
                    out["relations"][r.id] = t
        todo = failed
        if not todo:
            break
    if todo:
        sys.exit(f"{len(todo)} relations still failing")
    for _ in range(3):
        leads = [t for t in chat(k, model, LEAD_PROMPT).get("leads", [])
                 if isinstance(t, str) and t.count("{np}") == 1 and len(re.findall(r"[{}]", t)) == 2
                 and t.strip().endswith(".")]
        if len(leads) >= 4:
            out["leads"] = leads[:6]
            break
    if not out["leads"]:
        sys.exit("leads failed")
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    R = out["relations"]
    print({"model": model, "relations": len(R), "q": sum(len(v["q"]) for v in R.values()),
           "q1": sum(len(v["q1"]) for v in R.values()), "np": sum(len(v["np"]) for v in R.values()),
           "leads": len(out["leads"])})


if __name__ == "__main__":
    main()
