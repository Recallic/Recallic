"""
Comparable LoCoMo benchmark: Recallic next to plain baselines in one harness, with the same answer writer, the same
graders and the same prompts for every row, and trick questions scored instead of dropped.

    nice -n 10 .venv/bin/python eval/bench/locomo_bench.py OUT_DIR [--split test] [--conversations 1] [--max-questions N]

Rows (all on the same questions, LoCoMo categories 1-5):
  recallic             Recallic as shipped (balanced mode): its own extractive answer, or a decline. No LLM.
  recallic+llm         Recallic's 10 recalled memories, answer written by the LLM. When Recallic declines, the row
                       declines too ("Not mentioned"), as an app using Recallic would.
  bm25+llm             The 10 best BM25 turns, answer written by the LLM.
  full+llm             The whole conversation, answer written by the LLM.

Answer writer: gemini-3.5-flash-lite (eval/bench/llm.py), temperature 0, one prompt for every row; it is told to
work out relative dates from each message's date and to reply "Not mentioned" when the text does not answer.

Scoring:
  categories 1-4 (answerable): two rubrics' verdicts, in one grader call per question (gpt-4o-mini, a different
    model family from the answer writer): a lenient prompt like the one vendors use ("touches on the same topic" counts) and a strict one
    (must contain the key facts of the gold answer), plus LoCoMo token F1 with no grader. A decline counts as wrong.
  category 5 (trick questions: the thing asked about was never said): right only if the row declines. No grader.

Everything is cached (.phase6_data/bench_cache), so an interrupted run resumes without repeating requests.
Output: OUT_DIR/rows.jsonl (every question, every row, every answer and verdict) and OUT_DIR/summary.json.
"""
import argparse
import collections
import contextlib
import io
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "benchmarks")]

from bench.llm import GEMINI_MODEL, OPENAI_MODEL, DailyLimit, gemini, openai_chat, openai_spent  # noqa: E402

K = 10
ANSWER_SYSTEM = ("You answer questions about a conversation between two people, using only the text you are given. "
                 "Every message starts with the date and time it was sent. When a message gives a relative time "
                 "('last week', 'yesterday', 'next month'), work out the actual date from that message's date. "
                 "Answer with a short phrase (a name, date, place, number or list of items), not a sentence. "
                 "If the text does not contain the answer, reply exactly: Not mentioned.")
LENIENT = ("You grade an answer to a question about a conversation. You are given the question, the gold answer and "
           "the generated answer. Be generous: if the generated answer touches on the same topic as the gold answer "
           "and is consistent with it, it is CORRECT. A different but equivalent date format, or a relative time "
           "that refers to the same date, is CORRECT. Otherwise WRONG. Reply as JSON: {\"label\": \"CORRECT\" or "
           "\"WRONG\"}")
STRICT = ("You grade an answer to a question about a conversation. You are given the question, the gold answer and "
          "the generated answer. The answer is CORRECT only if it contains the key facts of the gold answer (the "
          "same entity, the same date or time period, the same number, or the main items of a list) and nothing "
          "that contradicts it. Vague, partial, generic or merely related answers are WRONG. Equivalent wording or "
          "date formats are fine. Reply as JSON: {\"label\": \"CORRECT\" or \"WRONG\"}")
DECLINE = re.compile(r"^\s*(?:not mentioned|unknown|none|n/?a|no information|i don'?t know)\b", re.I)
SYSTEMS = ("recallic", "recallic+llm", "bm25+llm", "full+llm")


def f1(a, g):
    """LoCoMo-style token F1 (same as eval/results/date_resolution/measure.py)."""
    tk = lambda x: [t for t in re.sub(r"[^a-z0-9 ]", " ", str(x).lower()).split()
                    if t not in ("a", "an", "the", "of", "to", "in", "on", "and", "her", "his", "their")]
    a, g = tk(a or ""), tk(g)
    common = sum((collections.Counter(a) & collections.Counter(g)).values())
    return 0.0 if not common else 2 * common / (len(a) + len(g))


