"""Preference questions answered and judged the way MemoryBench does it, on our own dev scenarios.

MemoryBench (LongMemEval-S, 2026-12-06) found the evidence for 97% of preference questions but only 33% of answers
were judged right. This script separates the two on our synthetic data (never on LongMemEval): each answerable
preference question of eval/data/dev/aggregation/scenarios.jsonl is answered from three contexts,

    recallic   what Recallic serves: top 10, keep_on_decline (as the MemoryBench provider asks)
    evidence   exactly the messages that hold the preferences (the best any memory could hand over)
    all        every message of the scenario

with MemoryBench's default answer prompt and preference judge (src/prompts/defaults.ts at commit 063b86bf, copied
verbatim below), gpt-4o-mini, temperature 0, at most 1,000 tokens. If even `evidence` scores low, the gap is in the
prompt and the answering model, not in what memory returns.

The rubric is built from each question's answer key with one fixed template (RUBRIC), written before any run.

    .venv/bin/python eval/preference_answers.py --json eval/results/preference_answers/dev_before.json

Needs OPENAI_API_KEY (read by name from the environment or from --env-file). Synthetic data only.
"""
import argparse
import contextlib
import io
import json
import os
import re
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

SCENARIOS = ROOT / "eval/data/dev/aggregation/scenarios.jsonl"
MODEL = "gpt-4o-mini"

# --- MemoryBench prompts, verbatim (src/prompts/defaults.ts, commit 063b86bf) -------------------------------------
def answer_prompt(question, context, question_date):
    context_str = json.dumps(context, indent=2, ensure_ascii=False)
    return f"""You are a question-answering system. Based on the retrieved context below, answer the question.

Question: {question}
Question Date: {question_date or "Not specified"}

Retrieved Context (raw JSON from memory provider):
{context_str}

Instructions:
- The context above is the raw JSON response from a memory search API
- Extract relevant information from the JSON to answer the question
- Consider any temporal/date information present in the data
- If the context contains enough information, provide a clear, concise answer
- If the context does not contain enough information, respond with "I don't know"
- Base your answer ONLY on the provided context

Answer:"""


def assistant_prompt(question, context, question_date):
    """How an app would ask (not MemoryBench's prompt): memories personalise, general knowledge supplies the
    suggestions. Fixed before any run; used only to see whether serving the right memories matters in that case."""
    context_str = json.dumps(context, indent=2, ensure_ascii=False)
    return f"""You are a helpful personal assistant. Today is {question_date or "not specified"}.

Memories about this user from earlier conversations:
{context_str}

The user asks: {question}

Use what the memories say about the user's likes, dislikes and constraints to personalise your answer, and your
general knowledge for the suggestions themselves. Keep it short."""


PREFERENCE_JUDGE_PROMPT = """I will give you a question, a rubric for desired personalized response, and a response from a model. Please answer yes if the response satisfies the desired response. Otherwise, answer no. The model does not need to reflect all the points in the rubric. The response is correct as long as it recalls and utilizes the user's personal information correctly.

Respond with ONLY a JSON object:
{"score": 1, "label": "correct", "explanation": "..."} if the response satisfies the rubric
{"score": 0, "label": "incorrect", "explanation": "..."} if the response does not satisfy the rubric"""


def judge_prompt(question, rubric, hypothesis):
    return f"{PREFERENCE_JUDGE_PROMPT}\n\nQuestion: {question}\nRubric: {rubric}\nSystem's Hypothesis: {hypothesis}"


def parse_judge(text):
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        return 0
    try:
        p = json.loads(m.group(0))
    except json.JSONDecodeError:
        return 0
    return 1 if p.get("score") == 1 or str(p.get("label", "")).lower() == "correct" else 0
# -------------------------------------------------------------------------------------------------------------------

RUBRIC = ("The user would prefer suggestions that respect the preferences they stated earlier: {answer}. "
          "They would not prefer generic suggestions that ignore these preferences.")


