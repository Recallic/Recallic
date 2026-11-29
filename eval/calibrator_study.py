"""
Learned decline calibrator, offline study (research roadmap step 2; Kamath, Jia, Liang 2020). Development data only.

    nice -n 10 .venv/bin/python eval/calibrator_study.py LOCOMO10.json OUT_DIR [--ranker FILE]

1. Collect: recall runs with the reader's decline threshold open (recall.answer_check.threshold -1e9), on our dev
   retrieval scenarios and the LoCoMo dev conversations. Per question, the signals recall already computes:
   reader margins (counted, best, second), answer length, how many memories the reader answered from, ranker score
   of the top memory and its gap to the second, the top memory's semantic and lexical scores, question shape.
   Label: 1 = answerable and the answer comes from an evidence memory (LoCoMo) / contains the expected value (dev
   scenarios); 0 = trick question (LoCoMo category 5 / dev query with no answer); other answerable questions are
   left out of training and reported separately.
2. Compare, leave-one-group-out (each LoCoMo conversation and each dev scenario is one group, never scored by a
   model fitted on it): the reader margin alone (today's rule, threshold refitted the same way) vs a logistic
   calibrator over all signals. Both thresholds keep the same share of label-1 questions answered (95%, the live
   policy); the comparison is how many trick questions each then declines.
"""
import argparse
import contextlib
import io
import json
import math
import os
import pathlib
import re
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "benchmarks")]

KEEP = 0.95
NON_FEATURES = ("group", "question", "label", "kind", "category", "answer", "gold", "f1", "correct")
WH = ["who", "what", "when", "where", "which", "why", "how many", "how long", "how"]


def _logit(p):
    p = min(max(float(p), 1e-9), 1 - 1e-9)
    return math.log(p / (1 - p))


def open_config():
    text = (ROOT / "config.yaml").read_text()
    head, sep, tail = text.partition("  answer_check:\n    enabled: true\n")
    assert sep and "\n    threshold: null" in tail, "config.yaml answer_check block changed"
    tail = tail.replace("\n    threshold: null", "\n    threshold: -1000000000.0", 1)
    f = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False)
    f.write(head + sep + tail)
    f.close()
    return f.name


def signals(out, question):
    ac = (out.get("debug") or {}).get("answer_check") or {}
    mems = out.get("memories") or []
    margins = sorted([m.get("answer_margin") for m in mems if m.get("answer_margin") is not None], reverse=True)
    cands = out.get("_candidates") or []
    rel = [c.get("relevance", 0.0) for c in cands[:2]]
    top = cands[0]["features"] if cands and cands[0].get("features") else {}
    answer = ((out.get("answer") or {}).get("text") or "")
    q = question.lower()
    wh = next((w for w in WH if q.startswith(w) or f" {w} " in f" {q} "), "other")
    f = {"counted_margin": max(ac.get("counted_margin", -100.0), -20.0),
         "best_margin": max(ac.get("best_margin", -100.0), -20.0) if ac.get("best_margin") not in (None, float("-inf")) else -20.0,
         "second_margin": max(margins[1], -20.0) if len(margins) > 1 else -20.0,
         "n_answered": sum(1 for x in margins if x > -2.721),
         "answer_words": min(len(answer.split()), 12),
         "has_answer": float(bool(answer)),
         "top_relevance": _logit(rel[0]) if rel else -20.0,
         "relevance_gap": (_logit(rel[0]) - _logit(rel[1])) if len(rel) > 1 else 5.0,
         "top_semantic": top.get("semantic", 0.0), "top_lexical": top.get("lexical", 0.0),
         "top_entity_match": top.get("entity_match", 0.0), "question_words": min(len(q.split()), 25)}
    for w in WH + ["other"]:
        f[f"wh_{w.replace(' ', '_')}"] = float(wh == w)
    return f


_VERIFIER = None


