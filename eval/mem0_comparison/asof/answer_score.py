"""
Answers and scores PROTOCOL.md amendment 9 (facts that change over time). Mem0 environment (has openai).

    python eval/mem0_comparison/asof/answer_score.py OUT_DIR LEDGER

Reads OUT_DIR/{recallic,mem0,graphiti}.json; answers every question with gpt-4o-mini and the protocol's prompt (no
results -> "I don't know", no call); scores with the sets' own rules (eval/as_of_eval.py score, copied below so this
runs without the repo environment). Writes answers.json (resumable), report.json and RESULTS.md.
"""
import collections
import json
import pathlib
import re
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import budget  # noqa: E402

import os
SETS = [ROOT / p for p in os.environ.get("ASOF_SETS", "eval/data/fresh/as_of/scenarios.jsonl,"
                                         "eval/data/fresh/as_of/scenarios2.jsonl").split(",")]
MODEL = "gpt-4o-mini"
ANSWER_SYSTEM = ("You answer questions about a user's conversations using only the memories provided. If the memories "
                 "do not contain the answer, reply exactly: I don't know. Otherwise answer in a short phrase.")
IDK = "I don't know"
_ALL = {"recallic": "Recallic + the AI", "mem0": "Mem0 + the AI", "graphiti": "Zep's Graphiti + the AI"}
SYSTEMS = {k: _ALL.get(k, k) for k in os.environ.get("ASOF_SYSTEMS", ",".join(_ALL)).split(",")}
GROUPS = ("as_of", "current", "unchanged", "no_record", "other_person")


def declines(ans):
    return bool(re.match(r"\s*i (?:don'?t|do not) know", str(ans or ""), re.I))


def score(answer, must, must_not):  # = eval/as_of_eval.py score; a decline is an empty answer
    a = "" if declines(answer) else (answer or "").lower()
    must, must_not = [m.lower() for m in must], [m.lower() for m in must_not]
    if not a:
        return "correct" if not must else "declined"
    if any(x in a for x in must_not):
        return "wrong"
    if not must:
        return "wrong"
    return "correct" if any(x in a for x in must) else "other"


