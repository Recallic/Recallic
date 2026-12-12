"""
Exports a trained question splitter (training/splitter/train_splitter.py: splitter.pt + splitter.json) to ONNX, so
recall.split runs on ONNX Runtime with no torch.

    python -m backend.tools.export_splitter_onnx MODEL_DIR OUT_DIR

Writes OUT_DIR/{model.onnx, splitter.json, tokenizer files}: the folder backend/brain/features/splitter.py loads
(recall.split.model or RECALLIC_SPLIT_MODEL) and the layout of the Hugging Face repo. model.onnx takes input_ids and
attention_mask and gives `span` (start and end score per token) and `who` (one score per question). Needs torch and
onnx, at export time only.
"""
import json
import pathlib
import sys


def main(src, out):
    import torch
    from torch import nn
    from transformers import AutoModel, AutoTokenizer
    src, out = pathlib.Path(src).expanduser(), pathlib.Path(out).expanduser()
    meta = json.load(open(src / "splitter.json"))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.enc = AutoModel.from_pretrained(meta["base"])
            self.head = nn.Linear(self.enc.config.hidden_size, 2)
            self.who = nn.Linear(self.enc.config.hidden_size, 1)

        def forward(self, input_ids, attention_mask):
            h = self.enc(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            return self.head(h), self.who(h[:, 0])

    net = Net()
    state = torch.load(src / "splitter.pt", map_location="cpu")
    if not meta.get("who"):
        state = {**state, "who.weight": net.who.weight.data * 0, "who.bias": net.who.bias.data * 0}
    net.load_state_dict(state)
    net.eval()
    tok = AutoTokenizer.from_pretrained(meta["base"])
    enc = tok("Who runs the company that makes the Model 3?", return_tensors="pt")
    out.mkdir(parents=True, exist_ok=True)
    axes = {0: "batch", 1: "tokens"}
    torch.onnx.export(net, (enc["input_ids"], enc["attention_mask"]), str(out / "model.onnx"),
                      input_names=["input_ids", "attention_mask"], output_names=["span", "who"],
                      dynamic_axes={"input_ids": axes, "attention_mask": axes, "span": axes, "who": {0: "batch"}},
                      opset_version=17, dynamo=False)
    tok.save_pretrained(out)
    json.dump(meta, open(out / "splitter.json", "w"))
    print(f"wrote {out}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