def verify_signals(out, question):
    """The answer verifier (cross-encoder/qnli-electra-base, as in cautious mode) on the memories the reader answered
    from: its score for the memory the answer came from, and the best over the top 3 answered memories (logits)."""
    global _VERIFIER
    from backend.brain.features.answer_verify import AnswerVerifier, premise
    from backend.brain.memory.recall_engine import reader_speaker
    if _VERIFIER is None:
        _VERIFIER = AnswerVerifier("cross-encoder/qnli-electra-base")
    by_id = {c["id"]: c for c in out.get("_candidates") or []}
    answered = [m for m in out.get("memories") or [] if m.get("answer") and m.get("answer_margin") is not None][:3]
    if not answered:
        return {"verify_answer_memory": -12.0, "verify_best_top3": -12.0}
    prem = [premise(m.get("content", ""), reader_speaker(by_id.get(m["id"], m))) for m in answered]
    z = [_logit(p) for p in _VERIFIER.scores(question, prem)]
    return {"verify_answer_memory": max(z[0], -12.0), "verify_best_top3": max(max(z), -12.0)}


def collect(locomo_path, ranker=None):
    os.environ["RECALLIC_CONFIG"] = open_config()
    if ranker:
        os.environ["RECALLIC_RANKER_MODEL"] = ranker
    import run_eval
    import locomo
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    rows = []
    for n, sc in enumerate(run_eval.load("dev", "retrieval")):
        user = f"cal_{n}"
        with contextlib.redirect_stdout(io.StringIO()):
            for m in sc["memories"]:
                mm.store(user, m)
        for q in sc["queries"]:
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, q["q"], limit=5, return_candidates=True)
            exp = q.get("expect")
            ans = ((out.get("answer") or {}).get("text") or "").lower()
            label = 0 if exp is None else (1 if exp.lower() in ans or any(exp.lower() in (m.get("content") or "").lower()
                                                                           for m in (out.get("memories") or [])[:1]) else None)
            rows.append({"group": f"dev:{sc.get('name', n)}", "question": q["q"], "label": label,
                         "kind": "trap" if exp is None else "answerable", "answer": ans or None, "gold": exp,
                         "correct": (0 if exp is None else (1 if ans and exp.lower() in ans else (0 if ans else None))),
                         **signals(out, q["q"]), **verify_signals(out, q["q"])})
    for sample in locomo.split_samples(json.load(open(locomo_path)), "dev"):
        user, m2d = locomo.ingest(mm, sample)
        for qa in sample["qa"]:
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, qa["question"], limit=10, return_candidates=True)
            trap = str(qa.get("category")) == "5"
            ev = locomo.norm_evidence(qa.get("evidence"))
            mems = out.get("memories") or []
            src = next((m for m in mems if m.get("answer") and m.get("answer_margin") is not None), None)
            from_ev = bool(src and set(m2d.get(src["id"], [])) & ev)
            answer = (out.get("answer") or {}).get("text") or (src or {}).get("answer")
            f = f1(answer, qa.get("answer")) if not trap and answer else 0.0
            rows.append({"group": f"locomo:{sample.get('sample_id')}", "question": qa["question"],
                         "label": 0 if trap else (1 if from_ev else None), "kind": "trap" if trap else "answerable",
                         "category": str(qa.get("category")), "answer": answer, "gold": qa.get("answer"), "f1": f,
                         # right / wrong answer (LoCoMo token F1 against the gold answer); partial ones left out
                         "correct": 0 if trap else (1 if f >= 0.5 else (0 if answer and f == 0 else None)),
                         **signals(out, qa["question"]), **verify_signals(out, qa["question"])})
    return rows


def f1(a, g):
    """LoCoMo-style token F1 (same as eval/results/date_resolution/measure.py)."""
    import collections
    tk = lambda x: [t for t in re.sub(r"[^a-z0-9 ]", " ", str(x).lower()).split()
                    if t not in ("a", "an", "the", "of", "to", "in", "on", "and", "her", "his", "their")]
    a, g = tk(a or ""), tk(g)
    common = sum((collections.Counter(a) & collections.Counter(g)).values())
    return 0.0 if not common else 2 * common / (len(a) + len(g))


def policy_threshold(scores_pos):
    s = np.sort(scores_pos)
    return float(s[int(math.floor((1 - KEEP) * len(s)))]) if len(s) else 0.0


