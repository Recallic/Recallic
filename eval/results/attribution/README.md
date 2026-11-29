# Attribution: clauses whose subject is a lowercase name (2026-11-29, development data)

Unseen batches gemini_upd4-5 showed wrong answers that use another person's value for a question about the user:
"manyata" (neha's office), "9pm" (vikram's workout), "backup secondary" (aditya's on-call), "garmin forerunner"
(sameer's watch), "realme narzo" (shubho's phone). The other-people filter (`without_other_people`,
recall.answer_check.other_people) dropped clauses whose subject is a relation word ("my sister ...") or someone
telling the user something, but not a clause whose subject is a bare name: texting names are lowercase.

Rule (`recall.answer_check.other_people.named_subjects`): for a first-person question, a clause that starts with a
word followed by a third-person verb ("works", "is", "got", "wears", ...) is someone else's when that word is not a
single whole-word token of the reader's vocabulary (common words like "office" or "trainer" are; names like "neha"
or "vikram" are not), the clause does not mention the user (I / my / our) and the question does not use the word.

All five update batches (150 scenarios, all looked at before) and the usual sets, rule off vs on:

| | updates c / w / d / other | Gemini hit@1 / answer / false declines / traps | LoCoMo dev traps declined / real wrongly declined / F1 |
|---|---|---|---|
| balanced, off | 94 / 12 / 25 / 19 | 0.840 / 0.800 / 0.120 / 0.933 | 0.325 / 0.079 / 0.3758 |
| balanced, **on** | 95 / **9** / 26 / 20 | identical | identical |
| cautious, off | 104 / 14 / 23 / 9 | 0.853 / 0.813 / 0.133 / 0.967 | 0.612 / 0.222 / 0.3725 |
| cautious, **on** | **109 / 8** / 24 / 9 | identical | identical |

Every changed scenario is an "unrelated" one moving away from another person's value: balanced 3 (manyata ->
declined, 9pm -> 7am, backup secondary -> "engineer"), cautious 6 (also hyundai i20 -> silver wagon r, realme narzo
-> redmi 12 5g, garmin -> apple watch, backup secondary -> primary on-call engineer). Nothing changed for the worse;
Gemini retrieval and LoCoMo dev are identical (their questions are mostly third-person or capitalised).

Caveat: designed on gemini_upd4-5 failures; confirmation needs gemini_upd6. Names that are common words in the
vocabulary ("mummy", "ma", popular names) are not caught; brand names that are not ("zepto") can be taken for a
person when they are a clause's subject.

## Confirmation on the unseen batch gemini_upd6 (scored once, 2026-11-29)

eval/results/update_set_fresh/upd6/ (30 scenarios, Chennai shop owner):

| | correct | wrong | declined | other | "unrelated" group c / w |
|---|---|---|---|---|---|
| balanced, rule off | 15 | 8 | 5 | 2 | 5 / 3 |
| **balanced, rule on** | **17** | **6** | 5 | 2 | **7 / 1** |
| cautious, rule off | 17 | 10 | 2 | 1 | 6 / 3 |
| **cautious, rule on** | **19** | **8** | 2 | 1 | **8 / 1** |

Confirmed: in both modes the rule turns two wrong answers into right ones ("apple iphone 14", karthik's, ->
"samsung galaxy m34"; "gokulam chits", meenakshi's, -> "post office recurring deposit") and changes nothing else.
The remaining "unrelated" error ("10th january" for "When is my birthday?", from "archana for meenakshi birthday on
10th january") has the name as a possessive without 's, not as the subject. Most remaining wrong answers on this
batch are outdated values in "update" scenarios (5 of 6 in balanced: "murugan textiles", "glyciphage", "marina
beach", "leo coffee", "hdfc bank"), the target of the update classifier (roadmap step 6).
