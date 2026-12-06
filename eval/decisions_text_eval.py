"""
Plain-text decision pick-up (backend/brain/features/decisions.py from_text), scored on a labelled message set:
eval/data/dev/decisions/text_dev.jsonl (ours, for building the rules) or a fresh Gemini batch
(eval/data/fresh/decisions/gemini_dec<N>.jsonl, scored once; see its README).

Each line: {"id", "text", "is_decision", "subject", "choice", "alternatives", "reasons"}.
A pick-up is RIGHT when the message is a decision, the picked choice and the labelled one contain each other
(case and punctuation ignored), and the subjects share a content word. Anything else picked up is WRONG
(a non-decision, or a decision read with the wrong choice or subject). Reported: precision = right / picked up,
recall = right / decisions, plus every wrong pick-up and every missed decision.

  python eval/decisions_text_eval.py eval/data/dev/decisions/text_dev.jsonl [--out eval/results/decisions/x.json] [-v]

--chats also scans every chat message in LoCoMo (.phase6_data/locomo/locomo10.json) and in the other eval sets
(personal chats with no team decisions) and lists what the rules pick up there: each is a likely false pick-up.
"""
import glob
import argparse
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.brain.features import decisions  # noqa: E402

_W = re.compile(r"[a-z0-9#+]+")
_STOP = {"the", "a", "an", "our", "for", "of", "to", "on", "in", "and", "is", "are", "new", "all"}


def _norm(s):
    return " ".join(_W.findall(str(s or "").lower()))


def _words(s):
    return {w for w in _W.findall(str(s or "").lower()) if w not in _STOP}


def judge(row, picked):
    """"right" | "wrong" | "miss" | "skip" (a non-decision correctly not picked up)."""
    if picked is None:
        return "miss" if row["is_decision"] else "skip"
    if not row["is_decision"]:
        return "wrong"
    c, g = _norm(picked["choice"]), _norm(row["choice"])
    choice_ok = bool(c and g) and (c in g or g in c)
    subject_ok = bool(_words(picked["subject"]) & _words(row["subject"]))
    return "right" if choice_ok and subject_ok else "wrong"


def chat_texts():
    """Every message of LoCoMo and of the other eval sets (none of them team decisions)."""
    texts = []
    locomo = ROOT / ".phase6_data/locomo/locomo10.json"
    if locomo.exists():
        for conv in json.load(open(locomo)):
            for k, v in conv["conversation"].items():
                if k.startswith("session_") and isinstance(v, list):
                    texts += [t["text"] for t in v if t.get("text")]

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("content", "text", "message") and isinstance(v, str):
                    texts.append(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in sorted(glob.glob(str(ROOT / "eval/data/**/*.jsonl"), recursive=True)):
        if "/decisions/" in f:
            continue
        for line in open(f):
            try:
                walk(json.loads(line))
            except ValueError:
                pass
    return texts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--chats", action="store_true", help="also scan the non-decision chat corpora for false pick-ups")
    a = ap.parse_args()
    rows, skipped = [], 0
    for line in open(a.data):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except ValueError:
            skipped += 1  # text pasted along with the batch (e.g. the Gemini app's status lines), not a message
    results = []
    for r in rows:
        got = decisions.from_text(r["text"])
        picked, rule = (got if got else (None, None))
        results.append({"id": r["id"], "text": r["text"], "label": r["is_decision"], "verdict": judge(r, picked),
                        "rule": rule, "picked": picked,
                        "gold": {k: r.get(k) for k in ("subject", "choice")} if r["is_decision"] else None})
    n = {k: sum(x["verdict"] == k for x in results) for k in ("right", "wrong", "miss", "skip")}
    picked = n["right"] + n["wrong"]
    total = sum(r["is_decision"] for r in rows)
    summary = {"data": a.data, "messages": len(rows), "non_json_lines_skipped": skipped, "decisions": total, **n,
               "wrong_on_non_decisions": sum(x["verdict"] == "wrong" and not x["label"] for x in results),
               "precision": round(n["right"] / picked, 3) if picked else None,
               "recall": round(n["right"] / total, 3) if total else None}
    print(json.dumps(summary, indent=1))
    for x in results:
        if x["verdict"] == "wrong" or (a.verbose and x["verdict"] == "miss"):
            print(f"{x['verdict'].upper():5} {x['id']} [{x['rule']}] {x['text']}\n      picked {x['picked']}\n      gold   {x['gold']}")
    if a.chats:
        texts = chat_texts()
        hits = [(t, decisions.from_text(t)) for t in texts]
        hits = [{"text": t, "rule": h[1], "picked": h[0]} for t, h in hits if h]
        summary["chat_messages"], summary["chat_pickups"] = len(texts), len(hits)
        print(f"chat corpora: {len(hits)} pick-ups in {len(texts)} messages")
        for h in hits:
            print(f"  [{h['rule']}] {h['text'][:140]!r} -> {h['picked']['subject']!r} = {h['picked']['choice']!r}")
        results.append({"chat_pickups": hits})
    if a.out:
        p = pathlib.Path(a.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"summary": summary, "results": results}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
