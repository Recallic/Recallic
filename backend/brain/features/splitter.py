"""
recall.split: the question splitter (off by default).

A small encoder (training/splitter) reads a question and marks its innermost nested phrase, the part that has to be
looked up first ("the company that makes the Model 3" in "Who runs the company that makes the Model 3?"), or
nothing when the question is one step. It only points at words of the question; it writes no text. The lookups
themselves are in recall_engine._split.

The model is a folder with splitter.pt and splitter.json (train_splitter.py writes both): recall.split.model, or the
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


def model_dir(cfg):
    p = (os.environ.get("RECALLIC_SPLIT_MODEL") or (cfg or {}).get("model") or "").strip()
    return pathlib.Path(p).expanduser() if p else None


def enabled(cfg):
    env = os.environ.get("RECALLIC_SPLIT")
    on = env.strip().lower() in ("1", "true", "yes", "on") if env is not None and env.strip() \
        else bool((cfg or {}).get("enabled", False))
    d = model_dir(cfg)
    return on and d is not None and (d / "splitter.pt").exists()


def _load(d):
    key = str(d)
    with _lock:
        if key not in _loaded:
            import torch
            from torch import nn
            from transformers import AutoModel, AutoTokenizer
            meta = json.load(open(d / "splitter.json"))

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
            _loaded[key] = (AutoTokenizer.from_pretrained(meta["base"]), net, meta)
        return _loaded[key]


def phrase(question, cfg):
    """The innermost nested phrase of the question as written, or None for a one-step question."""
    return split(question, cfg)[0]


def split(question, cfg):
    """(the innermost nested phrase or None, whether it stands for a person: None when the model does not say)."""
    import torch
    tok, net, meta = _load(model_dir(cfg))
    enc = tok(question, truncation=True, max_length=int(meta.get("max_len", 64)), return_offsets_mapping=True,
              return_tensors="pt")
    off = enc["offset_mapping"][0].tolist()
    with _lock, torch.no_grad():
        logits, who = net(enc["input_ids"], enc["attention_mask"])
    logits, who = logits[0], (bool(who[0, 0] > 0) if who is not None else None)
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
_THAT = re.compile(r"\b(?:that|this|those|these)\s+([a-z][\w-]*)")


def whole_question(question, ph):
    """True when the marked phrase is all the question asks about ("Which team is the fiercest rival of Rangers
    FC?"): the phrase's value is the answer, so the question is one step and the usual answer stands."""
    at = question.find(ph)
    if at < 0 or question[at + len(ph):].strip(" ?.!"):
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
