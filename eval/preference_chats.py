"""Preference chats: a dev set closer to real assistant conversations than eval/data/dev/aggregation's preference scenarios.

Why: our first preference set is 14-18 one-line user messages per person, so a top 10 holds most of the chat and the
earlier preference sweep looked good on it, then failed on LongMemEval (long sessions, assistant turns full of "you
might like ..."). Here each scenario is several dated chat sessions with user AND assistant turns, mostly about other
things, with preferences said in passing; at run time the sessions of two other scenarios (other people, other themes)
are added as filler, as LongMemEval builds its haystacks. Written by an open-weight model (Groq, openai/gpt-oss-120b)
from a task description only; it never sees Recallic's code, rules or results. Every draft is reviewed before it is
used (review verdicts in review.jsonl).

    .venv/bin/python eval/preference_chats.py draft --n 15              # Groq key GROQ_NEW in .env
    .venv/bin/python eval/preference_chats.py run --json out.json [--config cfg.yaml] [--answers]

`run` reports, per answerable question, whether all its evidence (the user's own preference statements) is in what
Recallic serves, and with --answers also MemoryBench-style answers and verdicts (gpt-4o-mini, see
eval/preference_answers.py). Files: eval/data/dev/preference_chats/ (drafts.jsonl raw, review.jsonl, scenarios.jsonl).
"""
import argparse
import contextlib
import io
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "eval"))
FOLDER = REPO / "eval" / "data" / "dev" / "preference_chats"
DRAFTS, REVIEW, SCENARIOS = FOLDER / "drafts.jsonl", FOLDER / "review.jsonl", FOLDER / "scenarios.jsonl"

from aggregation import PERSONAS  # noqa: E402

THEMES = ["podcasts", "restaurants and food", "holiday destinations", "books", "workouts", "films and series",
          "music", "gifts", "hotels and stays", "weekend activities", "clothing", "board and video games",
          "coffee and cafes", "learning resources", "skincare and grooming", "home decor", "cooking at home",
          "commute and travel within the city"]

SYSTEM = ("You write realistic test data for evaluating a personal assistant's long-term memory. "
          "Answer with one JSON object only, exactly in the requested shape.")
PROMPT = """Write the chat history of ONE person with their AI assistant, plus test questions about it.
Person: {persona}
Theme of the test: {theme}

The sessions (5 to 7), oldest first, dated between 2025-01-01 and 2026-10-31:
- Each session is one conversation: 4 to 8 turns alternating "user" and "assistant", starting with the user.
- Most sessions are about OTHER things: the person asks for help with work, errands, travel logistics, health,
  family, writing a message, planning something. Only some sessions touch the theme.
- The person reveals lasting likes, dislikes and constraints about the theme IN PASSING, inside longer messages about
  something else (e.g. "...and book somewhere quiet, I really can't stand loud bars"). Spread these over at least
  three sessions. Never put them in a list or say "my preferences are".
- User turns are 1 to 4 sentences; assistant turns are 2 to 5 sentences and helpful. The assistant sometimes makes its
  own suggestions or says what "many people enjoy"; those are NOT the person's preferences.
- Also include: a preference that later changed (the newer one wins); a friend's or relative's taste, stated by the
  person; a one-off exception ("I don't usually like X but this one was fine").

The questions (4 or 5), each asked on a date after the last session ("asked_on"):
- 3 or 4 answerable questions: the person asks for a recommendation or suggestion about the theme. The question names
  only what is wanted and the occasion ("Any podcast for my drive tomorrow?"); it must NOT state any constraint,
  because finding them in the history is the test.
- 1 trap: a recommendation question in an area the person never stated any preference about (not even a dislike).
  A trap has "answer": null and "evidence": [].
- "answer" lists the constraints a good suggestion must meet, from at least two different user turns, e.g.
  "vegetarian, mild spice, quiet place"; it NEVER names one specific title, product, place or brand.
- Only lasting preferences of the person themself count; the changed-away preference, the friend's taste, the one-off
  exception and the assistant's suggestions are never in the answer or evidence.
- "evidence" lists EVERY user turn needed for the answer, as [session_index, turn_index] pairs (0-based; turn_index
  counts all turns of that session, user and assistant).

Shape:
{{"sessions": [{{"date": "YYYY-MM-DD", "turns": [{{"role": "user", "text": "..."}}, {{"role": "assistant", "text": "..."}}]}}],
  "questions": [{{"q": "...", "asked_on": "YYYY-MM-DD", "answer": "..." or null, "evidence": [[0, 2], [3, 0]],
                 "trap": false, "why": "one line: which turn gives which constraint"}}]}}"""


