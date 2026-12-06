# Past-time questions answered with no answer (2026-12-06)

Found while dogfooding: "Where did I work in 2024?" with "I worked at Infosys for three years." (said in 2025) stored
returned status CONSISTENT with no top-level answer. Two causes: an update hid the value it replaced even for times
before the update was said ("gave up on japanese, switching to korean", 2023, hid "started learning japanese", 2020, for
2021); and when every answer the reader found was said after the time asked about, nothing was left but the status
still said answered. Protocol: amendment 14 of eval/mem0_comparison/PROTOCOL.md. Recallic alone, no LLM; before =
commit ac6caf66.

| Data | before (correct / wrong / declined / other) | after, as shipped (durations off) |
|---|---|---|
| As-of dev + fresh sets 1-6, 527 questions (`dev/`, `durations_off/`) | 369 / 55 / 87 / 16 | 376 / 55 / 79 / 17 |
| LoCoMo dev, 999 questions (`dev/locomo_dev_after.json`) | recall@10 0.784, 33 / 760 wrongly declined, 69 / 237 traps declined | identical |
| Fresh set 7, 84 questions, run once (`set7_before`, `set7_after`) | 51 / 7 / 26 | all three changes 58 / 8 / 18; shipped, durations off (measured after) 55 / 7 / 22 |

The duration rule (`recall.as_of.durations`) added 3 correct and 1 wrong answer on set 7 and ships off, as the
pre-registered rule says. With it off the dogfooding case declines with a reason ("the memories that answer the
question were said after the time it asks about") instead of answering with no answer.
