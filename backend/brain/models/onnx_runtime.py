"""
ONNX Runtime versions of the three default models (models.runtime: onnx, or RECALLIC_MODEL_RUNTIME=onnx).
Prototype, 3 Dec 2026, for embedded mode: onnxruntime (~15 MB) instead of torch; the same weights, exported with
`python -m backend.tools.export_onnx` (needs optimum once, at export time only).

  OnnxEncoder       sentence embeddings (bge-small: first-token pooling + L2 normalisation, as sentence-transformers)
  OnnxCrossEncoder  re-ranker relevance scores (the raw logit, as CrossEncoder.predict for these models)
  OnnxQA            start/end logits for the answer check (AnswerChecker keeps its own span decoding)

Each loads from models.onnx.dir/<slug> (default <storage>/models/onnx/<slug>), where slug is the model name with "/"
replaced by "--". The tokenizer is the model's own (transformers, no torch needed for it).
"""
import json
import os
import threading

import numpy as np

from backend import settings


def runtime():
    """"torch" (default), "onnx", or "auto": torch when it is installed (fastest on a GPU), else ONNX Runtime."""
    choice = (os.environ.get("RECALLIC_MODEL_RUNTIME") or (settings.get("models.runtime") or "torch")).strip().lower()
    if choice == "auto":
        import importlib.util
        return "torch" if importlib.util.find_spec("torch") is not None else "onnx"
    return choice


def model_dir(model_name):
    base = (os.environ.get("RECALLIC_ONNX_DIR") or (settings.get("models.onnx", {}) or {}).get("dir")
            or settings.storage_path("models", "onnx", is_dir=True))
    return os.path.join(base, model_name.replace("/", "--"))


# Ready-made ONNX files of the default models, pinned to a revision; checked on 3 Dec 2026 against our own exports
# (backend/tools/export_onnx.py): embeddings cosine >= 0.9999998, re-ranker scores identical. Upstream publishes no
# ONNX file of the reader, so it comes from our export (same weights; the model's licence is CC BY 4.0).
#   model name: (repo, revision, ONNX file, tokenizer repo, tokenizer revision, pooling)
DOWNLOADS = {
    "BAAI/bge-small-en-v1.5": ("BAAI/bge-small-en-v1.5", "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
                               "onnx/model.onnx", None, None, {"pooling_mode_cls_token": True, "normalize": True}),
    "cross-encoder/ms-marco-MiniLM-L-6-v2": ("cross-encoder/ms-marco-MiniLM-L-6-v2",
                                             "233902d25c440f23af6f7d6e94d2946bac0bee0a", "onnx/model.onnx", None, None,
                                             None),
    "deepset/roberta-base-squad2": ("Recallic/roberta-base-squad2-onnx", "0d275c7541ba0ec05434d5e4d18f76996fe3b342", "model.onnx",
                                    "deepset/roberta-base-squad2", "adc3b06f79f797d1c575d5479d6f5efe54a9e3b4", None),
}


# Download sizes shown in the one-line notice before a first download (model.onnx files at the pinned revisions).
_APPROX_MB = {"BAAI/bge-small-en-v1.5": 130, "cross-encoder/ms-marco-MiniLM-L-6-v2": 90,
              "deepset/roberta-base-squad2": 500}


def _link_or_copy(src, dst):
    """`dst` as a hard link to the file in the Hugging Face cache, so a 500 MB model is not kept twice; a copy where
    links are not possible (another disk, some filesystems)."""
    import shutil
    if os.path.lexists(dst):
        os.remove(dst)
    try:
        os.link(os.path.realpath(src), dst)
    except OSError:
        shutil.copyfile(src, dst)