def main():
    out_dir, ledger_path = pathlib.Path(sys.argv[1]), sys.argv[2]
    ledger = budget.install(ledger_path)
    use_gemini = os.environ.get("ASOF_ANSWER") == "gemini"  # dev tuning only (free tier); comparisons use gpt-4o-mini
    if use_gemini:
        sys.path.insert(0, str(ROOT / "eval"))
        from bench.llm import gemini
        client = None
    else:
        from openai import OpenAI
        client = OpenAI()
    questions = {}
    for si, p in enumerate(SETS):
        for i, line in enumerate(open(p)):
            s = json.loads(line)
            for qi, q in enumerate(s["questions"]):
                questions[f"s{si}-{i}|{qi}"] = {"set": si + 1, "name": s["name"], "group": s["group"], **q}
    hits = {k: json.load(open(out_dir / f"{k}.json")) for k in SYSTEMS}
    for k, h in hits.items():
        missing = [q for q in questions if q not in h]
        if missing:
            sys.exit(f"{k}: {len(missing)} questions missing; run it first")
    path = out_dir / "answers.json"
    answers = json.load(open(path)) if path.exists() else {}

    def one(system, key):
        h, q = hits[system][key], questions[key]
        keep = system == "recallic" and os.environ.get("ASOF_KEEP")  # amendment 11: Recallic's memories even on a decline
        mems = [] if h.get("status") in ("ABSTAINED", "NO_MATCH") and not keep else [m for m in h["memories"] if m]
        if not mems:
            gen = IDK
        else:
            budget.PURPOSE["value"] = "answer"
            header = ("(Each memory is dated. A fact stays true until a later memory changes it.)\n"
                      if (system == "recallic" and os.environ.get("ASOF_HEADER")) or os.environ.get("ASOF_HEADER_ALL")
                      else "")  # ASOF_HEADER_ALL: the same line for every system (amendment 11 check)
            user = "Memories:\n" + header + "\n".join(f"- {m}" for m in mems)
            if system == "recallic" and os.environ.get("ASOF_FORMAT") == "integration":  # the integrations' text
                head = ("Things this user told you before (newest facts win; use only what bears on their message):\n"
                        if not os.environ.get("ASOF_FORMAT_NOHEAD") else
                        "Things this user told you before (use only what bears on their message):\n")
                user = ("Memories:\n" + head + "(Each memory is dated. A fact stays true until a later memory changes it.)\n"
                        + "\n".join(f"- {m}" for m in mems)
                        + ("" if h.get("status") == "CONSISTENT" else
                           "\nRecallic is not sure these answer the message: if none of them does, say you don't "
                           "have a record of it rather than guess."))
            own = h.get("own_answer")
            if os.environ.get("ASOF_HINT") and own:  # combo C: Recallic's own answer, for the AI to accept or reject
                user += f"\n\nRecallic's answer from these memories (may be outdated or wrong): {own}"
            user += f"\n\nQuestion: {q['q']}\nAnswer:"
            if use_gemini:
                gen = gemini(ANSWER_SYSTEM, user, max_tokens=100)["text"] or IDK
            else:
                r = client.chat.completions.create(model=MODEL, temperature=0, messages=[
                    {"role": "system", "content": ANSWER_SYSTEM}, {"role": "user", "content": user}])
                gen = r.choices[0].message.content.strip()
        return f"{system}|{key}", {"answer": gen, "result": score(gen, q["answer_contains_any"], q["answer_not_contains"])}

    jobs = [(s, k) for s in SYSTEMS for k in questions if f"{s}|{k}" not in answers]
    with ThreadPoolExecutor(6) as pool:
        for key, row in pool.map(lambda j: one(*j), jobs):
            answers[key] = row
    json.dump(answers, open(path, "w"), indent=1)
    for k, q in questions.items():  # Recallic alone: its own extractive answer, no LLM
        own = hits["recallic"][k].get("own_answer")
        answers[f"recallic_alone|{k}"] = {"answer": own or IDK,
                                          "result": score(own, q["answer_contains_any"], q["answer_not_contains"])}

    cutoff = float(os.environ.get("ASOF_COMBO_CUTOFF", "0"))
    if "recallic" in SYSTEMS:  # amendment 10: the AI's answer; on "I don't know", Recallic's own if margin >= cutoff
        for k, q in questions.items():
            ai, h = answers[f"recallic|{k}"]["answer"], hits["recallic"][k]
            own, m = h.get("own_answer"), h.get("own_margin")
            final = own if declines(ai) and own and m is not None and m >= cutoff else ai
            answers[f"recallic_combo|{k}"] = {"answer": final,
                                              "result": score(final, q["answer_contains_any"], q["answer_not_contains"])}
    names = {**SYSTEMS, "recallic_combo": f"Recallic combo (AI, else Recallic's own answer at margin >= {cutoff:g})",
             "recallic_alone": "Recallic alone (no AI)"}
    report = {"systems": {}, "spend_usd": ledger.spent()}
    for s in names:
        rows = {k: answers[f"{s}|{k}"] for k in questions}
        per = {"all": collections.Counter(r["result"] for r in rows.values())}
        for set_no in range(1, len(SETS) + 1):
            per[f"set{set_no}"] = collections.Counter(r["result"] for k, r in rows.items() if questions[k]["set"] == set_no)
        for g in GROUPS:
            per[g] = collections.Counter(r["result"] for k, r in rows.items() if questions[k]["group"] == g)
        src = s if s in hits else "recallic"  # combo and alone: Recallic's own timings
        store = [ms for h in hits[src].values() for ms in (h.get("store_ms") or [])]
        recall = [h["ms"] for h in hits[src].values()]
        report["systems"][s] = {"label": names[s], "counts": {k: dict(v) for k, v in per.items()},
                                "store_ms_median": statistics.median(store) if store else None,
                                "recall_ms_median": statistics.median(recall) if recall else None,
                                "wrong": [{"q": questions[k]["q"], "name": questions[k]["name"], "answer": r["answer"],
                                           "expected": questions[k]["answer_contains_any"],
                                           "forbidden": questions[k]["answer_not_contains"]}
                                          for k, r in rows.items() if r["result"] == "wrong"]}
    report["by_purpose"] = json.load(open(ledger_path))["by_purpose"]
    json.dump(report, open(out_dir / "report.json", "w"), indent=1)

    def fmt(c):
        return f"{c.get('correct', 0)} / {c.get('wrong', 0)} / {c.get('declined', 0)} / {c.get('other', 0)}"
    lines = [f"| System ({len(questions)} questions) | All: correct / wrong / declined / other | "
             + " | ".join(f"set {n}" for n in range(1, len(SETS) + 1)) + " | " + " | ".join(GROUPS) + " |",
             "|" + "---|" * (2 + len(SETS) + len(GROUPS))]
    for s, r in report["systems"].items():
        c = r["counts"]
        lines.append(f"| {r['label']} | {fmt(c['all'])} | " + " | ".join(fmt(c[f"set{n}"]) for n in range(1, len(SETS) + 1)) + " | "
                     + " | ".join(f"{c[g].get('correct', 0)}/{sum(c[g].values())}" for g in GROUPS) + " |")
    (out_dir / "RESULTS_table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines)); print("spent $", report["spend_usd"])


if __name__ == "__main__":
    main()
