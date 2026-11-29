"""
Case-augmented reader: continue fine-tuning the SQuAD 2.0 reader on original + lowercased examples.

Why: real users text in lowercase ("moved to pune last week"), and deepset/roberta-base-squad2 was trained on
edited Wikipedia text, so it declines many such memories. Training on original + lowercased copies of the
same data (Mayhew et al. 2019, arXiv 1903.11222; Bodapati et al. 2019, arXiv 1911.05241) is meant to make it
case-robust without losing what it does on cased text.

    # Mac pilot (checks the pipeline end to end, ~15 min):
    nice -n 10 .venv/bin/python training/reader/train_case_aug.py OUT_DIR --n 2500
    # Kaggle (GPU, the real run):
    python train_case_aug.py /kaggle/working/reader-case-aug --n 40000

Data: the public SQuAD 2.0 training set, downloaded from its official site. `--n` originals are sampled
(answerable and unanswerable in their natural ratio); each also gets a lowercased copy: the context always,
the question in half of the copies (people ask both ways). A copy whose length changes when lowercased (a
few non-ASCII letters) is skipped, so answer positions stay exact. One pass, low learning rate, starting
from the current reader, so this is a small adjustment, not a new model.

Plain PyTorch loop (no Trainer/accelerate): runs the same on CUDA, Apple (MPS) and CPU. Output: a model
folder loadable with from_pretrained (point recall.answer_check.model at it, then refit the threshold).
"""
import argparse
import json
import math
import os
import pathlib
import random
import re
import time
import urllib.request

import torch
from transformers import AutoModelForQuestionAnswering, AutoTokenizer

SQUAD_URL = "https://rajpurkar.github.io/SQuAD-explorer/dataset/train-v2.0.json"
BASE = "deepset/roberta-base-squad2"


def load_squad(cache):
    path = pathlib.Path(cache) / "train-v2.0.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print("downloading SQuAD 2.0 train ...", flush=True)
        urllib.request.urlretrieve(SQUAD_URL, path)
    rows = []
    for art in json.load(open(path))["data"]:
        for para in art["paragraphs"]:
            for qa in para["qas"]:
                ans = qa["answers"][0] if qa["answers"] and not qa.get("is_impossible") else None
                rows.append({"question": qa["question"], "context": para["context"],
                             "answer": ans["text"] if ans else None, "start": ans["answer_start"] if ans else None})
    return rows


def lowercase_copy(row, rng):
    ctx = row["context"].lower()
    if len(ctx) != len(row["context"]):
        return None
    q = row["question"].lower() if rng.random() < 0.5 else row["question"]
    ans = row["answer"].lower() if row["answer"] is not None else None
    if ans is not None and ctx[row["start"]:row["start"] + len(ans)] != ans:
        return None
    return {**row, "question": q, "context": ctx, "answer": ans}


_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def sentences(context):
    """[(start, end)] character spans of the context's sentences (a simple split; good enough for SQuAD prose)."""
    spans, start = [], 0
    for m in _SENT.finditer(context):
        spans.append((start, m.start()))
        start = m.end()
    spans.append((start, len(context)))
    return [(a, b) for a, b in spans if b - a >= 20]


def sentence_examples(rows, rng, n):
    """
    Short, memory-sized examples (version 2): Recallic reads single messages, SQuAD has paragraphs.
    For an answerable question: the sentence holding the answer (answerable) and another sentence of the same
    paragraph without the answer text (unanswerable: on topic, looks relevant, does not answer).
    """
    out = []
    for r in rows:
        if len(out) >= n:
            break
        if r["answer"] is None:
            continue
        spans = sentences(r["context"])
        a0, a1 = r["start"], r["start"] + len(r["answer"])
        home = [sp for sp in spans if sp[0] <= a0 and a1 <= sp[1]]
        if not home:
            continue
        h0, h1 = home[0]
        out.append({"question": r["question"], "context": r["context"][h0:h1], "answer": r["answer"], "start": a0 - h0})
        others = [sp for sp in spans if sp != home[0] and r["answer"].lower() not in r["context"][sp[0]:sp[1]].lower()]
        if others:
            o0, o1 = rng.choice(others)
            out.append({"question": r["question"], "context": r["context"][o0:o1], "answer": None, "start": None})
    return out


def features(tok, rows, max_len=384, stride=128):
    """Standard SQuAD 2.0 windows: a window without the answer is labelled no-answer (position 0)."""
    enc = tok([r["question"].lstrip() for r in rows], [r["context"] for r in rows], truncation="only_second",
              max_length=max_len, stride=stride, return_overflowing_tokens=True, return_offsets_mapping=True,
              padding="max_length")
    starts, ends = [], []
    for i, offsets in enumerate(enc["offset_mapping"]):
        r = rows[enc["overflow_to_sample_mapping"][i]]
        seq = enc.sequence_ids(i)
        s_pos = e_pos = 0
        if r["answer"] is not None:
            a0, a1 = r["start"], r["start"] + len(r["answer"])
            c0 = seq.index(1)
            c1 = len(seq) - 1 - seq[::-1].index(1)
            if offsets[c0][0] <= a0 and offsets[c1][1] >= a1:
                s_pos = c0
                while s_pos <= c1 and offsets[s_pos][0] <= a0:
                    s_pos += 1
                s_pos -= 1
                e_pos = c1
                while e_pos >= c0 and offsets[e_pos][1] >= a1:
                    e_pos -= 1
                e_pos += 1
        starts.append(s_pos)
        ends.append(e_pos)
    return (torch.tensor(enc["input_ids"]), torch.tensor(enc["attention_mask"]),
            torch.tensor(starts), torch.tensor(ends))


