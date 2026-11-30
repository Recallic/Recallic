"""
Training pairs for the update classifier (research roadmap step 6): (earlier message, later message) -> does the later
one replace a fact stated in the earlier one?

    nice -n 10 .venv/bin/python training/update_classifier/generate.py --requests 200            # both generators
    nice -n 10 .venv/bin/python training/update_classifier/generate.py --requests 5 --dry-run    # print, keep nothing

Written by open-weight models on Groq (openai/gpt-oss-120b and qwen/qwen3.8-27b, each on both keys), never by
Gemini: the Gemini update batches (eval/data/fresh/updates) stay an independent test, in a different model's style.
No evaluation example is shown to the generators. Each request asks for 10 pairs for one persona and a few topics,
with the kind of each pair fixed by the request (the label comes from how the pair was built, not from a model
judging it):

  replaces       the later message changes the fact: an explicit switch, cancel-and-rebook, a correction, "now X"
  not_yet        the later message is about the same thing but changes nothing yet: a complaint, a problem, a plan
                 or a thought ("thinking of switching"), a question
  both_true      the later message adds a different fact on the same topic; both stay true
  other_person   the later message gives the same kind of fact about someone else

Checks (a pair failing any is dropped): the values (at most 8 words) appear word for word in the right message, old and new values
differ and do not contain each other, a "replaces" pair's new value is not already in the earlier message.
Output: .phase6_data/update_pairs/<model>.jsonl (appended; rerun to add more), one pair per line.
"""
import argparse
import json
import re
import random
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase6.common import DATA, Teacher, env  # noqa: E402

OUT = DATA / "update_pairs"
KINDS = {"replaces": 4, "not_yet": 2, "both_true": 2, "other_person": 2}
# --focus implicit: the classifier's misses (30 Nov, eval/results/update_classifier) are updates where the new value
# just appears with no change word; the look-alikes it must still reject are a second, also-true fact on the same
# topic and the same kind of fact about a family member ("ma" vs "baba").
KINDS_IMPLICIT = {"replaces_implicit": 4, "both_true_lookalike": 2, "other_person_family": 2, "not_yet": 2}
LABEL = {"replaces_implicit": "replaces", "both_true_lookalike": "both_true", "other_person_family": "other_person"}
CHANGE_WORDS = re.compile(r"\b(?:switch\w*|instead|chang\w*|mov(?:e|ed|ing)|shift\w*|replac\w*|no longer|anymore|"
                          r"stopp?\w*|quit|left|cancel\w*|new|now|from now|updat\w*|transferr?\w*|gave up|dropp?ed|"
                          r"not .{0,20} any ?more|earlier|before|old)\b", re.I)

AGES = list(range(19, 72, 3))
JOBS = ["nurse", "bank clerk", "uber driver", "college student", "school principal", "ca intern", "data analyst",
        "civil engineer", "homemaker", "kirana store owner", "dentist", "freelance designer", "sales manager",
        "government officer", "retired army officer", "startup founder", "chef", "pharmacist", "lawyer", "farmer",
        "call centre agent", "photographer", "physiotherapist", "real estate agent", "professor", "electrician",
        "yoga teacher", "journalist", "hr executive", "factory supervisor"]
PLACES = ["Pune", "Lucknow", "Kochi", "Jaipur", "Indore", "Guwahati", "Bhubaneswar", "Nagpur", "Mysuru", "Surat",
          "Chandigarh", "Coimbatore", "Vizag", "Patna", "Dehradun", "Goa", "Ahmedabad", "Mumbai", "Delhi", "Hyderabad",
          "Kolkata", "Chennai", "Bengaluru", "Singapore", "Dubai", "London", "Toronto", "a small town in Kerala",
          "a village near Nashik", "New Jersey"]
STYLES = ["all lowercase texting, short, no punctuation, some abbreviations",
          "normal sentences with capitals and full stops",
          "casual, a mix of lowercase and capitals, the odd typo",
          "Indian English with a few Hindi or regional words written in English letters",
          "terse notes to self, dropping the subject ('booked ...', 'switched ...')"]
