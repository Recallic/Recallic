"""
The shipped ranker with its lexical weight scaled, and a decline threshold fitted the way the shipped one was.

    nice -n 10 .venv/bin/python eval/ranker_variant.py LOCOMO10.json OUT_DIR [--scales 1,0.5]

Same data and procedure as `eval/run_eval.py --fit-ranker --locomo` (our dev retrieval scenarios + LoCoMo dev
conversations, top 40 candidates per query, leave-one-group-out folds at the shipped lam): in each fold the weights
are fitted on the other groups, the lexical weight is multiplied by the scale, and the held-out queries' top scores
are kept; the threshold is the max_false_abstain_rate quantile of those out-of-fold answerable top scores. The final
weights are the shipped weights with lexical scaled. Scale 1 must reproduce the shipped threshold (printed).
Writes OUT_DIR/ranker_lexical_<scale>.json; load one with RECALLIC_RANKER_MODEL=<path>.
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "benchmarks")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("locomo")
    ap.add_argument("out_dir")
    ap.add_argument("--scales", default="1,0.5")
    ap.add_argument("--refit", default=None, choices=["by_size", "equal"],
                    help="instead of scaling: refit the whole ranker with fit_model_cv and this group weighting "
                         "(equal: each group, i.e. each LoCoMo conversation and each dev scenario, counts the same)")
    args = ap.parse_args()
    import run_eval
    import locomo
    from backend.api.deps import get_memory_manager
    from backend.brain.memory_ranking import fit_ranker as fr, logistic
    from backend.brain.memory_ranking.ranker import DEFAULT_MODEL, FEATURES, Ranker

    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")
    groups = {}
    for r in run_eval.retrieval_queries(env, "dev", collect=True):
        groups.setdefault(r["scenario"], []).append(r["candidates"])
    groups.update(locomo.labelled_queries(get_memory_manager(), locomo.split_samples(json.load(open(args.locomo)), "dev")))
    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    if args.refit:
        model = fr.fit_model_cv(groups, source=DEFAULT_MODEL.get("source", "") + f" (refit, group_weighting={args.refit})",
                                max_candidates=run_eval.RANKER_CANDIDATES_PER_QUERY, group_weighting=args.refit)
        path = out / f"ranker_refit_{args.refit}.json"
        path.write_text(json.dumps(model, indent=2))
        print(f"refit {args.refit}: lam {model['lam']} | threshold {model['threshold']:.4f} | CV hit@{fr.ANSWER_K} "
              f"{model['cv_hit_at_k']:.4f} | answerable declined {model['cv_answerable_declined']:.3f}, unanswerable "
              f"declined {model['cv_unanswerable_declined']:.3f} -> {path}")
        print("weights:", {k: round(v, 3) for k, v in sorted(model["weights"].items(), key=lambda kv: -abs(kv[1]))})
        return
    prior = fr.prior_weights()
    keep = DEFAULT_MODEL.get("max_candidates_per_query") or run_eval.RANKER_CANDIDATES_PER_QUERY
    groups = {g: [sorted(q, key=lambda fy: -Ranker.score(fy[0], {"weights": prior, "threshold": 0.0}))[:keep] for q in qs]
              for g, qs in groups.items()}
    lam = DEFAULT_MODEL["lam"]
    names = list(groups)
    folds = {}
    for held in names:
        f, y, w = fr._balanced(groups, [g for g in names if g != held], False)
        folds[held] = logistic.fit(f, y, prior, FEATURES, lam=lam, sample_weight=w)

    rate = fr.max_false_abstain_rate()
    for scale in [float(s) for s in args.scales.split(",")]:
        oof = {"all": [o for held in names for o in
                       (fr._top_and_hit(q, {**folds[held], "lexical": folds[held]["lexical"] * scale})
                        for q in groups[held] if q)]}
        t = fr.threshold_for(oof, rate)
        false_d, true_d = fr.decline_rates(oof, t)
        hit = sum(h for _, h, a in oof["all"] if a) / max(1, sum(1 for *_, a in oof["all"] if a))
        weights = dict(DEFAULT_MODEL["weights"], lexical=DEFAULT_MODEL["weights"]["lexical"] * scale)
        model = {**{k: v for k, v in DEFAULT_MODEL.items() if k not in ("weights", "threshold")},
                 "weights": weights, "threshold": t, "cv_hit_at_k": hit,
                 "cv_answerable_declined": false_d, "cv_unanswerable_declined": true_d,
                 "variant": f"shipped ranker, lexical weight x{scale}; threshold refitted out-of-fold at the shipped lam"}
        path = out / f"ranker_lexical_{scale}.json"
        path.write_text(json.dumps(model, indent=2))
        print(f"lexical x{scale}: threshold {t:.4f} (shipped {DEFAULT_MODEL['threshold']:.4f}) | CV hit@"
              f"{fr.ANSWER_K} {hit:.4f} | answerable declined {false_d:.3f}, unanswerable declined {true_d:.3f} -> {path}",
              flush=True)


if __name__ == "__main__":
    main()
