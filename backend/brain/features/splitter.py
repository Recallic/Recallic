"""
recall.split: the question splitter (off by default).

A small encoder (training/splitter) reads a question and marks its innermost nested phrase, the part that has to be
looked up first ("the company that makes the Model 3" in "Who runs the company that makes the Model 3?"), or
nothing when the question is one step. It only points at words of the question; it writes no text. The lookups
themselves are in recall_engine._split.

The model is a folder with model.onnx (backend/tools/export_splitter_onnx.py; runs on ONNX Runtime, no torch) or
splitter.pt (as train_splitter.py leaves it; needs torch), and splitter.json: recall.split.model, or the
RECALLIC_SPLIT_MODEL environment variable. RECALLIC_SPLIT=1 / 0 switches the feature on or off like
recall.split.enabled. With no model folder the feature stays off.
"""
import json
import os
import pathlib
import re
import threading

_lock = threading.Lock()
_loaded = {}
_failed = set()

# The published model, fetched on first use when recall.split is on and no folder is named (models.onnx.download).
#   (Hugging Face repo, pinned revision): v5, uploaded 12 Dec 2026.
RELEASE = ("Recallic/question-splitter", "53c899584a91edbe26099cad1a92bc284b115244")
_FILES = ("model.onnx", "splitter.json", "tokenizer.json", "tokenizer_config.json")


def _named(cfg):
    p = (os.environ.get("RECALLIC_SPLIT_MODEL") or (cfg or {}).get("model") or "").strip()
    return pathlib.Path(p).expanduser() if p else None


def model_dir(cfg):
    """The model folder: the one named, else where the published model is kept (None when there is neither)."""
    d = _named(cfg)
    if d is not None or RELEASE is None:
        return d
    from backend.brain.models import onnx_runtime
    return pathlib.Path(onnx_runtime.model_dir(RELEASE[0]))


def _has_model(d):
    return (d / "model.onnx").exists() or (d / "splitter.pt").exists()


def _may_download():
    from backend import settings
    return RELEASE is not None and bool((settings.get("models.onnx", {}) or {}).get("download", True))


def enabled(cfg):
    env = os.environ.get("RECALLIC_SPLIT")
    on = env.strip().lower() in ("1", "true", "yes", "on") if env is not None and env.strip() \
        else bool((cfg or {}).get("enabled", False))
    if not on:
        return False
    d = _named(cfg)
    if d is not None:
        return _has_model(d)
    d = model_dir(cfg)
    return d is not None and (_has_model(d) or _may_download())


def _download(d):
    """Fills the folder with the published model (about 130 MB, first use only)."""
    import logging
    import shutil
    import sys
    from huggingface_hub import hf_hub_download
    repo, rev = RELEASE
    d.mkdir(parents=True, exist_ok=True)
    print(f"Recallic: downloading {repo} (about 130 MB) from the Hugging Face Hub. First use only; saved under {d}.",
          file=sys.stderr, flush=True)
    hub_log = logging.getLogger("huggingface_hub")   # as onnx_runtime._download: no "set a HF_TOKEN" warning
    level = hub_log.level
    hub_log.setLevel(logging.ERROR)
    try:
        got = {name: hf_hub_download(repo, name, revision=rev) for name in _FILES}
    finally:
        hub_log.setLevel(level)
    for name in _FILES[1:]:
        shutil.copyfile(got[name], d / name)
    tmp = d / "model.onnx.part"
    shutil.copyfile(got["model.onnx"], tmp)
    os.replace(tmp, d / "model.onnx")   # last: a half-finished download is never taken for a model


def _onnx(d, meta):
    import numpy as np
    import onnxruntime as ort
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(str(d) if (d / "tokenizer.json").exists() else meta["base"])
    session = ort.InferenceSession(str(d / "model.onnx"), providers=["CPUExecutionProvider"])

    def run(enc):
        span, who = session.run(None, {"input_ids": np.asarray(enc["input_ids"], dtype=np.int64),
                                       "attention_mask": np.asarray(enc["attention_mask"], dtype=np.int64)})
        return span[0], (bool(who[0, 0] > 0) if meta.get("who") else None)
    return tok, run


