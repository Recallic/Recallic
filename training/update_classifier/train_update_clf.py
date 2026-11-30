"""
Update classifier (research roadmap step 6): given a question and two of the user's messages (earlier, later), does the
later message REPLACE the fact the question asks about? Recall uses it to drop outdated memories before reading.

    python train_update_clf.py OUT_DIR --pairs pairs.jsonl --gemini gemini_eval.jsonl [--epochs 3]

Training data: pairs written by open-weight models (training/update_classifier/generate.py), label from how each pair
was built: kind "replaces" -> 1; "not_yet", "both_true", "other_person" -> 0. Each "replaces" pair also gives a reversed
copy (later first) labelled 0, so the model learns that order matters. 10% of personas are held out for validation.

Independent check: the Gemini-written update scenarios (eval/data/fresh/updates, other model family, never trained on):
first message vs last message with the scenario's question; "update" scenarios -> 1, "both_true"/"unrelated" -> 0.

Base model: cross-encoder/nli-deberta-v3-base (an entailment model; a new 2-way head). Plain PyTorch loop, fp32 (DeBERTa
v3 is unstable in fp16). Output: model folder + metrics.json (validation and Gemini accuracy, precision/recall of
"replaces", per kind, and a threshold sweep so recall can use a high-precision cut-off).
"""
import argparse
import hashlib
import json
import math
import pathlib
import random
import time

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

BASE = "cross-encoder/nli-deberta-v3-base"


def text(q, earlier, later):
    return f"Question: {q}\nEarlier message: {earlier}\nLater message: {later}"


def examples(pairs):
    out = []
    for p in pairs:
        y = 1 if p["kind"] == "replaces" else 0
        out.append({"x": text(p["question"], p["earlier"], p["later"]), "y": y, "kind": p["kind"], "persona": p.get("persona", "")})
        if y == 1:  # order matters: the earlier message does not replace the later one
            out.append({"x": text(p["question"], p["later"], p["earlier"]), "y": 0, "kind": "replaces_reversed",
                        "persona": p.get("persona", "")})
    return out


def batches(tok, rows, bs, max_len, shuffle, rng):
    idx = list(range(len(rows)))
    if shuffle:
        rng.shuffle(idx)
    for i in range(0, len(idx), bs):
        b = [rows[j] for j in idx[i:i + bs]]
        enc = tok([r["x"] for r in b], truncation=True, max_length=max_len, padding=True, return_tensors="pt")
        yield enc, torch.tensor([r["y"] for r in b])


@torch.no_grad()
def scores(model, tok, rows, device, max_len=256):
    model.eval()
    out = []
    for enc, _ in batches(tok, rows, 64, max_len, False, None):
        logits = model(**{k: v.to(device) for k, v in enc.items()}).logits.float()
        out += torch.softmax(logits, -1)[:, 1].cpu().tolist()
    model.train()
    return out


def report(rows, p, t=0.5):
    tp = sum(1 for r, s in zip(rows, p) if s >= t and r["y"] == 1)
    fp = sum(1 for r, s in zip(rows, p) if s >= t and r["y"] == 0)
    fn = sum(1 for r, s in zip(rows, p) if s < t and r["y"] == 1)
    acc = sum(1 for r, s in zip(rows, p) if (s >= t) == (r["y"] == 1)) / max(1, len(rows))
    kinds = {}
    for k in sorted({r["kind"] for r in rows}):
        sub = [(r, s) for r, s in zip(rows, p) if r["kind"] == k]
        kinds[k] = round(sum(1 for r, s in sub if (s >= t) == (r["y"] == 1)) / len(sub), 4)
    return {"n": len(rows), "accuracy": round(acc, 4), "replaces_precision": round(tp / max(1, tp + fp), 4),
            "replaces_recall": round(tp / max(1, tp + fn), 4), "accuracy_by_kind": kinds}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--pairs", default="pairs.jsonl")
    ap.add_argument("--gemini", default="gemini_eval.jsonl")
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--max-train", type=int, default=None, help="quick checks only")
    ap.add_argument("--seed", type=int, default=13)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    torch.manual_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    print("device:", device, flush=True)

    pairs = [json.loads(l) for l in open(args.pairs) if l.strip()]
    held = lambda p: int(hashlib.sha256(p.get("persona", "").encode()).hexdigest(), 16) % 10 == 0
    train = examples([p for p in pairs if not held(p)])
    val = examples([p for p in pairs if held(p)])
    if args.max_train:
        rng.shuffle(train)
        train = train[: args.max_train]
    gem = [{"x": text(g["question"], g["earlier"], g["later"]), "y": g["label"], "kind": g["group"]}
           for g in (json.loads(l) for l in open(args.gemini) if l.strip())]
    print(f"train {len(train)} | validation {len(val)} (held-out personas) | gemini check {len(gem)}", flush=True)

    tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForSequenceClassification.from_pretrained(args.base, num_labels=2, ignore_mismatched_sizes=True).to(device)
    before = report(gem, scores(model, tok, gem, device, args.max_len))
    print("gemini before training (untrained head):", before, flush=True)

    steps = math.ceil(len(train) / args.batch) * math.ceil(args.epochs)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    warm = max(1, int(0.1 * steps))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / warm, max(0.0, (steps - s) / max(1, steps - warm))))
    model.train()
    t0, step = time.time(), 0
    for ep in range(math.ceil(args.epochs)):
        run = 0.0
        for enc, y in batches(tok, train, args.batch, args.max_len, True, rng):
            out = model(**{k: v.to(device) for k, v in enc.items()}, labels=y.to(device))
            out.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
            run += out.loss.item(); step += 1
            if step % 50 == 0:
                print(f"epoch {ep + 1} step {step}/{steps} loss {run / 50:.3f} | {(time.time() - t0) / 60:.1f} min", flush=True)
                run = 0.0
        v = report(val, scores(model, tok, val, device, args.max_len))
        print(f"after epoch {ep + 1}: validation {v}", flush=True)

    pv, pg = scores(model, tok, val, device, args.max_len), scores(model, tok, gem, device, args.max_len)
    sweep = {f"{t:.2f}": {"validation": report(val, pv, t), "gemini": report(gem, pg, t)} for t in (0.5, 0.7, 0.8, 0.9, 0.95)}
    metrics = {"base": args.base, "train": len(train), "validation_n": len(val), "gemini_n": len(gem),
               "epochs": args.epochs, "lr": args.lr, "batch": args.batch, "device": device,
               "minutes": round((time.time() - t0) / 60, 1), "gemini_before_training": before, "threshold_sweep": sweep}
    out = pathlib.Path(args.out)
    model.save_pretrained(out); tok.save_pretrained(out)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=1))
    print(json.dumps({t: {"val": s["validation"]["accuracy"], "val_P": s["validation"]["replaces_precision"],
                          "gemini": s["gemini"]["accuracy"], "gemini_P": s["gemini"]["replaces_precision"],
                          "gemini_R": s["gemini"]["replaces_recall"]} for t, s in sweep.items()}, indent=1), flush=True)
    print("saved to", out, flush=True)


if __name__ == "__main__":
    main()