def declined(answer):
    return answer is None or not str(answer).strip() or bool(DECLINE.match(str(answer)))


GRADE_SYSTEM = ("You grade answers to a question about a conversation, against a gold answer. Grade every answer "
                "under BOTH rubrics, independently of the other answers.\n\nLENIENT: " + LENIENT.split("Reply as JSON")[0] +
                "\n\nSTRICT: " + STRICT.split("Reply as JSON")[0] +
                "\n\nReply as JSON: {\"grades\": [{\"id\": <answer id>, \"lenient\": \"CORRECT\" or \"WRONG\", "
                "\"strict\": \"CORRECT\" or \"WRONG\"}, ...]} with one entry per answer.")


def grade_all(q, gold, answers, i):
    """{answer text: (lenient, strict)} for the distinct answers to one question, in one grader call (same rubrics
    as LENIENT and STRICT; one call per question keeps the grading small)."""
    distinct = sorted(set(answers))
    if not distinct:
        return {}
    listing = "\n".join(f"{n + 1}. {a}" for n, a in enumerate(distinct))
    out = openai_chat(GRADE_SYSTEM, f"Question: {q}\nGold answer: {gold}\nAnswers to grade:\n{listing}", max_tokens=300)
    text = out["text"]
    try:
        grades = json.loads(text[text.index("{"): text.rindex("}") + 1])["grades"]
        by_id = {int(g["id"]): g for g in grades}
        return {a: (str(by_id[n + 1].get("lenient", "")).upper() == "CORRECT",
                    str(by_id[n + 1].get("strict", "")).upper() == "CORRECT") for n, a in enumerate(distinct)}
    except (ValueError, KeyError, TypeError):
        return {a: (False, False) for a in distinct}  # unparseable grading counts as wrong (logged in rows)


def memories_text(mems):
    """The memories as the AI reads them. With recall.context_turns on, each memory comes with the messages
    around it (context_before / context_after), each line once, in the order given; off, one line per memory."""
    lines, seen = [], set()
    for m in mems:
        for t in (m.get("context_before") or []) + [m.get("content", "")] + (m.get("context_after") or []):
            if t not in seen:
                seen.add(t)
                lines.append(t)
    return "\n".join(lines)


