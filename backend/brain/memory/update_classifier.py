"""
Update classifier (recall.updates.classifier): does a later message REPLACE the fact a question asks about?

    "Which gym do I go to currently?"  earlier "started going to cult fit hsr"  later "joined chisel fitness"

promote_updates only treats a later memory as an update when it carries a change word ("instead", "switched to",
"rescheduled"). This model reads the question and both messages and scores whether the later one replaces the
earlier one, so updates said without such a word can be recognised too. A cross-encoder fine-tuned from
cross-encoder/nli-deberta-v3-base on generated pairs (training/update_classifier/train_update_clf.py).

Off by default: a false "replaces" hides a memory that is still true, which can turn into a wrong answer.
"""
import threading

from backend import settings


def active():
    """On for this recall: `enabled`, or the recall's mode is listed in `modes` (default: cautious)."""
    from backend.brain.features import modes
    c = ((settings.get("recall.updates", {}) or {}).get("classifier") or {})
    return bool(c.get("enabled", False)) or modes.current() in (c.get("modes") or [])


def _cfg():
    c = ((settings.get("recall.updates", {}) or {}).get("classifier") or {})
    return {"enabled": active(), "model": c.get("model"), "revision": c.get("revision"),
            "threshold": float(c.get("threshold", 0.8)), "device": c.get("device"), "max_length": int(c.get("max_length", 256))}


def text(question, earlier, later):
    """The input format the model was trained on (training/update_classifier/train_update_clf.py)."""
    return f"Question: {question}\nEarlier message: {earlier}\nLater message: {later}"


class UpdateClassifier:
    _instances = {}
    _lock = threading.Lock()

    def __init__(self, model, revision=None, device=None, max_length=256, threshold=0.8):
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        from backend.brain.features.answer_check import _pick_device
        self.tokenizer = AutoTokenizer.from_pretrained(model, revision=revision)
        self.model = AutoModelForSequenceClassification.from_pretrained(model, revision=revision)
        self.device = _pick_device(device)
        self.model.to(self.device)
        self.model.eval()
        self.max_length, self.threshold = max_length, threshold
        self._infer_lock = threading.Lock()

    @classmethod
    def from_config(cls):
        """The configured classifier, or None if disabled or unavailable (logged once)."""
        cfg = _cfg()
        if not cfg["enabled"] or not cfg["model"]:
            return None
        key = (cfg["model"], cfg["revision"], cfg["device"], cfg["max_length"], cfg["threshold"])
        with cls._lock:
            if key not in cls._instances:
                try:
                    cls._instances[key] = cls(cfg["model"], cfg["revision"], cfg["device"], cfg["max_length"], cfg["threshold"])
                except Exception as e:  # missing torch, model not downloaded, ...
                    print(f"[UpdateClassifier] disabled: cannot load {cfg['model']}: {e}")
                    cls._instances[key] = None
            return cls._instances[key]

    def scores(self, question, pairs):
        """pairs: [(earlier_text, later_text)] -> probability that each later message replaces the earlier one."""
        if not pairs:
            return []
        import torch
        enc = self.tokenizer([text(question, e, l) for e, l in pairs], truncation=True, max_length=self.max_length,
                             padding=True, return_tensors="pt")
        with self._infer_lock, torch.no_grad():
            logits = self.model(**{k: v.to(self.device) for k, v in enc.items()}).logits.float()
        return torch.softmax(logits, -1)[:, 1].cpu().tolist()
