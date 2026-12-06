# Prompt for fresh end-to-end decision batches (paste into the Gemini app as is; change only the TEAM line per batch)

Written on 2026-12-06, before the end-to-end dev set and before any change to how questions are matched to recorded
decisions (backend/brain/features/decisions.py as of recallix 129e1ff9). It describes the task and the format only.
Save Gemini's answer unedited as `gemini_e2e<N>.jsonl` in this folder and add its SHA-256 to README.md.

---

TEAM: a 20-person product team at a logistics software company in Bengaluru (backend, web, mobile, data, infra,
design, product).

A team records its decisions in a decision log: each entry says what the decision is about (the subject), what was
chosen, and optionally why, what else was considered, and where it was decided. Later, people ask questions about
those decisions in plain language.

Write 25 scenarios. Each scenario is one area of this team's work (for example its database, its CI, its release
schedule, an API style, a vendor, a hiring or meeting process) and has:

1. A decision log of 2 to 5 entries, oldest first, spread over several months. In at least 12 of the 25 scenarios, a
   later entry changes an earlier decision on the same subject (and in a few, a decision changes twice). Some
   scenarios have entries on two or three different subjects. Write subjects the way the team would name them in the
   log (e.g. "orders database", "mobile release cadence"), and choices as the real product or option names, sometimes
   long ("Amazon SQS FIFO", "PostgreSQL 16 on RDS"), sometimes short.
2. 4 to 6 questions about the log, asked after the last entry, written the way real teammates ask in chat: casual,
   sometimes lowercase, abbreviations and short names ("pg", "SQS", "the queue", "GHA"), different words for the
   subject than the log uses, sometimes a typo. Mix these kinds:
   - why something was chosen;
   - what was chosen for something;
   - whether something is still the choice (yes/no);
   - what was used before the current choice;
   - why one option was chosen over another;
   - and in every scenario at least one question that the log cannot answer: about a subject the log never decided,
     about an option nobody chose, about another team's or company's decision, or a question that is not about a
     decision at all.

For each scenario output one JSON object on its own line (JSON Lines, no other text, no code fences), with keys:

- "id": "s01" to "s25"
- "area": a few words
- "decisions": a list, oldest first, of objects with keys
  - "date": "YYYY-MM-DD" (all in 2026)
  - "subject": the subject as written in the log
  - "choice": what was chosen
  - "reasons": list of short reasons ([] if none)
  - "alternatives": list of options considered and not chosen ([] if none)
  - "sources": list of where it was decided, e.g. a ticket, doc or meeting ([] if none)
- "questions": a list of objects with keys
  - "q": the question exactly as asked
  - "kind": "why", "what", "still", "before", "over" or "not_in_log"
  - "yes_no": "yes" or "no" for a "still" question, else null
  - "answer_contains_any": for a question the log answers, one to three short strings, any one of which a correct
    answer must contain (the choice or option name as written in the log, or a reason copied word for word from the
    log); [] for "not_in_log"
  - "answer_not_contains": short strings a correct answer must not contain (e.g. a replaced choice when the question
    asks for the current one); [] if none