TOPICS = ["home city or area", "landlord or rent", "job or employer", "manager or team", "office location",
          "commute", "vehicle", "phone", "laptop", "internet provider", "mobile network", "bank account",
          "credit card", "insurance", "investment or savings", "doctor", "medicine or dose", "diet", "allergy",
          "gym or workout", "sport or hobby class", "coach or tutor", "child's school", "pet and vet",
          "cook, maid or driver", "grocery shop or app", "favourite restaurant", "coffee or tea", "streaming service",
          "music or podcast", "book being read", "course or exam", "travel plan", "hotel or stay booking",
          "flight or train", "event date or venue", "meeting or class timing", "appointment", "gift or purchase",
          "clothing or footwear", "skincare or haircut place", "relative's visit", "religious or festival plan",
          "weekend routine", "password-free account settings like email or phone number"]

SYSTEM = """You write realistic test data for a personal AI assistant's memory. The assistant stores every message the
user sends it. You write pairs of messages the same user sent on different days, plus the question they might ask
later. Follow the requested kind exactly. Reply as JSON: {"pairs": [...]}."""

KIND_TEXT = {
    "replaces": ("the later message CHANGES a fact from the earlier one: the earlier value is no longer true. Vary how: "
                 "an explicit switch, a cancellation and a new booking, a correction of a mistake, a move, a "
                 "replacement after something broke, or just stating the new value as now true"),
    "not_yet": ("the later message is about the same thing but does NOT change the fact yet: a complaint, a problem, "
                "a price rise, a plan or a thought of changing it, a question, a comparison. The earlier value is still "
                "true. Do not name a new value as chosen"),
    "both_true": ("the later message adds a DIFFERENT fact on the same topic that does not replace the earlier one: "
                  "a second item, another context or time, an additional thing. Both stay true"),
    "other_person": ("the later message gives the same kind of fact about SOMEONE ELSE (a named friend, relative or "
                     "colleague, often lowercase in texting). The user's own fact from the earlier message stays true"),
    "replaces_implicit": ("the later message replaces the fact WITHOUT any change word. It must fill the SAME slot as "
                          "the earlier one: the same purpose, the same owner, the same occasion, where only one value can "
                          "be true at a time (the gym I go to; how I get to work; who cooks my lunch; my landlord; my "
                          "current phone). It just states the new value as the user's present situation, the way people "
                          "text ('joined chisel fitness near my flat' after 'going to cult fit for workouts'; 'taking the "
                          "metro to office these days' after 'bus to office every morning'). NOT a second item for a "
                          "different purpose (that is both_true). The question must ask about that same slot. Do NOT use "
                          "words like switched, instead, changed, moved, shifted, replaced, new, now, no longer, "
                          "anymore, stopped, quit, left, cancelled, earlier, old"),
    "both_true_lookalike": ("the later message names a DIFFERENT place, brand or person of the same type as the earlier "
                            "one, for a different purpose or occasion, so it looks like a switch but both stay true "
                            "(earlier: daily gym; later: a weekend swimming pool. earlier: phone for work; later: a "
                            "phone bought for mom). No change words"),
    "other_person_family": ("the later message gives the same kind of fact about a FAMILY MEMBER, named by relation the "
                            "way people text (ma, mom, papa, baba, dadi, bhaiya, didi, my sister, hubby, my son), e.g. "
                            "the user's medicine earlier, baba's medicine later. The user's own fact stays true"),
}


def request_text(rng, focus=None):
    persona = f"a {rng.choice(AGES)}-year-old {rng.choice(JOBS)} in {rng.choice(PLACES)}"
    style = rng.choice(STYLES)
    topics = rng.sample(TOPICS, 5)
    kinds = [k for k, n in (KINDS_IMPLICIT if focus == "implicit" else KINDS).items() for _ in range(n)]
    rng.shuffle(kinds)
    lines = "\n".join(f"{i + 1}. kind \"{k}\": {KIND_TEXT[k]}" for i, k in enumerate(kinds))
    return persona, style, f"""Persona: {persona}. Writing style: {style}.
Topics to use (spread across them, any order): {", ".join(topics)}.

Write 10 pairs, in this order and of these kinds:
{lines}

Each pair is an object with:
- "kind": as listed above
- "topic": a few words
- "earlier": the user's earlier message (one message, natural, specific, 6-30 words)
- "later": the user's later message, days or weeks after (same rules)
- "question": what the user might ask afterwards about their OWN current fact (first person)
- "old_value": the user's value in the earlier message (a short exact phrase copied from "earlier")
- "new_value": for "replaces" and "replaces_implicit", the new value (a short exact phrase copied from "later");
  for the other kinds except "not_yet", the other fact's value (copied from "later"); for "not_yet", "" (empty)

The question's correct answer is "new_value" for "replaces" and "replaces_implicit", and "old_value" for the other
kinds. Make the messages
varied and realistic, with real-sounding names, brands and places. Don't reuse the same wording between pairs."""


