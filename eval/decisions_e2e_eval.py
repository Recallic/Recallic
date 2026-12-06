"""
Decision memory end to end: recorded decisions, then questions in plain language. Dev set
eval/data/dev/decisions/e2e_dev.jsonl (ours, for building the matcher) or a fresh Gemini batch
(eval/data/fresh/decisions_e2e/gemini_e2e<N>.jsonl, scored once; see its README).

    RECALLIC_CONFIG=<config> python eval/decisions_e2e_eval.py OUT.json [--data ...] [--loose on|off] [-v]

Each scenario records its decisions (oldest first, at noon UTC on their dates) under its own user through
MemoryManager.decide, then asks its questions through MemoryManager.retrieve, as a client's recall would. A question
is answered from a decision when recall's intent is "decision"; its answer text is scored (case ignored):

  correct  - a "not_in_log" question (nothing in the log answers it): no decision answer
           - otherwise: a decision answer that contains one of answer_contains_any, none of answer_not_contains, and
             for a "still" question starts with the labelled Yes/No. For "still" and "before" questions the
             forbidden values are not checked: those answers name the earlier and the current choice by design
             ("No. X changed from A to B", "Before B, ... was A").
  wrong    a decision answer to a "not_in_log" question, a forbidden value, or the wrong Yes/No
  other    a decision answer with none of the expected values (usually the wrong subject or decision)
  missed   no decision answer to a question the log answers (ordinary recall then answers, as before)

Wrong (and other) answers are the numbers to keep at zero. No LLM is called.

--traps also asks every question of LoCoMo and of the other eval sets (personal-memory questions, none about a team
decision) against each scenario's decision log, and lists every one answered from a decision: each is a wrong answer.
"""
import glob
import argparse
import collections
import contextlib
import io
import json
import pathlib
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]

KINDS = ("why", "what", "still", "before", "over", "not_in_log")


def ts(date):
    return datetime.strptime(date, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc).timestamp()


def score(q, decided, text):
    if q["kind"] == "not_in_log" or not q.get("answer_contains_any"):
        return "wrong" if decided else "correct"
    if not decided:
        return "missed"
    a = (text or "").lower()
    if q["kind"] == "still" and q.get("yes_no") in ("yes", "no"):
        if not a.startswith(q["yes_no"]):
            return "wrong"
    elif q["kind"] != "before" and any(x.lower() in a for x in q.get("answer_not_contains") or [] if x):
        return "wrong"
    return "correct" if any(x.lower() in a for x in q["answer_contains_any"] if x) else "other"


def trap_questions():
    """LoCoMo's questions and every question in the other eval sets (none of them about a recorded decision)."""
    qs = []
    locomo = ROOT / ".phase6_data/locomo/locomo10.json"
    if locomo.exists():
        qs += [q["question"] for c in json.load(open(locomo)) for q in c["qa"] if q.get("question")]

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("question", "q", "query") and isinstance(v, str):
                    qs.append(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in sorted(glob.glob(str(ROOT / "eval/data/**/*.jsonl"), recursive=True)):
        if "/decisions" in f:
            continue
        for line in open(f):
            try:
                walk(json.loads(line))
            except ValueError:
                pass
    return list(dict.fromkeys(qs))


def load(path):
    rows, skipped = [], 0
    for line in open(path):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            skipped += 1  # text pasted along with the batch (e.g. the Gemini app's status lines)
    return rows, skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--embedder", default="st:BAAI/bge-small-en-v1.5")
    ap.add_argument("--data", default=str(ROOT / "eval/data/dev/decisions/e2e_dev.jsonl"))
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--loose", choices=["on", "off"], help="override recall.decisions.loose (default: config)")
    ap.add_argument("--traps", action="store_true", help="also ask the personal-memory eval questions (see above)")
    args = ap.parse_args()
    scenarios, skipped = load(args.data)
    import run_eval
    env = run_eval.Env(args.embedder)  # noqa: F841 (keeps the engine and storage for the run)
    from backend.api.deps import get_memory_manager, reset
    reset()
    from backend import settings
    dec_cfg = settings.config().setdefault("recall", {}).setdefault("decisions", {})
    if args.loose:
        dec_cfg["loose"] = args.loose == "on"
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    rows = []
    for i, s in enumerate(scenarios):
        user = f"dec-e2e-{i}"
        for d in sorted(s["decisions"], key=lambda d: d["date"]):
            with contextlib.redirect_stdout(io.StringIO()):
                mm.decide(user, {k: d.get(k) or ([] if k != "choice" else "") for k in
                                 ("subject", "choice", "reasons", "alternatives", "sources")}, timestamp=ts(d["date"]))
        for q in s["questions"]:
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, q["q"], limit=5)
            decided = out.get("intent") == "decision"
            text = (out.get("answer") or {}).get("text") if decided else None
            rows.append({"scenario": s["id"], "kind": q["kind"], "question": q["q"], "decided": decided,
                         "answer": text, "question_kind": (out.get("debug") or {}).get("decision_question"),
                         "expected": q.get("answer_contains_any"), "forbidden": q.get("answer_not_contains"),
                         "yes_no": q.get("yes_no"), "result": score(q, decided, text)})
    traps = None
    if args.traps:
        tq = trap_questions()
        hits = []
        for i, s in enumerate(scenarios):
            for q in tq:
                with contextlib.redirect_stdout(io.StringIO()):
                    out = mm._decision_answer(f"dec-e2e-{i}", q, "default_agent", None, 5)
                if out is not None:
                    hits.append({"scenario": s["id"], "question": q, "answer": out["answer"]["text"]})
        traps = {"questions": len(tq), "asked": len(tq) * len(scenarios), "answered_from_a_decision": len(hits),
                 "answers": hits}
    summary = {}
    for k in (*KINDS, "all"):
        rs = [r for r in rows if k == "all" or r["kind"] == k]
        if rs:
            summary[k] = dict(collections.Counter(r["result"] for r in rs), n=len(rs))
    answerable = [r for r in rows if r["kind"] != "not_in_log" and r["expected"]]
    summary["answerable"] = dict(collections.Counter(r["result"] for r in answerable), n=len(answerable))
    head = {"data": str(pathlib.Path(args.data).resolve().relative_to(ROOT)), "scenarios": len(scenarios),
            "non_json_lines_skipped": skipped, "settings": {"recall.decisions": dict(dec_cfg)}, "summary": summary}
    if traps is not None:
        head["traps"] = {k: v for k, v in traps.items() if k != "answers"}
    pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump({**head, "rows": rows, **({"trap_answers": traps["answers"]} if traps else {})}, open(args.out, "w"),
              indent=1, ensure_ascii=False)
    print(json.dumps(head, indent=1))
    for h in (traps or {}).get("answers", [])[:60]:
        print(f"TRAP {h['scenario']} {h['question']!r}\n     -> {h['answer']}")
    if args.verbose:
        for r in rows:
            if r["result"] != "correct":
                print(f"{r['result'].upper():7} {r['scenario']} [{r['kind']}] {r['question']}\n"
                      f"        -> {r['answer']}\n        expected {r['expected']} not {r['forbidden']} {r['yes_no'] or ''}")


if __name__ == "__main__":
    main()