def _download(model_name, path):
    """Fills `path` with model.onnx + tokenizer files from the Hugging Face Hub (first use only; models.onnx.download)."""
    spec = DOWNLOADS.get(model_name)
    if spec is None or not (settings.get("models.onnx", {}) or {}).get("download", True):
        return False
    import logging
    import shutil
    import sys
    from huggingface_hub import hf_hub_download, snapshot_download
    repo, rev, onnx_file, tok_repo, tok_rev, pooling = spec
    os.makedirs(path, exist_ok=True)
    tmp = os.path.join(path, f"model.onnx.part{os.getpid()}")  # two processes may download at the same time
    size = _APPROX_MB.get(model_name)
    print(f"Recallic: downloading {model_name}{f' (about {size} MB)' if size else ''} from the Hugging Face Hub. "
          f"First use only; saved under {path}.", file=sys.stderr, flush=True)
    # The Hub answers anonymous downloads with a warning header ("You are sending unauthenticated requests ... set a
    # HF_TOKEN") that huggingface_hub prints as a warning. These are public models and need no token, so the
    # library's warnings are held back for the download only (errors still show; a set HF_TOKEN is still used).
    hub_log = logging.getLogger("huggingface_hub")
    level = hub_log.level
    hub_log.setLevel(logging.ERROR)
    try:
        _link_or_copy(hf_hub_download(repo, onnx_file, revision=rev), tmp)
        tok = snapshot_download(tok_repo or repo, revision=tok_rev if tok_repo else rev,
                                allow_patterns=["tokenizer*", "vocab*", "merges.txt", "special_tokens_map.json",
                                                "config.json"])
    finally:
        hub_log.setLevel(level)
    for name in os.listdir(tok):
        src = os.path.join(tok, name)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(path, name))
    if pooling:
        with open(os.path.join(path, "sentence_pooling.json"), "w") as f:
            json.dump(pooling, f)
    os.replace(tmp, os.path.join(path, "model.onnx"))  # last: a half-finished download is never taken for a model
    return True


def _session(path):
    import onnxruntime as ort
    opts = ort.SessionOptions()
    threads = (settings.get("models.onnx", {}) or {}).get("threads")
    if threads:
        opts.intra_op_num_threads = int(threads)
    return ort.InferenceSession(os.path.join(path, "model.onnx"), sess_options=opts, providers=["CPUExecutionProvider"])


class _Base:
    def __init__(self, model_name, max_length=512):
        from transformers import AutoTokenizer
        path = model_dir(model_name)
        if not os.path.exists(os.path.join(path, "model.onnx")) and not _download(model_name, path):
            raise FileNotFoundError(f"no ONNX export at {path}; run python -m backend.tools.export_onnx")
        self.model_name, self.path, self.max_length = model_name, path, max_length
        self.tokenizer = AutoTokenizer.from_pretrained(path)
        self.session = _session(path)
        self.inputs = {i.name for i in self.session.get_inputs()}
        self._lock = threading.Lock()

    def _feed(self, enc):
        return {k: np.asarray(v, dtype=np.int64) for k, v in enc.items() if k in self.inputs}

    def run(self, enc):
        with self._lock:
            return self.session.run(None, self._feed(enc))


class OnnxEncoder(_Base):
    def __init__(self, model_name, max_length=512):
        super().__init__(model_name, max_length)
        pooling = {}
        try:
            with open(os.path.join(self.path, "sentence_pooling.json")) as f:
                pooling = json.load(f)
        except OSError:
            pass
        self.cls = pooling.get("pooling_mode_cls_token", True)
        self.normalize = pooling.get("normalize", True)

    def encode(self, texts, batch_size=32):
        out = []
        for i in range(0, len(texts), batch_size):
            enc = self.tokenizer(list(texts[i:i + batch_size]), padding=True, truncation=True,
                                 max_length=self.max_length, return_tensors="np")
            hidden = self.run(enc)[0]
            if self.cls:
                vec = hidden[:, 0]
            else:
                mask = enc["attention_mask"][..., None].astype(np.float32)
                vec = (hidden * mask).sum(1) / np.maximum(mask.sum(1), 1e-9)
            if self.normalize:
                vec = vec / np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), 1e-12)
            out.extend(vec.astype(np.float32))
        return out


class OnnxCrossEncoder(_Base):
    def predict(self, pairs, batch_size=32, show_progress_bar=False):
        scores = []
        for i in range(0, len(pairs), batch_size):
            chunk = pairs[i:i + batch_size]
            enc = self.tokenizer([q for q, _ in chunk], [t for _, t in chunk], padding=True, truncation=True,
                                 max_length=self.max_length, return_tensors="np")
            scores.extend(self.run(enc)[0][:, 0].tolist())
        return np.asarray(scores, dtype=np.float32)


class OnnxQA(_Base):
    def logits(self, enc):
        start, end = self.run(enc)[:2]
        return start.astype(np.float32), end.astype(np.float32)
