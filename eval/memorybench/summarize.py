"""Write summary.json (what the site shows) from MemoryBench's report.json, unchanged numbers only.

    python eval/memorybench/summarize.py eval/results/memorybench/longmemeval-s-2026-12-06
"""
import json
import sys
from pathlib import Path

run = Path(sys.argv[1])
r = json.loads((run / "report.json").read_text())
types = {k: {"total": v["total"], "correct": v["correct"], "hit_at_10": v["retrieval"]["hitAtK"]}
         for k, v in r["byQuestionType"].items()}
out = {
    "run_id": r["runId"], "benchmark": r["benchmark"], "provider": r["provider"],
    "answering_model": r["answeringModel"], "judge": r["judge"], "finished": r["timestamp"],
    "total": r["summary"]["totalQuestions"], "correct": r["summary"]["correctCount"],
    "hit_at_10": r["retrieval"]["hitAtK"], "mrr": r["retrieval"]["mrr"],
    "context_tokens_mean": r["tokens"]["avgContextTokens"],
    "search_ms_median": r["latency"]["search"]["median"],
    "by_type": types,
}
(run / "summary.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, indent=2))