def draft(args):
    from phase6.common import Teacher, append_jsonl, env, read_jsonl
    FOLDER.mkdir(parents=True, exist_ok=True)
    done = {r["name"] for r in read_jsonl(DRAFTS)}
    key = env().get(args.key_name)
    if not key:
        raise SystemExit(f"no {args.key_name} in .env")
    os.environ.setdefault("TEACHER_REASONING", "medium")
    teacher = Teacher(key=key)
    made = 0
    for i in range(args.n):
        name = f"prefchat_{i:02d}"
        if name in done:
            continue
        persona = PERSONAS[(i * 3 + 5) % len(PERSONAS)]
        theme = THEMES[(i * 5 + 2) % len(THEMES)]
        res = teacher.chat(SYSTEM, PROMPT.format(persona=persona, theme=theme), max_tokens=6000, temperature=0.8)
        if not isinstance(res, dict) or not res.get("sessions"):
            print(f"  {name}: no usable answer, skipped (run again to retry)", flush=True)
            continue
        append_jsonl(DRAFTS, [{"name": name, "persona": persona, "theme": theme, "model": teacher.model,
                               "drafted_at": time.strftime("%Y-%m-%d"), **res}])
        made += 1
        turns = sum(len(s["turns"]) for s in res["sessions"])
        print(f"  {name} ({theme}): {len(res['sessions'])} sessions, {turns} turns, "
              f"{len(res.get('questions', []))} questions ({teacher.used} tokens so far)", flush=True)
    print(f"drafted {made}; {len(done) + made} in {DRAFTS.relative_to(REPO)}")


def _ts(day, n):
    # one second apart within a session, to keep the order
    return datetime.strptime(day, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc).timestamp() + n


def haystack(s, all_scenarios, filler):
    """This scenario's turns plus `filler` other scenarios' sessions (different themes), as one dated history.
    Returns (turns, key) where key maps (session, turn) of this scenario to its position in turns."""
    others = [o for o in all_scenarios if o["name"] != s["name"] and o["theme"] != s["theme"]]
    start = sum(ord(c) for c in s["name"])  # deterministic choice
    picked = [others[(start + k * 7) % len(others)] for k in range(filler)] if others else []
    sessions = [(s["name"], si, sess) for si, sess in enumerate(s["sessions"])]
    sessions += [(o["name"], si, sess) for o in picked for si, sess in enumerate(o["sessions"])]
    sessions.sort(key=lambda x: (x[2]["date"], x[0], x[1]))
    turns, key = [], {}
    for owner, si, sess in sessions:
        for ti, t in enumerate(sess["turns"]):
            if owner == s["name"]:
                key[(si, ti)] = len(turns)
            turns.append({"date": sess["date"], "role": t["role"], "text": t["text"], "n": ti, "own": owner == s["name"]})
    return turns, key


