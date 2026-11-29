"""
Compare a retrained reader (recall.answer_check.model) with the current one, on development data, in one command.

    nice -n 10 .venv/bin/python eval/reader_compare.py CANDIDATE_DIR OUT_DIR [--locomo .phase6_data/locomo/locomo10.json]

1. Threshold fit (dev only): eval/run_eval.py --fit-answer-check for both readers, the same policy as the live one
   (at most recall.max_false_abstain_rate of answerable dev questions with evidence served are refused).
   answer_check.default.json is restored afterwards, so the live setting never changes.
2. Each setting is then run on: the Gemini retrieval batches (run_eval --split fresh), the 90 update scenarios
   (gemini_upd1-3), and LoCoMo dev (eval/results/date_resolution/measure.py). Settings:
     current_live   deepset/roberta-base-squad2 at the live threshold (-2.721, from answer_check.default.json)
     current_refit  the same reader at the threshold refitted now (same code, same policy)
     candidate      the retrained reader at its own refitted threshold
   Comparing candidate with current_refit isolates the reader; current_live is the shipped reference.
3. summary.json and a printed table. All of this data has been looked at before (development data); a change
   that wins here must still be confirmed on an unseen batch (gemini_upd4) before it ships.

One job at a time, in sequence (fanless Mac).
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = sys.executable
import re as _re
_CFG = (pathlib.Path(__file__).resolve().parents[1] / "config.yaml").read_text()
CURRENT = _re.search(r'  answer_check:\n    enabled: true\n(?:    #[^\n]*\n)*    model: "([^"]+)"', _CFG).group(1)  # the live reader
EMB = "st:BAAI/bge-small-en-v1.5"
DEFAULT_JSON = ROOT / "backend/brain/features/answer_check.default.json"
UPDATES = ["gemini_upd1", "gemini_upd2", "gemini_upd3"]


def run(cmd, env=None, log=None):
    print("$", " ".join(map(str, cmd)), flush=True)
    with open(log, "a") if log else open(os.devnull, "w") as f:
        p = subprocess.run(list(map(str, cmd)), cwd=ROOT, env={**os.environ, **(env or {})}, stdout=f, stderr=subprocess.STDOUT)
    if p.returncode:
        sys.exit(f"failed ({p.returncode}): see {log}")


def config_for(model, threshold):
    """A copy of config.yaml with the reader's model and threshold set (first answer_check block only)."""
    text = (ROOT / "config.yaml").read_text()
    head, sep, tail = text.partition("  answer_check:\n    enabled: true\n")
    assert sep, "config.yaml answer_check block changed; update reader_compare.py"
    old_model = f'    model: "{CURRENT}"'
    assert old_model in tail and "\n    threshold: null" in tail, "answer_check block layout changed"
    if model != CURRENT:  # a local folder or another hub model: drop the live reader's pinned revision, if any
        tail = _re.sub(_re.escape(old_model) + r'[^\n]*\n    revision: "[^"]*"[^\n]*', old_model, tail, count=1)
    tail = tail.replace(old_model, f'    model: "{model}"', 1).replace("\n    threshold: null", f"\n    threshold: {threshold}", 1)
    f = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False)
    f.write(head + sep + tail)
    f.close()
    return f.name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidate", help="folder of the retrained reader (from training/reader/train_case_aug.py)")
    ap.add_argument("out")
    ap.add_argument("--locomo", default=str(ROOT / ".phase6_data/locomo/locomo10.json"))
    ap.add_argument("--reuse-current", default=None, metavar="EARLIER_OUT_DIR",
                    help="take the current reader's fit and results from an earlier run (same code and data) and "
                         "measure only the candidate")
    args = ap.parse_args()
    cand = str(pathlib.Path(args.candidate).resolve())
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "log.txt"

    live = json.loads(DEFAULT_JSON.read_text())
    assert live["model"] == CURRENT, "answer_check.default.json is not for the current reader"
    fit_file = out / "fit_dev.json"
    if args.reuse_current:
        prev = pathlib.Path(args.reuse_current)
        for f in prev.glob("current_*.json"):
            if not (out / f.name).exists():
                shutil.copy(f, out / f.name)
    if not fit_file.exists():
        backup = DEFAULT_JSON.read_bytes()
        try:
            models = cand if args.reuse_current else f"{CURRENT},{cand}"
            run([PY, "eval/run_eval.py", "--split", "dev", "--embedder", EMB, "--only", "retrieval",
                 "--fit-answer-check", models, "--locomo", args.locomo], log=log)
            fitted = json.loads(DEFAULT_JSON.read_text())
            if args.reuse_current:
                fitted["candidates"][CURRENT] = json.loads((prev / "fit_dev.json").read_text())["candidates"][CURRENT]
                fitted["current_reader_fit_from"] = str(prev)
            fit_file.write_text(json.dumps(fitted, indent=2))
        finally:
            DEFAULT_JSON.write_bytes(backup)
    fit = json.loads(fit_file.read_text())["candidates"]
    settings = {"current_live": (CURRENT, live["threshold"]),
                "current_refit": (CURRENT, round(fit[CURRENT]["policy_threshold"], 3)),
                "candidate": (cand, round(fit[cand]["policy_threshold"], 3))}

    summary = {"candidate": cand, "fit_dev": {k: {"auc": v["auc"], "policy": v["policy"], "threshold": v["policy_threshold"]}
                                              for k, v in fit.items()}, "settings": {}}
    for name, (model, t) in settings.items():
        cfg = config_for(model, t)
        env = {"RECALLIC_CONFIG": cfg}
        res = {"model": model, "threshold": t}
        f = out / f"{name}_fresh.json"
        if not f.exists():
            run([PY, "eval/run_eval.py", "--split", "fresh", "--embedder", EMB, "--only", "retrieval", "--json", f], env, log)
        res["gemini_retrieval"] = json.loads(f.read_text())["retrieval"]
        res["updates"] = {}
        for b in UPDATES:
            f = out / f"{name}_{b}.json"
            if not f.exists():
                run([PY, "eval/updates_eval.py", f, "--embedder", EMB, "--data", f"eval/data/fresh/updates/{b}.jsonl"], env, log)
            res["updates"][b] = json.loads(f.read_text())["summary"]["all"]
        f = out / f"{name}_locomo_dev.json"
        if not f.exists():
            run([PY, "eval/results/date_resolution/measure.py", args.locomo, f], env, log)
        res["locomo_dev"] = json.loads(f.read_text())["summary"]
        os.unlink(cfg)
        summary["settings"][name] = res
        json.dump(summary, open(out / "summary.json", "w"), indent=1)

    print(f"\n{'setting':14} {'thr':>7} | updates c/w/d (90) | gemini hit@1 ans_match false_decl abstain_acc | locomo dev traps_decl wrongly_decl F1")
    for name, r in summary["settings"].items():
        u = [sum(x.get(k, 0) for x in r["updates"].values()) for k in ("correct", "wrong", "declined")]
        g, lo = r["gemini_retrieval"], r["locomo_dev"]
        print(f"{name:14} {r['threshold']:7.3f} | {u[0]:3} / {u[1]:2} / {u[2]:3}      | {g['hit@1']:.3f} {g['answer_match']:.3f} "
              f"{g['false_abstain_rate']:.3f} {g['abstain_accuracy']:.3f} | {lo['adversarial_declined']:.3f} {lo['answerable_wrongly_declined']:.3f} "
              f"{lo['answer_f1']:.4f}")


if __name__ == "__main__":
    main()
