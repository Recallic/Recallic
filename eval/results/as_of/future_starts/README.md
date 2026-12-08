# Start dates said relative to the message (9 Dec 2026)

From a reader's comment on the dev.to article: a change said before it takes effect ("I'm joining Freshworks on March
3", said in January) counted from the day it was said, so "Where was I working in February?" got the new job.

Config (`recall.as_of`, both OFF by default):
- `future_starts`: a future cue and a date after the message ("joining them on March 3", "moving to Hyderabad next
  month", "porting to Airtel in two weeks", "from next Monday I'll be reporting to Tomasz") make the memory count from
  that date. Cancelled or undecided plans ("was supposed to join ... withdrew the offer", "might move") do not. A
  question about now asked before the start ("Where do I work?") is answered as of now, so the earlier value holds.
  A subject-less plan ("Moving to Hyderabad next month") counts as about the user in as-of answers.
- `relative_starts`: a change verb followed by a relative date in the same sentence ("joined Zomato last week",
  "moved to Bengaluru last month", "picked up my new Creta yesterday") counts from then.

Code: `backend/brain/features/as_of.py` (`future_start`, `relative_start`, `pending_now`, `plans_a_change`),
`recall_engine.py`. Recallic alone, no LLM.

## Development (`off/`, `on/`)

| Data | OFF (correct / wrong / declined / other) | ON |
|---|---|---|
| New dev set `eval/data/dev/as_of/scenarios_future.jsonl`, 29 q (written by me, used for tuning) | 16 / 10 / 1 / 2 | 22 / 3 / 2 / 2 |
| As-of dev + fresh sets 1-7, 611 q (all development data now) | 396 / 58 / 99 / 17 | identical (0 questions changed) |
| Update scenarios + Gemini upd1-8, 9 sets | 178 / 26 / 50 / 25 | identical (0 changed) |
| LoCoMo dev, 999 q | recall@10 0.785, 33/760 wrongly declined, 69/237 traps declined | identical |

LoCoMo median recall latency 466 -> 561 ms with ON (not yet separated from machine load; to check).
Remaining dev wrong answers are reader misses, not dates ("reporting to Tomasz" not read as a manager; "studying"
answered with the employer; "joined Zomato" answered "Gurugram").

## Held-out set 8 (pre-registered before scoring)

`eval/data/fresh/as_of/scenarios8.jsonl`, written by a separate agent from a task-only brief (no code, rules or dev
data seen). Scored ONCE, OFF vs ON, Recallic alone. Decision rule, fixed before the run:
- ON by default only if it adds correct answers AND adds no wrong answers on set 8 (wrong answers cost more than
  declines). Each switch is judged on its own groups (future_start, gap_now, cancelled for future_starts;
  relative_back, control for relative_starts) and on the whole set.
- Otherwise it stays OFF, and the result is reported as it is, including a loss.
- After this run set 8 is development data.