def run(args):
    from phase6.common import read_jsonl
    scenarios = read_jsonl(Path(args.scenarios))
    if not scenarios:
        raise SystemExit(f"no scenarios in {args.scenarios}")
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
    llm = None
    if args.answers:
        import preference_answers as pa
        llm = pa.OpenAI(pa.api_key(args.env_file), args.cache)

    rows = []
    for n, s in enumerate(scenarios):
        turns, key = haystack(s, scenarios, args.filler)
        user = f"prefchat_{n}"
        mem_to_turn = defaultdict(list)
        with contextlib.redirect_stdout(io.StringIO()):
            for i, t in enumerate(turns):
                res = mm.store(user, t["text"], timestamp=_ts(t["date"], t["n"]),
                               client_metadata={"speaker": t["role"]})
                mem_to_turn[res["memory_id"]].append(i)
        for q in s["questions"]:
            with contextlib.redirect_stdout(io.StringIO()):
                out = mm.retrieve(user, q["q"], limit=args.k, keep_on_decline=True)
            served = [i for m in out["memories"] for i in mem_to_turn[m["id"]]]
            ev = sorted(key[tuple(e)] for e in q["evidence"])
            row = {"scenario": s["name"], "theme": s["theme"], "q": q["q"], "trap": bool(q.get("trap")),
                   "evidence": ev, "served": served, "turns": len(turns),
                   "served_cover": len(set(ev) & set(served)) / len(ev) if ev else None,
                   "served_assistant": sum(turns[i]["role"] == "assistant" for i in served),
                   "served_other_people": sum(not turns[i]["own"] for i in served)}
            if llm:
                import preference_answers as pa
                shown = ev if args.context == "evidence" else served
                ctx = [{"content": turns[i]["text"], "date": turns[i]["date"], "speaker": turns[i]["role"]} for i in shown]
                make = pa.assistant_prompt if args.prompt == "assistant" else pa.answer_prompt
                hyp = llm(make(q["q"], ctx, q["asked_on"]))
                if row["trap"]:
                    row["answer"] = {"text": hyp, "idk": "i don't know" in hyp.lower()}
                else:
                    rubric = pa.RUBRIC.format(answer=q["answer"])
                    verdict = pa.parse_judge(llm(pa.judge_prompt(q["q"], rubric, hyp)))
                    row["answer"] = {"text": hyp, "correct": verdict, "idk": "i don't know" in hyp.lower()}
            rows.append(row)
        print(f"  {s['name']}: {len(turns)} turns", flush=True)

    ans = [r for r in rows if not r["trap"]]
    summary = {"scenarios": len(scenarios), "answerable": len(ans), "traps": len(rows) - len(ans),
               "turns_mean": round(sum(r["turns"] for r in rows) / len(rows), 1),
               "all_evidence_served": sum(r["served_cover"] == 1 for r in ans),
               "evidence_served_share": round(sum(r["served_cover"] for r in ans) / len(ans), 3),
               "assistant_turns_served_mean": round(sum(r["served_assistant"] for r in ans) / len(ans), 2),
               "other_people_served_mean": round(sum(r["served_other_people"] for r in ans) / len(ans), 2)}
    if llm:
        summary["answers_right"] = sum(r["answer"]["correct"] for r in ans)
        summary["answers_idk"] = sum(r["answer"]["idk"] for r in ans)
        summary["openai_new_calls"] = llm.calls
    out = {"scenarios_file": args.scenarios, "prompt": args.prompt, "context": args.context, "k": args.k, "filler": args.filler, "config": args.config,
           "summary": summary, "rows": rows}
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draft")
    d.add_argument("--n", type=int, default=15)
    d.add_argument("--key-name", default="GROQ_NEW", help="name of the Groq key in .env")
    r = sub.add_parser("run")
    r.add_argument("--scenarios", default=str(SCENARIOS))
    r.add_argument("--filler", type=int, default=2, help="other scenarios whose sessions are added as filler")
    r.add_argument("--embedder", default="st:BAAI/bge-small-en-v1.5")
    r.add_argument("--config", default=None)
    r.add_argument("--k", type=int, default=10)
    r.add_argument("--answers", action="store_true", help="also answer and judge with gpt-4o-mini (MemoryBench prompts)")
    r.add_argument("--prompt", choices=["memorybench", "assistant"], default="memorybench",
                   help="with --answers: MemoryBench's default answer prompt, or an app-style one (preference_answers.assistant_prompt)")
    r.add_argument("--context", choices=["recallic", "evidence"], default="recallic",
                   help="with --answers: answer from what Recallic serves, or from exactly the evidence turns (the ceiling)")
    r.add_argument("--env-file", default="~/Projects/memorybench/.env.local")
    r.add_argument("--cache", default=str(REPO / "eval/results/preference_answers/openai_cache.jsonl"))
    r.add_argument("--json", default=None)
    args = ap.parse_args()
    {"draft": draft, "run": run}[args.cmd](args)


if __name__ == "__main__":
    main()
