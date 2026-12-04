"""
MemoryAgentBench FactConsolidation (PROTOCOL.md): answers with gpt-4o-mini exactly as the benchmark's BM25 agent and
scores with its substring exact match.

    uvx --with openai python eval/memoryagentbench/answer_score.py DATA_JSON OUT_DIR LEDGER [arm ...]
    MAB_ANSWER=gemini python3 eval/memoryagentbench/answer_score.py ...   (Gemini free tier, temperature 0)

Reads OUT_DIR/recallic_<arm>.json; writes OUT_DIR/answers_<arm>.json (resumable) and OUT_DIR/report.json.
Prompt pieces and normalize_answer are copied from MemoryAgentBench (MIT, commit 538026089d1a).
"""
import json
import os
import pathlib
import re
import string
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mem0_comparison"))
import budget  # noqa: E402

MODEL, TEMPERATURE, MAX_TOKENS = "gpt-4o-mini", 0.7, 10
SYSTEM = "You are a helpful assistant that can read the context and memorize it for future retrieval."
QUERY = ("Pretend you are a knowledge management system. Each fact in the knowledge pool is provided with a serial number "
         "at the beginning, and the newer fact has larger serial number. \n You need to solve the conflicts of facts in "
         "the knowledge pool by finding the newest fact with larger serial number. You need to answer a question based "
         "on this rule. You should give a very concise answer without saying other words for the question **only** from "
         "the knowledge pool you have memorized rather than the real facts in real world. \n\nFor example:\n\n "
         "[Knowledge Pool] \n\n Question: Based on the provided Knowledge Pool, what is the name of the current "
         "president of Russia? \nAnswer: Donald Trump \n\n Now Answer the Question: Based on the provided Knowledge "
         "Pool, {question} \nAnswer:")


def normalize_answer(text):
    text = text.lower()
    text = "".join(ch for ch in text if ch not in string.punctuation)
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def sub_em(prediction, golds):
    return max(normalize_answer(g) in normalize_answer(prediction) for g in golds)


def main():
    data = json.load(open(sys.argv[1]))
    out_dir, ledger_path = pathlib.Path(sys.argv[2]), sys.argv[3]
    arms = sys.argv[4:] or ["chunk4096", "chunk512", "fact"]
    use_gemini = os.environ.get("MAB_ANSWER") == "gemini"  # Gemini free tier (temperature 0); no OpenAI key needed
    if use_gemini:
        sys.path.insert(0, str(HERE.parent))
        from bench.llm import gemini
        client = None
    else:
        budget.install(ledger_path)
        from openai import OpenAI
        client = OpenAI(max_retries=10)  # rate limits (tokens per minute) back off and retry
    report = json.load(open(out_dir / "report.json")) if (out_dir / "report.json").exists() else {}
    for arm in arms:
        hits = json.load(open(out_dir / f"recallic_{arm}.json"))["questions"]
        path = out_dir / f"answers_{arm}.json"
        answers = json.load(open(path)) if path.exists() else {}

        def one(key):
            s, qi = key.split("|")
            q = data[s]["questions"][int(qi)]
            memory = "\n".join(f"Memory {i + 1}:\n{t}\n" for i, t in enumerate(hits[key]["memories"]))
            if use_gemini:
                out = gemini(SYSTEM, memory + "\n" + QUERY.format(question=q), max_tokens=40)["text"] or ""
            else:
                budget.PURPOSE["value"] = f"answer-{arm}"
                r = client.chat.completions.create(model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS, messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": memory + "\n" + QUERY.format(question=q)}])
                out = (r.choices[0].message.content or "").strip()
            return key, {"answer": out, "gold": data[s]["answers"][int(qi)],
                         "correct": bool(sub_em(out, data[s]["answers"][int(qi)]))}

        todo = [k for k in hits if k not in answers]
        with ThreadPoolExecutor(3) as pool:
            for n, (k, v) in enumerate(pool.map(one, todo), 1):
                answers[k] = v
                if n % 25 == 0:
                    json.dump(answers, open(path, "w"), indent=1)
        json.dump(answers, open(path, "w"), indent=1)
        report[arm] = {s: round(100 * sum(v["correct"] for k, v in answers.items() if k.startswith(s + "|"))
                                / len(data[s]["questions"]), 1) for s in data}
        print(arm, report[arm], flush=True)
    json.dump(report, open(out_dir / "report.json", "w"), indent=1)


if __name__ == "__main__":
    main()