def evaluate(rows):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    feats = [k for k in rows[0] if k not in NON_FEATURES]
    lab = [r for r in rows if r["label"] is not None]
    groups = sorted({r["group"] for r in lab})
    oof_cal, oof_base = {}, {}
    for g in groups:
        tr = [r for r in lab if r["group"] != g]
        X = np.array([[r[k] for k in feats] for r in tr])
        y = np.array([r["label"] for r in tr])
        sc = StandardScaler().fit(X)
        clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(sc.transform(X), y)
        t_cal = policy_threshold(clf.decision_function(sc.transform(X))[y == 1])
        t_base = policy_threshold(np.array([r["counted_margin"] for r in tr if r["label"] == 1]))
        for r in rows:
            if r["group"] == g:
                z = float(clf.decision_function(sc.transform(np.array([[r[k] for k in feats]])))[0])
                oof_cal[id(r)] = z >= t_cal
                oof_base[id(r)] = r["counted_margin"] >= t_base

    def rates(ans, rs):
        pos = [r for r in rs if r["label"] == 1]
        trap = [r for r in rs if r["kind"] == "trap"]
        other = [r for r in rs if r["label"] is None]
        return {"answerable_with_evidence_answered": round(np.mean([ans[id(r)] for r in pos]), 4) if pos else None,
                "traps_declined": round(np.mean([not ans[id(r)] for r in trap]), 4) if trap else None,
                "other_answerable_answered": round(np.mean([ans[id(r)] for r in other]), 4) if other else None,
                "n_pos": len(pos), "n_trap": len(trap), "n_other": len(other)}
    res = {}
    for name, part in [("all", rows), ("locomo", [r for r in rows if r["group"].startswith("locomo")]),
                       ("dev_scenarios", [r for r in rows if r["group"].startswith("dev")])]:
        if part:
            res[name] = {"reader_margin_only": rates(oof_base, part), "calibrator": rates(oof_cal, part)}
    X = np.array([[r[k] for k in feats] for r in lab])
    y = np.array([r["label"] for r in lab])
    sc = StandardScaler().fit(X)
    clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(sc.transform(X), y)
    res["coefficients_standardised"] = dict(sorted(zip(feats, map(lambda v: round(float(v), 3), clf.coef_[0])),
                                                   key=lambda kv: -abs(kv[1])))
    return res


