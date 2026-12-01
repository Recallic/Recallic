"""
Second-model check of generated update pairs: a different model than the one that wrote each pair judges, from the
question and the two messages alone, whether the later message replaces the earlier fact. Pairs whose label the judge
disagrees with are dropped (generated "implicit" updates are sometimes really two facts that both stay true).

    nice -n 10 .venv/bin/python training/update_classifier/verify_pairs.py

Reads .phase6_data/update_pairs/*_implicit.jsonl; writes .phase6_data/update_pairs/verified_implicit.jsonl (kept pairs,
with the judge's verdict) and prints agreement per kind. Free tier (Groq); resumable.
"""
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase6.common import DATA, Teacher, env  # noqa: E402

SRC = sorted((DATA / "update_pairs").glob("*_implicit.jsonl"))
OUT = DATA / "update_pairs" / "verified_implicit.jsonl"
SYSTEM = """You check test data for a personal assistant's memory. Given a question the user asks about their own
current situation and two messages the user sent (earlier, then later), decide: does the LATER message make the
fact in the EARLIER message no longer the answer to the question? Answer "replaces" only if, after the later message,
the earlier value is no longer true for what the question asks (same purpose, same owner, only one can be true). If both
can still be true, or the later message is about someone else, or nothing has changed yet, answer "keeps".
Reply as JSON: {"verdict": "replaces" | "keeps", "why": "<at most 12 words>"}"""
# the judge is the other generator model, so no pair is judged by the model that wrote it
JUDGE = {"openai/gpt-oss-120b": "qwen/qwen3.8-27b", "qwen/qwen3.8-27b": "openai/gpt-oss-120b"}


def key_of(p):
    return f"{p['earlier']}||{p['later']}||{p['question']}"


def main():
    done = {}
    if OUT.exists():
        for l in open(OUT):
            r = json.loads(l)
            done[key_of(r)] = r
    rows = [json.loads(l) for f in SRC for l in open(f)]
    todo = [r for r in rows if key_of(r) not in done and r["subkind"] in ("replaces_implicit", "both_true_lookalike")]
    keep_as_is = [r for r in rows if r["subkind"] not in ("replaces_implicit", "both_true_lookalike")]
    print(f"{len(rows)} pairs; to judge {len(todo)}; family/not_yet kept as built: {len(keep_as_is)}", flush=True)
    lock = threading.Lock()
    keys = [k for k in ("GROQ_API_KEY", "GROQ_NEW") if env().get(k)]
    jobs = {}
    for r in todo:
        jobs.setdefault((JUDGE[r["generator"]], keys[hash(key_of(r)) % len(keys)]), []).append(r)

    def work(model, key_name, items):
        t = Teacher(key=env()[key_name], model=model)
        for i, r in enumerate(items, 1):
            res = t.chat(SYSTEM, f"Question: {r['question']}\nEarlier message: {r['earlier']}\nLater message: {r['later']}",
                         max_tokens=200) or {}
            v = res.get("verdict") if isinstance(res, dict) else None
            if v not in ("replaces", "keeps"):
                continue
            r2 = dict(r, judge=model, judge_verdict=v, judge_why=res.get("why", ""))
            with lock:
                with open(OUT, "a") as f:
                    f.write(json.dumps(r2, ensure_ascii=False) + "\n")
                if i % 50 == 0:
                    print(f"{model}@{key_name}: {i}/{len(items)}", flush=True)

    threads = [threading.Thread(target=work, args=(m, k, items)) for (m, k), items in jobs.items()]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    judged = [json.loads(l) for l in open(OUT)] if OUT.exists() else []
    for sk, want in (("replaces_implicit", "replaces"), ("both_true_lookalike", "keeps")):
        sub = [r for r in judged if r["subkind"] == sk]
        agree = sum(r["judge_verdict"] == want for r in sub)
        print(f"{sk}: judge agrees on {agree}/{len(sub)}")


if __name__ == "__main__":
    main()
