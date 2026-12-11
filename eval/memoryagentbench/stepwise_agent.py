"""
What is question splitting worth? An agent (Gemini free tier, temperature 0) answers the fresh-set questions two ways:

  single     one recall of the question as asked, top 10 memories, the benchmark's prompt (as answer_score.py)
  stepwise   the agent may call recall several times, one simple question per step ("who developed X?" then
             "who founded <that>?"), then answers. Recallic itself makes no LLM call in either arm.

    python eval/memoryagentbench/stepwise_agent.py DATA_JSON OUT_DIR [mh|sh|all]

DATA_JSON is prepare_fresh.py's output. Writes OUT_DIR/stepwise.json (per question: steps, answer, result; resumable
through the Gemini cache) and OUT_DIR/summary.json. Only the synthetic benchmark facts are sent to Gemini.
"""
import contextlib
import io
import json
import pathlib
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval"), str(ROOT / "eval" / "memoryagentbench")]
from answer_score import QUERY, SYSTEM, sub_em  # noqa: E402
from bench.llm import DailyLimit, gemini  # noqa: E402

T0 = 1767225600.0
MAX_STEPS = 4
AGENT = (
    "You answer questions using a memory tool. The memory holds numbered facts; when two facts say the same thing "
    "about the same subject with different values, the one with the larger number is current. Answer only from the "
    "memory, never from real-world knowledge (the facts are deliberately different from the real world).\n"
    "Look things up one step at a time. For a nested question, first look up the inner fact, then use what you found "
    "in the next lookup. Example: for \"Who founded the company that developed X?\" first RECALL: Who developed X? and, "
    "if the memory says Acme, then RECALL: Who founded Acme?\n"
    "Reply with exactly one line and nothing else:\n"
    "RECALL: <one simple, one-step question>\n"
    "or\n"
    "ANSWER: <the short answer>\n"
    "If the memory does not hold what is needed, reply ANSWER: unknown")


def main():
    data = json.load(open(sys.argv[1]))
    out_dir = pathlib.Path(sys.argv[2]); out_dir.mkdir(parents=True, exist_ok=True)
    which = sys.argv[3] if len(sys.argv) > 3 else "all"
    sets = [s for s in data if which == "all" or s.endswith("_" + which)]
    import run_eval
    env = run_eval.Env("st:BAAI/bge-small-en-v1.5")  # noqa: F841
    from backend.api.deps import get_memory_manager, reset
    reset()
    with contextlib.redirect_stdout(io.StringIO()):
        mm = get_memory_manager()
    user, lock = "stepwise", threading.Lock()
    facts = data[sets[0]]["arms"]["fact"]
    for i, msg in enumerate(facts):
        with contextlib.redirect_stdout(io.StringIO()):
            mm.store(user, msg, timestamp=T0 + 60 * i)
    print(f"stored {len(facts)}", flush=True)

    def recall(q):
        with lock, contextlib.redirect_stdout(io.StringIO()):
            r = mm.retrieve(user, q, limit=10, keep_on_decline=True)
        mems = [m.get("content") or "" for m in r.get("memories", [])][:10]
        own = (r.get("answer") or {}).get("text") if r.get("status") == "CONSISTENT" else None
        return mems, own

    def single(q):
        mems, _ = recall(q)
        memory = "\n".join(f"Memory {i + 1}:\n{t}\n" for i, t in enumerate(mems))
        return (gemini(SYSTEM, memory + "\n" + QUERY.format(question=q), max_tokens=40)["text"] or "").strip()

    def stepwise(q):
        log, steps = "", []
        for n in range(MAX_STEPS + 1):
            last = n == MAX_STEPS
            prompt = f"Question: {q}\n{log}\n" + ("You have used all your lookups. Reply with ANSWER now." if last
                                                  else "Your next line:")
            line = (gemini(AGENT, prompt, max_tokens=60)["text"] or "").strip().splitlines()[0:1]
            line = line[0] if line else ""
            m = re.match(r"\s*RECALL:\s*(.+)", line, re.I)
            if m and not last:
                sub = m.group(1).strip()
                mems, own = recall(sub)
                steps.append({"recall": sub, "own_answer": own, "memories": mems[:3]})
                log += (f"\nLookup {n + 1}: {sub}\n" + (f"Memory's own answer: {own}\n" if own else
                                                        "Memory's own answer: (not sure)\n")
                        + "Memories found:\n" + "\n".join(f"- {t}" for t in mems) + "\n")
                continue
            a = re.sub(r"^\s*ANSWER:\s*", "", line, flags=re.I).strip()
            return a, steps
        return "", steps

    path = out_dir / "stepwise.json"
    out = json.load(open(path)) if path.exists() else {}
    todo = [(s, qi) for s in sets for qi in range(len(data[s]["questions"])) if f"{s}|{qi}" not in out]

    def one(item):
        s, qi = item
        q, golds = data[s]["questions"][qi], data[s]["answers"][qi]
        try:
            a1 = single(q)
            a2, steps = stepwise(q)
        except DailyLimit as e:
            return item, {"error": str(e)}
        grade = lambda a: ("declined" if not a or a.lower().strip(" .") == "unknown"  # noqa: E731
                           else "correct" if sub_em(a, golds) else "wrong")
        return item, {"q": q, "gold": golds, "single": a1, "single_result": grade(a1),
                      "stepwise": a2, "stepwise_result": grade(a2), "steps": steps}

    stopped = None
    with ThreadPoolExecutor(3) as pool:
        for n, ((s, qi), v) in enumerate(pool.map(one, todo), 1):
            if "error" in v:
                stopped = v["error"]
                continue
            out[f"{s}|{qi}"] = v
            if n % 10 == 0:
                json.dump(out, open(path, "w"), indent=1)
                print(f"{n}/{len(todo)}", flush=True)
    json.dump(out, open(path, "w"), indent=1)
    summary = {"model": "gemini (bench.llm default)", "stopped": stopped, "sets": {}}
    for s in sets:
        rows = [v for k, v in out.items() if k.startswith(s + "|")]
        summary["sets"][s] = {"n": len(rows), "of": len(data[s]["questions"]),
                              **{arm: {r: sum(v[arm + "_result"] == r for v in rows)
                                       for r in ("correct", "wrong", "declined")} for arm in ("single", "stepwise")},
                              "recalls_per_question": round(sum(len(v["steps"]) for v in rows) / max(len(rows), 1), 2)}
    json.dump(summary, open(out_dir / "summary.json", "w"), indent=1)
    print(json.dumps(summary, indent=1), flush=True)


if __name__ == "__main__":
    main()
