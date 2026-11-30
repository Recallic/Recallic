"""
Plain numbers for the website, from a locomo_bench run: for one conversation, out of every 100 real questions how
many each setup got right, got wrong, or said "I don't know"; out of every 10 trick questions (about things never
said) how many it answered anyway; and how much text it sent to the AI per question.

    python eval/bench/plain_numbers.py eval/results/bench_locomo/test_all --conversation conv-47

Uses the lenient grade (as vendors report) and counts every answer to a trick question as wrong. Writes
RUN_DIR/plain_<conversation>.json (read by the website, lib/results.ts).
"""
import argparse
import json
from pathlib import Path

LABELS = {"recallic+llm": "Recallic + the AI", "bm25+llm": "Keyword search + the AI",
          "full+llm": "The whole chat history + the AI", "recallic": "Recallic alone (no AI)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--conversation", required=True)
    args = ap.parse_args()
    rows = [json.loads(l) for l in open(Path(args.run_dir) / "rows.jsonl")]
    rows = [r for r in rows if r["conversation"] == args.conversation]
    real = [r for r in rows if r["category"] != "5"]
    trick = [r for r in rows if r["category"] == "5"]
    out = {"conversation": args.conversation, "real_questions": len(real), "trick_questions": len(trick),
           "answer_writer": None, "grade": "lenient", "systems": {}}
    summary = Path(args.run_dir) / "summary.json"
    if summary.exists():
        out["answer_writer"] = json.load(open(summary)).get("answer_writer")
    for s, label in LABELS.items():
        right = sum(r["systems"][s]["correct_lenient"] for r in real)
        idk = sum(r["systems"][s]["declined"] for r in real)
        wrong = len(real) - right - idk
        tricked = sum(not r["systems"][s]["declined"] for r in trick)
        tokens = sum(r["systems"][s]["context_tokens"] for r in rows) / max(1, len(rows))
        out["systems"][s] = {
            "label": label, "right": right, "wrong": wrong, "dont_know": idk, "tricked": tricked,
            "right_per_100": round(100 * right / len(real)), "wrong_per_100": round(100 * wrong / len(real)),
            "dont_know_per_100": round(100 * idk / len(real)),
            "tricked_per_10": round(10 * tricked / max(1, len(trick)), 1),
            "tokens_per_question": round(tokens)}
    # sending the whole history only works while it fits in one AI request, and costs this many times more per question
    ratio = round(out["systems"]["full+llm"]["tokens_per_question"] / max(1, out["systems"]["recallic+llm"]["tokens_per_question"]) / 10) * 10
    out["systems"]["full+llm"]["label"] += f" (only for short histories, {ratio}× the cost)"
    path = Path(args.run_dir) / f"plain_{args.conversation}.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