def _torch(d, meta):
    import torch
    from torch import nn
    from transformers import AutoModel, AutoTokenizer

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.enc = AutoModel.from_pretrained(meta["base"])
            self.head = nn.Linear(self.enc.config.hidden_size, 2)
            if meta.get("who"):
                self.who = nn.Linear(self.enc.config.hidden_size, 1)

        def forward(self, input_ids, attention_mask):
            h = self.enc(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            return self.head(h), (self.who(h[:, 0]) if meta.get("who") else None)

    net = Net()
    net.load_state_dict(torch.load(d / "splitter.pt", map_location="cpu"))
    net.eval()

    def run(enc):
        with torch.no_grad():
            span, who = net(torch.as_tensor(enc["input_ids"]), torch.as_tensor(enc["attention_mask"]))
        return span[0].numpy(), (bool(who[0, 0] > 0) if who is not None else None)
    return AutoTokenizer.from_pretrained(meta["base"]), run


def _load(d):
    """(tokenizer, run, settings of the model). model.onnx runs on ONNX Runtime (no torch); a folder with only
    splitter.pt, as train_splitter.py leaves it, runs on torch."""
    key = str(d)
    with _lock:
        if key not in _loaded:
            if not _has_model(d):
                _download(d)
            meta = json.load(open(d / "splitter.json"))
            tok, run = _onnx(d, meta) if (d / "model.onnx").exists() else _torch(d, meta)
            _loaded[key] = (tok, run, meta)
        return _loaded[key]


def phrase(question, cfg):
    """The innermost nested phrase of the question as written, or None for a one-step question."""
    return split(question, cfg)[0]


def split(question, cfg):
    """(the innermost nested phrase or None, whether it stands for a person: None when the model does not say)."""
    d = model_dir(cfg)
    if str(d) in _failed:
        return None, None
    try:
        tok, run, meta = _load(d)
    except Exception as e:   # no network on first use, a broken folder: the question is answered as without the splitter
        import sys
        _failed.add(str(d))
        print(f"Recallic: recall.split is off for this run, the splitter model could not be loaded from {d} "
              f"({type(e).__name__}: {str(e)[:200]})", file=sys.stderr, flush=True)
        return None, None
    enc = tok(question, truncation=True, max_length=int(meta.get("max_len", 64)), return_offsets_mapping=True,
              return_tensors="np")
    off = enc["offset_mapping"][0].tolist()
    with _lock:
        logits, who = run(enc)
    sl, el = logits[:, 0].tolist(), logits[:, 1].tolist()
    best, at, n = -1e9, None, len(off)
    for i in range(1, n):
        if off[i][1] == 0:
            continue
        for j in range(i, min(n, i + int(meta.get("max_span", 40)))):
            if off[j][1] and sl[i] + el[j] > best:
                best, at = sl[i] + el[j], (off[i][0], off[j][1])
    if at is None or best - (sl[0] + el[0]) <= float((cfg or {}).get("margin", 0.0)):
        return None, None
    a, b = at
    while a > 0 and question[a - 1].isalnum():       # whole words; never pull in a following 's
        a -= 1
    while b < len(question) and question[b].isalnum():
        b += 1
    out = question[a:b].strip()
    return (out, who) if out and out != question.strip(" ?.") else (None, None)


_WH = r"(?:who|what)"   # not "where": "Where is <phrase>?" asks one thing more about the phrase
_BE = r"(?:is|are|was|were)"
_INTRO = re.compile(r"^(?:[^,:?]{0,40}[,:]\s+)?", re.I)   # "Tell me, ", "Quick question: "
_ONE_STEP = re.compile(r"^(?:%s|(?:which|what)\s+[\w-]+(?:\s+[\w-]+)?)\s+%s\s*\?*$" % (_WH, _BE), re.I)
_ALTERNATIVE = re.compile(r"^or\s+(?:[a-z][\w-]*\s*){1,2}$")   # "or wife", "or her partner" (no names: "or Paris")
_THAT = re.compile(r"\b(?:that|this|those|these)\s+([a-z][\w-]*)")


def whole_question(question, ph):
    """True when the marked phrase is all the question asks about ("Which team is the fiercest rival of Rangers
    FC?"): the phrase's value is the answer, so the question is one step and the usual answer stands. A trailing
    alternative is still the same thing asked ("Who is Eleanor Roosevelt's husband or wife?")."""
    at = question.find(ph)
    if at < 0:
        return False
    tail = question[at + len(ph):].strip(" ?.!")
    if tail and not _ALTERNATIVE.match(tail):
        return False
    return bool(_ONE_STEP.match(_INTRO.sub("", question[:at].strip(), count=1).strip()))


def substitute(question, ph, answer):
    """The question with the phrase's answer in its place. When the phrase closed an opening sentence that only
    introduces it ("Start with the head coach of Arsenal. Which university gave that person an honorary
    doctorate?"), the opening sentence goes and the answer takes the place of "that person"."""
    at = question.find(ph)
    if at < 0:
        return question
    lead, rest = question[:at], question[at + len(ph):]
    m = re.match(r"^\s*[.?:]\s+(\S.*)$", rest, flags=re.S)
    if m and len(lead.split()) <= 6 and not re.search(r"\b(?:the|of)\b|[.?!]", lead):
        refs = list(_THAT.finditer(m.group(1)))
        if refs:
            words = set(norm(ph).split())
            pick = next((r for r in refs if r.group(1).lower() in words), None) \
                or next((r for r in refs if r.group(1).lower() in ("person", "one")), None) \
                or (refs[0] if len(refs) == 1 else refs[-1])
            tail = m.group(1)
            return tail[:pick.start()] + answer + tail[pick.end():]
    return lead + answer + rest


def as_name(answer):
    """An answer as the name to look up next: "The Tiber." -> "Tiber"."""
    return re.sub(r"^(?:the|a|an)\s+", "", (answer or "").strip(" .,"), flags=re.I)


def names_in(text, names_of):
    """Names written in a phrase, without a possessive ending: "Kyoto's mayor" -> ["Kyoto"]."""
    out = [re.sub(r"['’]s?$", "", n).strip() for n in names_of("of " + text)]
    return [n for n in dict.fromkeys(out) if n]


def norm(s):
    return " ".join(re.findall(r"\w+", (s or "").lower()))


def _kind(words):
    """What a differing stretch of words is: a number, a name, or something else."""
    while words and words[0].lower() in ("the", "a", "an"):
        words = words[1:]
    text = " ".join(words).strip(" .,")
    if not text:
        return None
    if all(c.isdigit() or c in ",.-/: " for c in text):
        return "number"
    # a name and nothing else: every word capitalised or a number, apart from the small words inside names
    inside = {"of", "the", "and", "de", "la", "le", "da", "del", "di", "du", "von", "van", "der", "on", "upon", "&"}
    named = all(w[0].isupper() or w[0].isdigit() or w.lower() in inside for w in text.split())
    return "name" if named and text[0].isupper() else "other"


def _differs(a, b):
    """The stretches where two statements differ, when the words before and after are the same; else None."""
    x, y = a.split(), b.split()
    p = 0
    while p < min(len(x), len(y)) and x[p] == y[p]:
        p += 1
    s = 0
    while s < min(len(x), len(y)) - p and x[-1 - s] == y[-1 - s]:
        s += 1
    return x[p:len(x) - s], y[p:len(y) - s], p + s


def same_but_value(a, b):
    """The same sentence with one name or number changed ("The Tiber rises in Austria." / "The Tiber rises in
    Brazil.", "Florence is home to the headquarters of IKEA." / "London is home to ..."): the later one is current."""
    da, db, shared = _differs(a, b)
    if not da or not db or shared < 2 or len(da) > 6 or len(db) > 6:
        return False
    return _kind(da) == _kind(db) and _kind(da) in ("name", "number")


def kinds_agree(a, b):
    """False when two statements differ in one place by a name against a number or a plain word ("was born in
    Cologne" / "was born in the year 1916"): different facts, not an update."""
    da, db, shared = _differs(a, b)
    if shared < 2 or not da or not db:
        return True
    return _kind(da) == _kind(db)
