# Comparable LoCoMo benchmark (partial: 2 of 5 test conversations)

Recallic next to two plain baselines in one harness, with the same answer writer, the same grader and the same prompts
for every row, and trick questions scored instead of dropped. Harness: `eval/bench/locomo_bench.py` (answers),
`eval/bench/second_grader.py` (grader agreement). Runs: 29-30 Nov 2026, code as committed on 30 Nov (default
balanced mode, original reader, attribution rule on).

## Setup

| | |
|---|---|
| Data | LoCoMo test split (conversations 5-9 of locomo10.json); categories 1-4 answerable, category 5 trick questions (the thing asked about was never said). **Done so far: conv-44 (158 questions) and conv-47 (181 of 190).** Gemini's free tier allows 500 requests a day, about one conversation; the run resumes from its cache. |
| Rows | **Recallic** alone (its own extractive answer, no LLM); **Recallic + LLM** (Recallic's 10 recalled memories, answer written by the LLM; when Recallic declines the row declines, as an app would); **BM25 + LLM** (10 best BM25 turns); **full conversation + LLM** (the whole conversation, ~35K tokens). |
| Answer writer | gemini-3.5-flash-lite, temperature 0, one prompt for every row (told to resolve relative dates from message dates and to reply "Not mentioned" when the text does not answer). |
| Grader | gpt-4o-mini, a different model family, two rubrics in one call per question: **lenient** ("touches on the same topic", like vendors use) and **strict** (must contain the key facts). Plus LoCoMo token F1 with no grader. A decline counts as wrong on answerable questions; a trick question counts as right only if declined. |
| Second grader | openai/gpt-oss-120b (Groq) re-graded a random sample of 100 conv-47 questions (295 answers): **92.9% of lenient and 90.5% of strict verdicts agree** with gpt-4o-mini (87-93% per row). `second_grader.json`. |
| Cost | Grading ~$0.02 so far (gpt-4o-mini); answers on Gemini's free tier; second grader on Groq's free tier. |

## Results

**conv-47** is the held-out conversation (never inspected while building Recallic; the same one the head-to-head on
the website used). **conv-44** was studied question by question earlier, so it is development data.

conv-47 (181 questions: 150 answerable, 31 trick):

| row | right (lenient) | right (strict) | token F1 | wrong answers | trick questions answered | said "I don't know" | tokens per question |
|---|---|---|---|---|---|---|---|
| Recallic alone | 68 | 51 | 0.39 | 59 | 20 | 34 | 0 |
| **Recallic + LLM** | 93 | 70 | 0.51 | **6** | **3** | 79 | **507** |
| BM25 + LLM | 76 | 63 | 0.44 | 8 | 3 | 94 | 646 |
| Full conversation + LLM | **122** | **93** | **0.65** | 16 | 7 | 36 | 35,422 |

conv-44 (158 questions: 123 answerable, 35 trick; development data):

| row | right (lenient) | right (strict) | token F1 | wrong answers | trick questions answered | said "I don't know" | tokens per question |
|---|---|---|---|---|---|---|---|
| Recallic alone | 48 | 26 | 0.30 | 69 | 31 | 10 | 0 |
| **Recallic + LLM** | 77 | 62 | 0.50 | **12** | **0** | 69 | **652** |
| BM25 + LLM | 60 | 43 | 0.38 | 14 | 2 | 82 | 720 |
| Full conversation + LLM | **93** | **75** | **0.62** | 19 | 4 | 42 | 36,391 |

"Wrong answers" are answers to answerable questions judged wrong by the lenient grader (the most forgiving count);
trick questions answered are wrong answers too.

## Reading

- **As the memory under an LLM, Recallic gives the fewest wrong answers of any row**: on both conversations together
  21 wrong (18 + 3 trick questions) against 46 for the full conversation and 27 for BM25, with 62 times fewer tokens
  than the full conversation.
- **The full conversation gets the most answers right** (215 vs 170 lenient over both): with ~35K tokens per question
  a strong reader finds more. Recallic + LLM declines more often instead (148 vs 78 "I don't know"), which is the
  trade Recallic is built for: a refusal instead of a wrong answer.
- **Recallic beats BM25 with the same LLM** on right answers (170 vs 136) with fewer wrong ones.
- **Recallic's own extractive answers are the weak row** (128 wrong, 51 trick questions answered over both): the small
  extractive reader is a poor answer writer on conversational data. Its value is choosing the memories and deciding
  when to decline, not phrasing the answer.

## Caveats

- Partial: 2 of the 5 test conversations; one of the two is development data. The remaining three run as Gemini's
  free daily quota allows.
- One answer writer (a small, cheap model). Stronger answer writers raise every row; the comparison is between rows.
- About 6-7% of LoCoMo gold answers are wrong or ambiguous (independent audits), equally for every row.
- Not comparable with vendors' published LoCoMo numbers (different answer writers, graders and prompts; most drop the
  trick questions).

## Reproduce

```
python eval/bench/locomo_bench.py eval/results/bench_locomo/test_all --split test    # GEMINI_API_KEY, OPENAI_API_KEY
python eval/bench/second_grader.py eval/results/bench_locomo/test_all --conversation conv-47 --n 100   # GROQ keys
```
Every question, answer and verdict is in `test_all/rows.jsonl`; totals in `test_all/summary.json`.
