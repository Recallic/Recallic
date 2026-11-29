"""
Where does recall lose the evidence? LoCoMo DEV only (research roadmap step 4).

    nice -n 10 .venv/bin/python eval/pool_audit.py LOCOMO10.json OUT.json [--deep 1000]

For every answerable question (categories 1-4) with marked evidence, follows the evidence memories through recall:
  lexical@pool / vector@pool   an evidence memory is among the candidates lexical (FTS) or vector search returns
                               at the configured depth (recall.candidate_pool)
  pool                         ... in their union, the candidate pool the ranker scores
  deeper                       not in the pool, but lexical or vector search finds it within --deep results
                               (a deeper pool would let the ranker see it; its rank there is recorded)
  ranked@1/3/10                position of the best-ranked evidence memory after scoring (all candidates)
  served@10                    an evidence memory is among the 10 memories recall returns
Search uses the question as asked (recall may rewrite it for aliases and "she" -> "I"; small difference).
"""
import argparse
import collections
import contextlib
import io
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "benchmarks")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("locomo")
    ap.add_argument("out")
    ap.add_argument("--deep", type=int, default=1000)
    args = ap.parse_args()
    import run_eval
    import locomo
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend import settings
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    eng = mm.recall_engine
    pool = int(settings.get("recall.candidate_pool", 200))

    rows = []
    for sample in locomo.split_samples(json.load(open(args.locomo)), "dev"):
        user, m2d = locomo.ingest(mm, sample)
        d2m = collections.defaultdict(set)
        for mid, dias in m2d.items():
            for d in dias:
                d2m[d].add(mid)
        n_mem = len(m2d)
        for qa in sample["qa"]:
            cat = str(qa.get("category"))
            if cat == "5":
                continue
            ev_d = locomo.norm_evidence(qa.get("evidence"))
            ev = set().union(*(d2m[d] for d in ev_d)) if ev_d else set()
            if not ev:
                continue
            q = qa["question"]
            lex = [c["id"] for c in eng.episodic.search(user, q, agent_id="default_agent", limit=args.deep)]
            vec = [mid for mid, _ in eng.semantic.search(user, q, top_k=args.deep, vector=eng.semantic.embed(q))]
            first = lambda ids: next((i + 1 for i, x in enumerate(ids) if x in ev), None)
            lex_r, vec_r = first(lex), first(vec)
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, q, limit=10, return_candidates=True)
            ranked = [c["id"] for c in out.get("_candidates") or []]
            served = [m["id"] for m in out.get("memories") or []]
            rows.append({"category": cat, "question": q, "n_evidence": len(ev), "n_memories": n_mem,
                         "lexical_rank": lex_r, "vector_rank": vec_r, "pool_size": len(ranked),
                         "in_pool": any(x in ev for x in ranked), "ranked": first(ranked),
                         "served": any(x in ev for x in served), "status": out.get("status")})

    def summary(rs):
        n = len(rs)
        pct = lambda k: round(sum(1 for r in rs if k(r)) / n, 4) if n else None
        return {"n": n,
                "lexical@pool": pct(lambda r: r["lexical_rank"] and r["lexical_rank"] <= pool),
                "vector@pool": pct(lambda r: r["vector_rank"] and r["vector_rank"] <= pool),
                "pool": pct(lambda r: r["in_pool"]),
                "not_in_pool_but_deeper": pct(lambda r: not r["in_pool"] and any(
                    x and pool < x <= args.deep for x in (r["lexical_rank"], r["vector_rank"]))),
                "not_found_at_all": pct(lambda r: not r["in_pool"] and not r["lexical_rank"] and not r["vector_rank"]),
                "ranked@1": pct(lambda r: r["ranked"] and r["ranked"] <= 1),
                "ranked@3": pct(lambda r: r["ranked"] and r["ranked"] <= 3),
                "ranked@10": pct(lambda r: r["ranked"] and r["ranked"] <= 10),
                "served@10": pct(lambda r: r["served"]),
                "median_memories_per_conversation": sorted(r["n_memories"] for r in rs)[n // 2] if n else None}

    res = {"pool": pool, "deep": args.deep, "all": summary(rows)}
    for c in sorted({r["category"] for r in rows}):
        res[f"category_{c}"] = summary([r for r in rows if r["category"] == c])
    json.dump({"summary": res, "rows": rows}, open(args.out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
