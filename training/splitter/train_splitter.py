"""
Train the question splitter: a small encoder that marks the innermost nested phrase of a question, or nothing.

    python training/splitter/train_splitter.py DATA_DIR OUT_DIR [--base BAAI/bge-small-en-v1.5] [--epochs 3]
    python training/splitter/train_splitter.py DATA_DIR OUT_DIR --eval FILE.jsonl [FILE.jsonl ...]

Two outputs per token (phrase starts here / ends here); position 0 means "no phrase". The model only points at words
of the question, it cannot write anything. Reports exact match per file, split into questions with and without a
phrase, because a phrase marked on a one-step question is the costly mistake (it turns one recall into two).
"""
import argparse
import json
import pathlib
import random

import torch
from torch import nn
from transformers import AutoModel, AutoTokenizer

MAX_LEN, MAX_SPAN = 64, 40


class Splitter(nn.Module):
    def __init__(self, base):
        super().__init__()
        self.enc = AutoModel.from_pretrained(base)
        self.head = nn.Linear(self.enc.config.hidden_size, 2)
        self.who = nn.Linear(self.enc.config.hidden_size, 1)     # is the marked phrase a person?

    def forward(self, input_ids, attention_mask):
        h = self.enc(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        logits = self.head(h).masked_fill(~attention_mask.bool().unsqueeze(-1), -1e4)
        return logits[..., 0], logits[..., 1], self.who(h[:, 0]).squeeze(-1)


def rows(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def encode(tok, batch, labels=True):
    enc = tok([r["q"] for r in batch], truncation=True, max_length=MAX_LEN, padding=True,
              return_offsets_mapping=True, return_tensors="pt")
    if not labels:
        return enc, None, None
    s, e = [], []
    for i, r in enumerate(batch):
        a = b = 0
        if r["start"] >= 0:
            off = enc["offset_mapping"][i].tolist()
            for j, (x, y) in enumerate(off):
                if y == 0:
                    continue
                if x == r["start"]:
                    a = j
                if y == r["end"]:
                    b = j
            if not (a and b):
                a = b = 0                      # the phrase fell outside the window: treat as no phrase
        s.append(a)
        e.append(b)
    return enc, torch.tensor(s), torch.tensor(e)


def decode(q, off, sl, el, margin=0.0):
    """Best phrase (start, end in characters) or None when 'no phrase' wins by `margin`."""
    n = len(off)
    best, at = -1e9, None
    for i in range(1, n):
        if off[i][1] == 0:
            continue
        for j in range(i, min(n, i + MAX_SPAN)):
            if off[j][1] == 0:
                continue
            sc = sl[i] + el[j]
            if sc > best:
                best, at = sc, (off[i][0], off[j][1])
    null = sl[0] + el[0]
    if at is None or best - null <= margin:
        return None, float(best - null)
    a, b = at
    while a > 0 and q[a - 1].isalnum():      # whole words only; never pull in a following 's
        a -= 1
    while b < len(q) and q[b].isalnum():
        b += 1
    return (a, b), float(best - null)


@torch.no_grad()
def predict(model, tok, data, dev, margin=0.0, bs=128):
    model.eval()
    out = []
    for k in range(0, len(data), bs):
        batch = data[k:k + bs]
        enc, _, _ = encode(tok, batch, labels=False)
        sl, el, wl = model(enc["input_ids"].to(dev), enc["attention_mask"].to(dev))
        sl, el, wl = sl.cpu().tolist(), el.cpu().tolist(), wl.cpu().tolist()
        for i, r in enumerate(batch):
            out.append(decode(r["q"], enc["offset_mapping"][i].tolist(), sl[i], el[i], margin) + (wl[i] > 0,))
    return out


def report(name, data, preds):
    with_p = [(r, p) for r, p in zip(data, preds) if r["start"] >= 0]
    none = [(r, p) for r, p in zip(data, preds) if r["start"] < 0]
    hit = sum(p[0] == (r["start"], r["end"]) for r, p in with_p)
    missed = sum(p[0] is None for r, p in with_p)
    false = sum(p[0] is not None for r, p in none)
    typed = [(r, p) for r, p in with_p if "who" in r and p[0] is not None]
    res = {"file": name, "n": len(data), "with_phrase": len(with_p), "exact": hit, "missed": missed,
           "other_phrase": len(with_p) - hit - missed, "no_phrase": len(none), "false_phrase": false,
           "who_what_right": sum(bool(r["who"]) == p[2] for r, p in typed), "who_what_of": len(typed)}
    print(json.dumps(res), flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--base", default="BAAI/bge-small-en-v1.5")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--bs", type=int, default=64)
    ap.add_argument("--lr", type=float, default=5e-5)
    ap.add_argument("--margin", type=float, default=0.0)
    ap.add_argument("--eval", nargs="*")
    a = ap.parse_args()
    dev = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tok = AutoTokenizer.from_pretrained(a.base)
    model = Splitter(a.base).to(dev)
    if a.eval is not None:
        model.load_state_dict(torch.load(out / "splitter.pt", map_location=dev))
        files = a.eval
    else:
        random.seed(0)
        torch.manual_seed(0)
        train = rows(pathlib.Path(a.data) / "train.jsonl")
        opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
        steps = a.epochs * (len(train) // a.bs)
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=steps, pct_start=0.1,
                                                    anneal_strategy="linear")
        ce, bce, n = nn.CrossEntropyLoss(), nn.BCEWithLogitsLoss(), 0
        for ep in range(a.epochs):
            model.train()
            random.shuffle(train)
            for k in range(0, len(train) - a.bs + 1, a.bs):
                enc, s, e = encode(tok, train[k:k + a.bs])
                sl, el, wl = model(enc["input_ids"].to(dev), enc["attention_mask"].to(dev))
                loss = ce(sl, s.to(dev)) + ce(el, e.to(dev))
                has = (s > 0).to(dev)
                if has.any():
                    who = torch.tensor([float(r.get("who", 0)) for r in train[k:k + a.bs]], device=dev)
                    loss = loss + bce(wl[has], who[has])
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()
                sched.step()
                n += 1
                if n % 100 == 0:
                    print(f"epoch {ep + 1} step {n}/{steps} loss {loss.item():.4f}", flush=True)
        torch.save(model.state_dict(), out / "splitter.pt")
        json.dump({"base": a.base, "max_len": MAX_LEN, "max_span": MAX_SPAN, "who": True}, open(out / "splitter.json", "w"))
        files = [str(pathlib.Path(a.data) / f) for f in ("val_seen.jsonl", "val_unseen.jsonl")]
    results = []
    for f in files:
        data = rows(f)
        results.append(report(pathlib.Path(f).name, data, predict(model, tok, data, dev, a.margin)))
    json.dump(results, open(out / ("eval.json" if a.eval is not None else "val.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
