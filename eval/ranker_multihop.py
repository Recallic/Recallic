"""
Why does the ranker put multi-hop evidence lower than plain vector search does? LoCoMo DEV only.

    nice -n 10 .venv/bin/python eval/ranker_multihop.py LOCOMO10.json OUT.json

For every answerable question (categories 1-4) with marked evidence, recall runs once with its candidates returned.
Ranks of the best evidence memory under three orders:
  vector     the semantic feature alone (cosine similarity)
  ranker     the learned relevance score (backend/brain/memory_ranking, logistic over FEATURES)
  final      recall's order after everything that follows the score (update promotion, truth, hops)
Per question, each feature's push against the evidence: weight * (feature of the best evidence memory - feature of
the top non-evidence memory ranked above it by the ranker); averaged per category (negative = pushes it down).
"""
import argparse
import collections
import contextlib
import io
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "benchmarks")]


LEXICAL_MULTIPLIERS = (1.0, 0.75, 0.5, 0.25, 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("locomo")
    ap.add_argument("out")
    args = ap.parse_args()
    import run_eval
    import locomo
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend.api.deps import get_memory_manager, reset
    from backend.brain.memory_ranking.ranker import FEATURES, Ranker
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    w = Ranker.model()["weights"]

    rows = []
    for sample in locomo.split_samples(json.load(open(args.locomo)), "dev"):
        user, m2d = locomo.ingest(mm, sample)
        d2m = collections.defaultdict(set)
        for mid, dias in m2d.items():
            for d in dias:
                d2m[d].add(mid)
        for qa in sample["qa"]:
            cat = str(qa.get("category"))
            if cat == "5":
                continue
            ev_d = locomo.norm_evidence(qa.get("evidence"))
            ev = set().union(*(d2m[d] for d in ev_d)) if ev_d else set()
            if not ev:
                continue
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, qa["question"], limit=10, return_candidates=True)
            cands = [c for c in out.get("_candidates") or [] if c.get("features")]
            if not any(c["id"] in ev for c in cands):
                continue
            # the ranker's linear score (logit); Ranker.score is its sigmoid, so the order is the same
            score = {c["id"]: w["bias"] + sum(w[k] * c["features"].get(k, 0.0) for k in FEATURES) for c in cands}

            def rank(order):
                return next(i + 1 for i, c in enumerate(order) if c["id"] in ev)
            by_vec = sorted(cands, key=lambda c: -c["features"].get("semantic", 0.0))
            by_rank = sorted(cands, key=lambda c: -score[c["id"]])
            best_ev = next(c for c in by_rank if c["id"] in ev)
            above = [c for c in by_rank if c["id"] not in ev and score[c["id"]] > score[best_ev["id"]]]
            push = {}
            if above:
                top = above[0]
                push = {k: w[k] * (best_ev["features"].get(k, 0.0) - top["features"].get(k, 0.0)) for k in FEATURES}
            alt = {}
            for mult in LEXICAL_MULTIPLIERS:  # the ranker with the lexical weight scaled
                s2 = {c["id"]: score[c["id"]] + (mult - 1) * w["lexical"] * c["features"].get("lexical", 0.0) for c in cands}
                alt[str(mult)] = rank(sorted(cands, key=lambda c: -s2[c["id"]]))
            rows.append({"category": cat, "question": qa["question"], "n_evidence": len(ev), "lexical_scaled": alt,
                         "vector": rank(by_vec), "ranker": rank(by_rank), "final": rank(cands),
                         "push": push, "evidence_features": best_ev["features"],
                         "top_wrong": above[0]["content"][:160] if above else None,
                         "evidence": best_ev["content"][:160]})

    res = {}

    def at_alt(rs, m, k):
        return round(sum(r["lexical_scaled"][m] <= k for r in rs) / len(rs), 3)
    for c in ["1", "2", "3", "4"]:
        rs = [r for r in rows if r["category"] == c]
        at = lambda k, key: round(sum(r[key] <= k for r in rs) / len(rs), 3)
        pushed = [r["push"] for r in rs if r["push"]]
        res[c] = {"n": len(rs),
                  **{f"{key}@{k}": at(k, key) for key in ("vector", "ranker", "final") for k in (1, 10)},
                  "lexical_scaled@1/@10": {m: [at_alt(rs, m, 1), at_alt(rs, m, 10)] for m in map(str, LEXICAL_MULTIPLIERS)},
                  "ranker_worse_than_vector": round(sum(r["ranker"] > r["vector"] for r in rs) / len(rs), 3),
                  "ranker_better_than_vector": round(sum(r["ranker"] < r["vector"] for r in rs) / len(rs), 3),
                  "mean_push": {k: round(statistics.mean(p[k] for p in pushed), 3) for k in FEATURES} if pushed else {},
                  "mean_evidence_feature": {k: round(statistics.mean(r["evidence_features"].get(k, 0.0) for r in rs), 3)
                                            for k in FEATURES}}
    json.dump({"weights": w, "summary": res, "rows": rows}, open(args.out, "w"), indent=1)
    for c, s in res.items():
        print(f"cat {c} n={s['n']} vector@1 {s['vector@1']} ranker@1 {s['ranker@1']} final@1 {s['final@1']} | "
              f"vector@10 {s['vector@10']} ranker@10 {s['ranker@10']} final@10 {s['final@10']} | "
              f"ranker worse {s['ranker_worse_than_vector']} better {s['ranker_better_than_vector']}")
        print("   lexical weight x m -> @1/@10:", "  ".join(f"{m}: {v[0]}/{v[1]}" for m, v in s["lexical_scaled@1/@10"].items()))
        top = sorted(s["mean_push"].items(), key=lambda kv: kv[1])[:5]
        print("   pushes evidence down most:", ", ".join(f"{k} {v:+.2f}" for k, v in top))


if __name__ == "__main__":
    main()
