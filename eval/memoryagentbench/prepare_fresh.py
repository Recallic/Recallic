"""
PROTOCOL.md amendment 2: turns the fresh set (eval/data/fresh/memoryagentbench/set1.json) into run_recallic.py's
input, one fact per message, with the questions in the benchmark's form.

    python3 eval/memoryagentbench/prepare_fresh.py SET_JSON OUT_DIR [NAME]   (NAME: fresh1, fresh2, ...)

Prints counts only (the set is not looked at before the run).
"""
import json
import pathlib
import sys


def main():
    src = json.load(open(sys.argv[1]))
    out_dir = pathlib.Path(sys.argv[2]); out_dir.mkdir(parents=True, exist_ok=True)
    facts = src["facts"]
    prefix = sys.argv[3] if len(sys.argv) > 3 else "fresh1"
    data = {name: {"questions": [q["q"] for q in qs], "answers": [q["answers"] for q in qs],
                   "outdated": [q.get("outdated", []) for q in qs], "arms": {"fact": facts}}
            for name, qs in ((f"{prefix}_sh", src["single_hop"]), (f"{prefix}_mh", src["multi_hop"]))}
    json.dump(data, open(out_dir / "data.json", "w"))
    print({"facts": len(facts), **{k: len(v["questions"]) for k, v in data.items()}})


if __name__ == "__main__":
    main()
