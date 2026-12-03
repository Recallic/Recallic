"""
Exports the three default models to ONNX for models.runtime: onnx (embedded mode; prototype 3 Dec 2026).

    pip install "optimum[onnxruntime]"          # export time only; the runtime needs onnxruntime + transformers
    python -m backend.tools.export_onnx [--out DIR]

Writes DIR/<model name with "/" -> "--">/ {model.onnx, tokenizer files}, the layout backend/brain/models/
onnx_runtime.py loads (DIR defaults to <storage>/models/onnx; set models.onnx.dir or RECALLIC_ONNX_DIR to use another).
Same weights as the torch models: on LoCoMo text the embeddings matched to cosine 1.000000, re-ranker scores to
1e-5 and the answer check's answer/decline decisions on 400 of 400 (eval/results/embedded/README.md).
"""
import argparse
import json
import os
import subprocess
import sys

from backend import settings

MODELS = [
    # (config key giving the model name, default, optimum task, sentence-embedding pooling to record)
    ("models.local.embedding_model", "BAAI/bge-small-en-v1.5", "feature-extraction", {"pooling_mode_cls_token": True, "normalize": True}),
    ("recall.rerank.model", "cross-encoder/ms-marco-MiniLM-L-6-v2", "text-classification", None),
    ("recall.answer_check.model", "deepset/roberta-base-squad2", "question-answering", None),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    from backend.brain.models import onnx_runtime
    if args.out:
        os.environ["RECALLIC_ONNX_DIR"] = args.out
    for key, default, task, pooling in MODELS:
        name = settings.get(key) or default
        target = onnx_runtime.model_dir(name)
        if os.path.exists(os.path.join(target, "model.onnx")):
            print(f"{name}: already exported at {target}")
            continue
        os.makedirs(target, exist_ok=True)
        print(f"{name}: exporting ({task}) -> {target}")
        subprocess.run([sys.executable, "-m", "optimum.exporters.onnx", "--model", name, "--task", task, target], check=True)
        if pooling:
            with open(os.path.join(target, "sentence_pooling.json"), "w") as f:
                json.dump(pooling, f)


if __name__ == "__main__":
    main()
