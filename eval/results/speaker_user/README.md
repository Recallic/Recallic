# Messages stored with speaker "User" (2026-11-29, development data)

Every integration (Google ADK, Haystack, LlamaIndex, Vercel AI SDK, LangChain) stores its user's messages with
metadata `{"speaker": "User"}`. Recall rewrote a speaker's "I" to the speaker's name before the reader read it,
which is right for named speakers ("Caroline: I moved..." -> "Caroline moved..."), but turned the app user's
"I moved to Pune" into "User moved to Pune". Their first-person questions then lost to it: "Which city do I live in
now?" was declined. Found while testing the LangChain adapter with a real agent; the evals had never stored a
speaker, so they did not see it.

Fix: `reader_speaker()` in recall_engine.py treats "User", "Human" and "Me" as the person asking and leaves their
"I" as it is (for the reader, the answer verifier and implicit inference). Named speakers and "Assistant" are
rewritten as before.

Update scenarios gemini_upd1-3 (90; all looked at before), `eval/updates_eval.py --speaker User`:

| | correct | wrong | declined | other |
|---|---|---|---|---|
| speaker "User", before the fix (before_*.json) | 55 | 7 | 18 | 10 |
| speaker "User", after the fix (after_*.json) | 57 | 5 | 16 | 12 |
| no speaker, after the fix (after_nospeaker_*.json) | 57 | 5 | 16 | 12 |

With the fix, messages from the integrations score the same as messages stored without a speaker (the no-speaker
result is also unchanged from before the fix, 57 / 5 / 16). LoCoMo is not affected: its speakers are names.

## Effect on LongMemEval_S (held out, not used for the decision; measured 2026-11-29 evening)

LongMemEval stores every turn with `{"speaker": "User"|"Assistant"}`, so the fix applies there. Default mode, same
stored memories, original reader (eval/results/longmemeval_s_bge-small-en-v1.5.json vs the 2026-11-24 publish):
unanswerable questions declined 17 -> 13 of 30, answerable questions wrongly declined 78 -> 47 of 470. The fix
answers 31 more real questions and 4 more unanswerable ones there (LoCoMo, whose speakers are names, unchanged).
