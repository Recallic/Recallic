"""
Second grader on a sample: re-grades answers from a locomo_bench run with a different model (openai/gpt-oss-120b on
Groq's free tier) under the same two rubrics, and reports how often it agrees with the first grader (gpt-4o-mini).

    python eval/bench/second_grader.py RUN_DIR [--conversation conv-47] [--n 100] [--seed 7]

Answerable questions only (trick questions need no grader). Stops cleanly at Groq's daily token limit and reports on
what it graded. Output: RUN_DIR/second_grader.json.
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]

from bench.llm import DailyLimit, groq  # noqa: E402
from bench.locomo_bench import GRADE_SYSTEM, SYSTEMS  # noqa: E402


def grade(q, gold, answers, i):
    distinct = sorted(set(answers))
    listing = "\n".join(f"{n + 1}. {a}" for n, a in enumerate(distinct))
    out = groq(GRADE_SYSTEM, f"Question: {q}\nGold answer: {gold}\nAnswers to grade:\n{listing}", max_tokens=700,
               key_name=("GROQ_API_KEY", "GROQ_NEW")[i % 2])
    text = out["text"]
    try:
        grades = json.loads(text[text.index("{"): text.rindex("}") + 1])["grades"]
        by_id = {int(g["id"]): g for g in grades}
        return {a: (str(by_id[n + 1].get("lenient", "")).upper() == "CORRECT",
                    str(by_id[n + 1].get("strict", "")).upper() == "CORRECT") for n, a in enumerate(distinct)}
    except (ValueError, KeyError, TypeError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--conversation", default=None)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(Path(args.run_dir) / "rows.jsonl")]
    rows = [r for r in rows if r["category"] != "5" and (not args.conversation or r["conversation"] == args.conversation)]
    random.Random(args.seed).shuffle(rows)
    pairs, stopped, unparsed = [], None, 0
    try:
        for i, r in enumerate(rows[: args.n]):
            answered = [s for s in SYSTEMS if not r["systems"][s]["declined"]]
            if not answered:
                continue
            g = grade(r["question"], r["gold"], [r["systems"][s]["answer"] for s in answered], i)
            if g is None:
                unparsed += 1
                continue
            for s in answered:
                a = r["systems"][s]["answer"]
                pairs.append({"system": s, "first": [r["systems"][s]["correct_lenient"], r["systems"][s]["correct_strict"]],
                              "second": list(g[a])})
            if (i + 1) % 20 == 0:
                print(f"{i + 1} questions graded", flush=True)
    except DailyLimit as e:
        stopped = str(e)
        print("stopped:", stopped, flush=True)
    agree = lambda k: round(sum(p["first"][k] == p["second"][k] for p in pairs) / max(1, len(pairs)), 4)
    rate = lambda who, k: round(sum(p[who][k] for p in pairs) / max(1, len(pairs)), 4)
    res = {"first_grader": "gpt-4o-mini", "second_grader": "openai/gpt-oss-120b (Groq)", "conversation": args.conversation,
           "answers_compared": len(pairs), "unparsed_gradings": unparsed, "stopped_because": stopped,
           "agreement_lenient": agree(0), "agreement_strict": agree(1),
           "correct_rate_first": {"lenient": rate("first", 0), "strict": rate("first", 1)},
           "correct_rate_second": {"lenient": rate("second", 0), "strict": rate("second", 1)},
           "by_system": {s: {"n": sum(p["system"] == s for p in pairs),
                             "agreement_strict": round(sum(p["first"][1] == p["second"][1] for p in pairs if p["system"] == s)
                                                       / max(1, sum(p["system"] == s for p in pairs)), 4)} for s in SYSTEMS}}
    (Path(args.run_dir) / "second_grader.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