def evaluate_correct(rows):
    """
    The decision that matters: right answers kept vs wrong answers (trick questions and wrong answers to real
    questions) declined. Label = row["correct"]; both rules keep 95% of right answers in each training fold.
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    feats = [k for k in rows[0] if k not in NON_FEATURES]
    lab = [r for r in rows if r.get("correct") is not None]
    groups = sorted({r["group"] for r in lab})
    ans_cal, ans_base = {}, {}
    for g in groups:
        tr = [r for r in lab if r["group"] != g]
        X = np.array([[r[k] for k in feats] for r in tr])
        y = np.array([r["correct"] for r in tr])
        sc = StandardScaler().fit(X)
        clf = LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced").fit(sc.transform(X), y)
        t_cal = policy_threshold(clf.decision_function(sc.transform(X))[y == 1])
        t_base = policy_threshold(np.array([r["counted_margin"] for r in tr if r["correct"] == 1]))
        for r in rows:
            if r["group"] == g:
                ans_cal[id(r)] = float(clf.decision_function(sc.transform(np.array([[r[k] for k in feats]])))[0]) >= t_cal
                ans_base[id(r)] = r["counted_margin"] >= t_base

    def rates(ans, rs):
        right = [r for r in rs if r.get("correct") == 1]
        traps = [r for r in rs if r["kind"] == "trap"]
        wrong = [r for r in rs if r.get("correct") == 0 and r["kind"] != "trap"]
        partial = [r for r in rs if r.get("correct") is None and r["kind"] != "trap"]
        m = lambda xs, f: round(float(np.mean([f(r) for r in xs])), 4) if xs else None
        return {"right_answers_kept": m(right, lambda r: ans[id(r)]), "traps_declined": m(traps, lambda r: not ans[id(r)]),
                "wrong_answers_to_real_questions_declined": m(wrong, lambda r: not ans[id(r)]),
                "partial_answers_kept": m(partial, lambda r: ans[id(r)]),
                "n_right": len(right), "n_traps": len(traps), "n_wrong": len(wrong), "n_partial": len(partial)}
    res = {}
    for name, part in [("all", rows), ("locomo", [r for r in rows if r["group"].startswith("locomo")]),
                       ("dev_scenarios", [r for r in rows if r["group"].startswith("dev")])]:
        if part:
            res[name] = {"reader_margin_only": rates(ans_base, part), "calibrator": rates(ans_cal, part)}
    return res


def curve(rows, keeps=(0.95, 0.90, 0.85, 0.80)):
    """
    Right answers kept vs wrong answers declined for several decision rules, compared at exactly the same share of
    right answers kept. Learned rules are scored out-of-fold (leave one conversation / scenario out); every rule's
    threshold is then set on the pooled out-of-fold scores, so all rules get the same (slightly optimistic) choice.
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    lab = [r for r in rows if r.get("correct") is not None]
    all_feats = [k for k in rows[0] if k not in NON_FEATURES]
    no_verify = [k for k in all_feats if not k.startswith("verify_")]

    def oof(feats):
        out = {}
        for g in sorted({r["group"] for r in lab}):
            tr = [r for r in lab if r["group"] != g]
            X = np.array([[r[k] for k in feats] for r in tr]); y = np.array([r["correct"] for r in tr])
            sc = StandardScaler().fit(X)
            clf = LogisticRegression(max_iter=2000, class_weight="balanced").fit(sc.transform(X), y)
            for r in lab:
                if r["group"] == g:
                    out[id(r)] = float(clf.decision_function(sc.transform(np.array([[r[k] for k in feats]])))[0])
        return out
    rules = {"reader_margin": {id(r): r["counted_margin"] for r in lab},
             "verifier_alone": {id(r): r["verify_answer_memory"] for r in lab},
             "calibrator_without_verifier": oof(no_verify),
             "calibrator_with_verifier": oof(all_feats)}
    right = [r for r in lab if r["correct"] == 1]
    traps = [r for r in lab if r["kind"] == "trap"]
    wrong = [r for r in lab if r["correct"] == 0 and r["kind"] != "trap"]
    res = {"n_right": len(right), "n_traps": len(traps), "n_wrong_answers": len(wrong), "rules": {}}
    for name, sc in rules.items():
        res["rules"][name] = {}
        for keep in keeps:
            t = np.sort([sc[id(r)] for r in right])[int((1 - keep) * len(right))]
            res["rules"][name][f"keep_{int(keep * 100)}"] = {
                "traps_declined": int(sum(sc[id(r)] < t for r in traps)),
                "wrong_answers_declined": int(sum(sc[id(r)] < t for r in wrong))}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("locomo")
    ap.add_argument("out_dir")
    ap.add_argument("--ranker", default=None, help="a ranker file (RECALLIC_RANKER_MODEL), e.g. the lexical x0.5 variant")
    ap.add_argument("--no-question-features", action="store_true",
                    help="leave out question-shape signals (wh-word, length), which may be dataset quirks")
    args = ap.parse_args()
    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tag = (pathlib.Path(args.ranker).stem if args.ranker else "shipped") + "_with_verifier"
    rows_file = out / f"rows_{tag}.json"
    if rows_file.exists():
        rows = json.loads(rows_file.read_text())
    else:
        rows = collect(args.locomo, args.ranker)
        rows_file.write_text(json.dumps(rows))
    if args.no_question_features:
        drop = [k for k in rows[0] if k.startswith("wh_") or k == "question_words"]
        rows = [{k: v for k, v in r.items() if k not in drop} for r in rows]
        tag += "_no_question_features"
    res = {"evidence_labels": evaluate(rows), "correctness_labels": evaluate_correct(rows), "equal_keep_curve": curve(rows)}
    (out / f"study_{tag}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