def ask(context_label, context, q):
    r = gemini(ANSWER_SYSTEM, f"{context_label}:\n{context}\n\nQuestion: {q}")
    return r["text"], (r.get("usage") or {}).get("promptTokenCount")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--split", default="test", choices=["dev", "test"])
    ap.add_argument("--conversations", type=int, default=None, help="first N conversations of the split")
    ap.add_argument("--max-questions", type=int, default=None, help="per conversation (quick checks)")
    ap.add_argument("--no-grade", action="store_true",
                    help="write the answers (cached) but call no grader: correctness is left out (null). Running the same "
                         "command again without it grades from the cache, with no answer-writer requests repeated")
    ap.add_argument("--only", default=None, metavar="CONV",
                    help="run just these conversations of the split (comma-separated sample ids, e.g. conv-47)")
    ap.add_argument("--locomo", default=str(ROOT / ".phase6_data/locomo/locomo10.json"))
    ap.add_argument("--more-context", type=int, default=0, metavar="K",
                    help="also run two Recallic variants with K memories and deep recall: 'recallic+llm@more' (memories "
                         "only when Recallic answers, as the default row) and 'recallic+llm@more+keep' (when Recallic "
                         "declines, the memories are still passed, marked as possibly related)")
    ap.add_argument("--no-keep", action="store_true",
                    help="with --more-context: skip the '@more+keep' variant (saves one answer request per declined question)")
    ap.add_argument("--adaptive", action="store_true",
                    help="also run 'recallic+llm@adaptive': recall.adaptive on (config limit/deep/trust_below), memories "
                         "passed only when Recallic answers. Its contexts mostly repeat the default and @more ones, so "
                         "after a --more-context run on the same split it is mostly served from the cache")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    import run_eval
    import locomo
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()

    samples = locomo.split_samples(json.load(open(args.locomo)), args.split)[: args.conversations]
    if args.only:
        want = [c.strip() for c in args.only.split(",") if c.strip()]
        samples = [x for x in samples if x["sample_id"] in want]
        if len(samples) != len(want):
            ap.error(f"--only: not all of {want} are in the {args.split} split")
    rows, n_graded = [], 0
    stopped = None
    try:
        for sample in samples:
            turns = locomo.turns_of(sample)
            texts = [t for _, t, _ in turns]
            full = "\n".join(texts)
            bm25 = locomo.BM25(texts)
            user, _ = locomo.ingest(mm, sample)
            qas = sample["qa"][: args.max_questions]
            more_systems = ("recallic+llm@more",) + (() if args.no_keep else ("recallic+llm@more+keep",))
            systems = SYSTEMS + (more_systems if args.more_context else ()) \
                + (("recallic+llm@adaptive",) if args.adaptive else ())
            t_conv = time.time()
            for n, qa in enumerate(qas):
                q, cat = qa["question"], str(qa["category"])
                trap = cat == "5"
                gold = None if trap else str(qa.get("answer"))
                with contextlib.redirect_stdout(io.StringIO()):
                    rec = mm.retrieve(user, q, limit=K)
                    more = mm.retrieve(user, q, limit=args.more_context, deep=True, keep_on_decline=True) \
                        if args.more_context else None
                    adapt = mm.retrieve(user, q, limit=K, adaptive=True) if args.adaptive else None
                ok = rec.get("status") == "CONSISTENT"
                mems = rec.get("memories") or []
                ext = ((rec.get("answer") or {}).get("text") or (mems[0].get("answer") if mems else None)) if ok else None
                answers, ctx_tokens = {"recallic": ext}, {"recallic": 0}
                if ok:
                    answers["recallic+llm"], ctx_tokens["recallic+llm"] = ask(
                        "Messages from the conversation (with their dates)", memories_text(mems), q)
                else:
                    answers["recallic+llm"], ctx_tokens["recallic+llm"] = "Not mentioned", 0
                if more is not None:
                    mm_ok = more.get("status") == "CONSISTENT"
                    mm_mems = memories_text(more.get("memories") or [])
                    if mm_ok and mm_mems:
                        a, t = ask("Messages from the conversation (with their dates)", mm_mems, q)
                        answers["recallic+llm@more"] = answers["recallic+llm@more+keep"] = a
                        ctx_tokens["recallic+llm@more"] = ctx_tokens["recallic+llm@more+keep"] = t
                    else:
                        answers["recallic+llm@more"], ctx_tokens["recallic+llm@more"] = "Not mentioned", 0
                        if args.no_keep:
                            pass
                        elif mm_mems:
                            answers["recallic+llm@more+keep"], ctx_tokens["recallic+llm@more+keep"] = ask(
                                "Possibly related messages from the conversation (with their dates); memory was not sure "
                                "any of them answers", mm_mems, q)
                        else:
                            answers["recallic+llm@more+keep"], ctx_tokens["recallic+llm@more+keep"] = "Not mentioned", 0
                if adapt is not None:
                    ad_mems = adapt.get("memories") or []
                    if adapt.get("status") == "CONSISTENT" and ad_mems:
                        answers["recallic+llm@adaptive"], ctx_tokens["recallic+llm@adaptive"] = ask(
                            "Messages from the conversation (with their dates)", memories_text(ad_mems), q)
                    else:
                        answers["recallic+llm@adaptive"], ctx_tokens["recallic+llm@adaptive"] = "Not mentioned", 0
                idx = sorted(bm25.top(q, K))
                answers["bm25+llm"], ctx_tokens["bm25+llm"] = ask(
                    "Messages from the conversation (with their dates)", "\n".join(texts[i] for i in idx), q)
                answers["full+llm"], ctx_tokens["full+llm"] = ask("Conversation", full, q)
                row = {"conversation": sample["sample_id"], "category": cat, "question": q, "gold": gold,
                       "recallic_status": rec.get("status"), "systems": {}}
                if adapt is not None:
                    row["adaptive"] = {**adapt.get("adaptive", {}), "status": adapt.get("status"),
                                       "latency_ms": adapt.get("latency_ms"),
                                       "trust": ((adapt.get("memories") or [{}])[0]).get("trust")}
                to_grade = [answers[s] for s in systems if not trap and not declined(answers[s])]
                graded = grade_all(q, gold, to_grade, n_graded) if to_grade and not args.no_grade else {}
                n_graded += 1 if to_grade and not args.no_grade else 0
                for s in systems:
                    a = answers[s]
                    d = declined(a)
                    r = {"answer": a, "declined": d, "context_tokens": ctx_tokens[s]}
                    if trap:
                        r["correct_lenient"] = r["correct_strict"] = d
                    else:
                        r["f1"] = 0.0 if d else f1(a, gold)
                        if d:
                            r["correct_lenient"] = r["correct_strict"] = False
                        else:
                            r["correct_lenient"], r["correct_strict"] = graded.get(a, (None, None) if args.no_grade else (False, False))
                    row["systems"][s] = r
                rows.append(row)
                if (n + 1) % 10 == 0 or n + 1 == len(qas):
                    print(f"{sample['sample_id']}: {n + 1}/{len(qas)} questions, {time.time() - t_conv:.0f}s, "
                          f"grader spend so far ~${openai_spent()}", flush=True)
                with open(out / "rows.jsonl", "a" if len(rows) > 1 else "w") as f:
                    f.write(json.dumps(row) + "\n")
    except DailyLimit as e:  # keep everything done so far; rerunning resumes from the cache
        stopped = f"daily limit reached ({e}); rerun after it resets to continue"
        print(stopped, flush=True)

    done = [c for c in [x["sample_id"] for x in samples] if any(r["conversation"] == c for r in rows)]
    summary = {"split": args.split, "conversations": [x["sample_id"] for x in samples], "complete": stopped is None,
               "stopped_because": stopped, "questions_per_conversation": {c: sum(r["conversation"] == c for r in rows) for c in done},
               "answer_writer": GEMINI_MODEL,
               "grader": None if args.no_grade else OPENAI_MODEL, "graded": not args.no_grade, "grader_spend_usd_estimate_this_run": openai_spent(), "retrieved_per_question": K, "systems": {}}
    ans = [r for r in rows if r["category"] != "5"]
    traps = [r for r in rows if r["category"] == "5"]
    for s in (list(rows[0]["systems"]) if rows else SYSTEMS):
        def m(xs, f):  # None when any value is ungraded (--no-grade)
            vals = [f(x) for x in xs]
            return None if not vals or any(v is None for v in vals) else round(sum(vals) / len(vals), 4)
        summary["systems"][s] = {
            "answerable_accuracy_lenient": m(ans, lambda r: r["systems"][s]["correct_lenient"]),
            "answerable_accuracy_strict": m(ans, lambda r: r["systems"][s]["correct_strict"]),
            "answerable_token_f1": m(ans, lambda r: r["systems"][s]["f1"]),
            "answerable_declined": m(ans, lambda r: r["systems"][s]["declined"]),
            "trick_questions_declined": m(traps, lambda r: r["systems"][s]["declined"]),
            "mean_context_tokens": m(rows, lambda r: r["systems"][s]["context_tokens"] or 0),
            "by_category_strict": {c: m([r for r in ans if r["category"] == c], lambda r: r["systems"][s]["correct_strict"])
                                   for c in ("1", "2", "3", "4")}}
    summary["n_answerable"], summary["n_trick"] = len(ans), len(traps)
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