def valid(p):
    try:
        if p.get("kind") == "replaces_implicit" and CHANGE_WORDS.search(str(p.get("later", ""))):
            return False  # it must be an update WITHOUT a change word
        if p.get("kind") == "both_true_lookalike" and CHANGE_WORDS.search(str(p.get("later", ""))):
            return False
        p["subkind"] = p.get("kind")
        p["kind"] = LABEL.get(p.get("kind"), p.get("kind"))
        kind, early, late = p["kind"], p["earlier"].strip(), p["later"].strip()
        old, new = p["old_value"].strip().lower(), (p.get("new_value") or "").strip().lower()
    except (KeyError, AttributeError):
        return False
    if kind not in KIND_TEXT or not early or not late or not p.get("question") or not old:
        return False
    if old not in early.lower() or len(early.split()) > 40 or len(late.split()) > 40 or len(old.split()) > 8:
        return False
    if kind == "not_yet":
        return True
    if not new or new not in late.lower() or old in new or new in old or len(new.split()) > 8:
        return False
    return not (kind == "replaces" and new in early.lower())


def worker(model, key_name, n_requests, seed, dry_run, lock, counts, focus=None):
    key = env().get(key_name)
    if not key:
        print(f"{model}: {key_name} not set, skipped", flush=True)
        return
    teacher = Teacher(key=key, model=model)
    rng = random.Random(seed)
    out = OUT / f"{model.split('/')[-1]}{'_' + focus if focus else ''}.jsonl"
    for i in range(n_requests):
        persona, style, text = request_text(rng, focus)
        res = teacher.chat(SYSTEM, text, max_tokens=3500, temperature=0.9) or {}
        pairs = res.get("pairs") if isinstance(res, dict) else None
        good = [dict(p, persona=persona, style=style, generator=model) for p in (pairs or []) if isinstance(p, dict) and valid(p)]
        with lock:
            counts[f"{model}@{key_name}"] = counts.get(f"{model}@{key_name}", 0) + len(good)
            if dry_run:
                for p in good[:3]:
                    print(json.dumps(p, ensure_ascii=False))
            else:
                with open(out, "a") as f:
                    for p in good:
                        f.write(json.dumps(p, ensure_ascii=False) + "\n")
            print(f"{model}@{key_name}: request {i + 1}/{n_requests}, kept {len(good)}/{len(pairs or [])}, "
                  f"total {counts[f'{model}@{key_name}']}, "
                  f"tokens {teacher.used}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", type=int, default=200, help="requests per generator (10 pairs each)")
    ap.add_argument("--seed", type=int, default=7, help="use a new seed when adding to earlier output (new personas)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--focus", choices=["implicit"], default=None,
                    help="implicit: updates with no change word plus their look-alikes (written to <model>_implicit.jsonl)")
    ap.add_argument("--models", default=None,
                    help="comma-separated subset of generator models to run (e.g. qwen/qwen3.8-27b), default all")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock, counts = threading.Lock(), {}
    # Groq limits each model per account; the two keys are separate accounts, so all four pairings run at once
    jobs = [("openai/gpt-oss-120b", "GROQ_API_KEY"), ("qwen/qwen3.8-27b", "GROQ_API_KEY"),
            ("openai/gpt-oss-120b", "GROQ_NEW"), ("qwen/qwen3.8-27b", "GROQ_NEW")]
    if args.models:
        keep = set(args.models.split(","))
        jobs = [j for j in jobs if j[0] in keep]
    threads = [threading.Thread(target=worker, args=(m, k, args.requests, args.seed + i, args.dry_run, lock, counts, args.focus))
               for i, (m, k) in enumerate(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("done:", counts)


if __name__ == "__main__":
    main()