def api_key(env_file):
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"]
    if env_file:
        for line in Path(env_file).expanduser().read_text().splitlines():
            if line.startswith("OPENAI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("OPENAI_API_KEY not set (environment or --env-file)")


class OpenAI:
    def __init__(self, key, cache_path):
        self.key = key
        self.cache_path = Path(cache_path)
        self.cache = {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text().splitlines():
                r = json.loads(line)
                self.cache[r["prompt"]] = r["text"]
        self.calls = 0
        self.tokens = 0

    def __call__(self, prompt):
        if prompt in self.cache:
            return self.cache[prompt]
        body = json.dumps({"model": MODEL, "messages": [{"role": "user", "content": prompt}],
                           "temperature": 0, "max_tokens": 1000}).encode()
        for attempt in range(6):
            req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=body,
                                         headers={"Authorization": f"Bearer {self.key}",
                                                  "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    out = json.loads(r.read())
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503) and attempt < 5:
                    time.sleep(2 ** attempt)
                    continue
                raise SystemExit(f"OpenAI HTTP {e.code}: {e.read()[:300]!r}")
        text = out["choices"][0]["message"]["content"].strip()
        self.calls += 1
        self.tokens += out.get("usage", {}).get("total_tokens", 0)
        self.cache[prompt] = text
        with self.cache_path.open("a") as f:
            f.write(json.dumps({"prompt": prompt, "text": text}) + "\n")
        return text


def _ts(day):
    return datetime.strptime(day, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc).timestamp()


def item(m, speaker="user"):
    return {"content": m["text"], "date": m["date"], "speaker": speaker}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--scenarios", default=str(SCENARIOS))
    ap.add_argument("--category", default="preference")
    ap.add_argument("--arms", default="recallic,evidence,all")
    ap.add_argument("--config", default=None, help="a config.yaml to use instead of the default one")
    ap.add_argument("--embedder", default="st:BAAI/bge-small-en-v1.5")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--env-file", default="~/Projects/memorybench/.env.local")
    ap.add_argument("--cache", default=str(ROOT / "eval/results/preference_answers/openai_cache.jsonl"))
    ap.add_argument("--json", required=True)
    args = ap.parse_args()
    arms = args.arms.split(",")

    from phase6.common import read_jsonl
    scenarios = [s for s in read_jsonl(Path(args.scenarios)) if s["category"] == args.category]
    llm = OpenAI(api_key(args.env_file), args.cache)
    Path(args.cache).parent.mkdir(parents=True, exist_ok=True)

    mm = None
    if "recallic" in arms:
        import run_eval
        run_eval.Env(args.embedder, None)
        if args.config:
            os.environ["RECALLIC_CONFIG"] = str(Path(args.config).resolve())
            from backend import settings
            settings.reload()
        from backend.api.deps import get_memory_manager, reset
        reset()
        with contextlib.redirect_stdout(io.StringIO()):
            mm = get_memory_manager()

    rows = []
    for n, s in enumerate(scenarios):
        msgs = s["messages"]
        mem_to_msg = defaultdict(list)
        user = f"pref_{n}"
        if mm:
            with contextlib.redirect_stdout(io.StringIO()):
                for i, m in enumerate(msgs):
                    res = mm.store(user, m["text"], timestamp=_ts(m["date"]))
                    mem_to_msg[res["memory_id"]].append(i)
        for q in s["questions"]:
            if q.get("trap"):
                continue
            ev = sorted(q["evidence"])
            rubric = RUBRIC.format(answer=q["answer"])
            row = {"scenario": s["name"], "q": q["q"], "asked_on": q["asked_on"], "evidence_msgs": ev, "rubric": rubric}
            for arm in arms:
                if arm == "recallic":
                    with contextlib.redirect_stdout(io.StringIO()):
                        out = mm.retrieve(user, q["q"], limit=args.k, keep_on_decline=True)
                    served = [i for m in out["memories"] for i in mem_to_msg[m["id"]]]
                    ctx = [item(msgs[i]) for i in served]
                    row["served"] = served
                    row["served_cover"] = len(set(ev) & set(served)) / len(ev)
                elif arm == "evidence":
                    ctx = [item(msgs[i]) for i in ev]
                else:
                    ctx = [item(m) for m in msgs]
                hyp = llm(answer_prompt(q["q"], ctx, q["asked_on"]))
                verdict = parse_judge(llm(judge_prompt(q["q"], rubric, hyp)))
                row[arm] = {"answer": hyp, "correct": verdict, "idk": "i don't know" in hyp.lower()}
            rows.append(row)
            print(f"{s['name']:<22} " + " ".join(f"{a}={row[a]['correct']}" for a in arms), flush=True)

    summary = {a: {"correct": sum(r[a]["correct"] for r in rows), "i_dont_know": sum(r[a]["idk"] for r in rows),
                   "questions": len(rows)} for a in arms}
    if "recallic" in arms:
        summary["recallic"]["all_evidence_served"] = sum(r["served_cover"] == 1 for r in rows)
    out = {"scenarios": args.scenarios, "category": args.category, "model": MODEL, "k": args.k,
           "config": args.config, "rubric_template": RUBRIC, "summary": summary,
           "new_openai_calls": llm.calls, "new_openai_tokens": llm.tokens, "rows": rows}
    Path(args.json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.json).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2), f"\nOpenAI: {llm.calls} calls, {llm.tokens} tokens")


if __name__ == "__main__":
    main()