def smoke(model, tok, device):
    """A few texting-style checks printed before/after; not an evaluation (that is run in the repo)."""
    cases = [("where do i work now?", "moved to infosys last month, left tcs finally"),
             ("whats my sisters name?", "my sister priya is visiting next week lol"),
             ("what is my dogs name?", "i went to the gym today and did legs"),
             ("where does my sister work?", "my sister priya is visiting next week lol")]  # trap: on topic, no answer
    model.eval()
    for q, c in cases:
        enc = tok(q, c, return_tensors="pt", return_offsets_mapping=True, truncation=True, max_length=384)
        off = enc.pop("offset_mapping")[0]
        seq = enc.sequence_ids(0)
        with torch.no_grad():
            out = model(**{k: v.to(device) for k, v in enc.items()})
        s, e = out.start_logits[0].float().cpu(), out.end_logits[0].float().cpu()
        null = float(s[0] + e[0])
        best, span = -1e9, ""
        idx = [i for i, t in enumerate(seq) if t == 1]
        for i in idx:
            for j in idx:
                if i <= j < i + 30 and float(s[i] + e[j]) > best:
                    best, span = float(s[i] + e[j]), c[off[i][0]:off[j][1]]
        print(f"  {q!r:28} -> {span!r:22} margin {best - null:+.2f}", flush=True)
    model.train()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--n", type=int, default=40000, help="original examples sampled (each + a lowercased copy)")
    ap.add_argument("--sentences", type=int, default=0,
                    help="version 2: this many sentence-level examples (half answerable, half same-topic "
                         "unanswerable), each also lowercased; 0 = version 1 (paragraphs only)")
    ap.add_argument("--base", default=BASE)
    ap.add_argument("--lr", type=float, default=1e-5)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--accum", type=int, default=1)
    ap.add_argument("--epochs", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--cache", default=os.path.expanduser("~/.cache/squad2"))
    args = ap.parse_args()

    rng = random.Random(args.seed)
    torch.manual_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    print("device:", device, "| gpus:", torch.cuda.device_count(), flush=True)

    rows = load_squad(args.cache)
    rng.shuffle(rows)
    picked = rows[:args.n]
    copies = [c for c in (lowercase_copy(r, rng) for r in picked) if c is not None]
    short = sentence_examples(rows[args.n:], rng, args.sentences) if args.sentences else []
    short_lc = [c for c in (lowercase_copy(r, rng) for r in short) if c is not None]
    if short:
        print(f"sentence-level: {len(short)} + {len(short_lc)} lowercased "
              f"({sum(r['answer'] is None for r in short)} unanswerable)", flush=True)
    data = picked + copies + short + short_lc
    rng.shuffle(data)
    print(f"examples: {len(picked)} original + {len(copies)} lowercased "
          f"({sum(r['answer'] is None for r in data)} unanswerable)", flush=True)

    tok = AutoTokenizer.from_pretrained(args.base)
    model = AutoModelForQuestionAnswering.from_pretrained(args.base).to(device)
    print("before:", flush=True)
    smoke(model, tok, device)

    ids, mask, sp, ep = features(tok, data)
    n_feat = len(ids)
    steps = math.ceil(n_feat * args.epochs / (args.batch * args.accum))
    print(f"windows: {n_feat} | optimizer steps: {steps}", flush=True)

    train_model = torch.nn.DataParallel(model) if torch.cuda.device_count() > 1 else model
    no_decay = ("bias", "LayerNorm.weight", "layer_norm")
    groups = [{"params": [p for n, p in model.named_parameters() if not any(k in n for k in no_decay)], "weight_decay": 0.01},
              {"params": [p for n, p in model.named_parameters() if any(k in n for k in no_decay)], "weight_decay": 0.0}]
    opt = torch.optim.AdamW(groups, lr=args.lr)
    warm = max(1, int(0.1 * steps))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / warm, max(0.0, (steps - s) / max(1, steps - warm))))
    use_amp = device == "cuda"
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    model.train()
    order = []
    while len(order) < steps * args.batch * args.accum:
        order += torch.randperm(n_feat).tolist()
    t0, run_loss = time.time(), 0.0
    for step in range(steps):
        for a in range(args.accum):
            b = order[(step * args.accum + a) * args.batch:(step * args.accum + a + 1) * args.batch]
            with torch.autocast("cuda", dtype=torch.float16, enabled=use_amp):
                out = train_model(input_ids=ids[b].to(device), attention_mask=mask[b].to(device),
                                  start_positions=sp[b].to(device), end_positions=ep[b].to(device))
                loss = out.loss.mean() / args.accum
            scaler.scale(loss).backward()
            run_loss += loss.item()
        scaler.unscale_(opt)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(opt)
        scaler.update()
        opt.zero_grad(set_to_none=True)
        sched.step()
        if (step + 1) % 50 == 0 or step + 1 == steps:
            el = time.time() - t0
            print(f"step {step + 1}/{steps} loss {run_loss / ((step % 50) + 1):.3f} | {el / 60:.1f} min, "
                  f"~{el / (step + 1) * (steps - step - 1) / 60:.0f} min left", flush=True)
            run_loss = 0.0

    print("after:", flush=True)
    smoke(model, tok, device)
    out = pathlib.Path(args.out)
    model.save_pretrained(out)
    tok.save_pretrained(out)
    json.dump({"base": args.base, "n_original": len(picked), "n_lowercased": len(copies),
               "n_sentence": len(short), "n_sentence_lowercased": len(short_lc), "windows": n_feat,
               "steps": steps, "lr": args.lr, "batch": args.batch * args.accum, "epochs": args.epochs,
               "seed": args.seed, "device": device, "minutes": round((time.time() - t0) / 60, 1)},
              open(out / "training_info.json", "w"), indent=1)
    print("saved to", out, flush=True)


if __name__ == "__main__":
    main()
