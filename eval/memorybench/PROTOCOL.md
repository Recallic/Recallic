# Recallic in MemoryBench (third-party harness)

[MemoryBench](https://github.com/supermemoryai/memorybench) (Supermemory, MIT) runs memory systems through one pipeline:
the same benchmark questions, the same answer prompt, the same judge and the same scoring for every provider. Running
Recallic inside it means the questions, prompts and grading are not ours.

## Setup (fixed 2026-12-06, before the full run)

- **Harness:** MemoryBench at commit `063b86bfb347336def3a084153f40bfea1e2dfd6`, unmodified except for registering one
  provider: `recallic_provider.ts` (copied to `src/providers/recallic/index.ts`) and the four registration edits in
  `harness_registration.diff` (provider list, provider name type, config, the `recallic` npm SDK). No change to
  benchmarks, prompts, judges or scoring.
- **Recallic:** a local server from this repository at commit `37a00b1b` (no local code changes), default `config.yaml` (as shipped). Each
  question's chat history is stored message by message with its session date and speaker; search returns the top 10
  (the benchmark's limit) as `{content, date, speaker}`.
- **Over-long messages:** Recallic's API stores at most 20,000 characters per message. 7 of LongMemEval-S's 246,750
  messages are longer (23,789 to 76,560 characters, 7 questions). The provider stores each of them as consecutive parts
  of at most 20,000 characters, split at a space, with the same date and speaker; no text is dropped. Added on
  2026-12-06 after the full run stopped at question `195a1a1b` with HTTP 422, before any of its results were scored.
- **Resume fix:** a run started without `-l` saves no target list, and on resume MemoryBench processes only the
  questions already started (`src/orchestrator/index.ts`, "Old checkpoint without stored limit"). The first resume
  therefore scored only those 32 (15 right; kept as `report.32-questions.json`). The checkpoint's `targetQuestionIds`
  was then set to all 500 question ids and the same run resumed; the 32 scored questions were not re-run.
- **Recall option:** `keep_on_decline=true`, as Recallic recommends for an AI caller (amendment 11 of
  `eval/mem0_comparison/PROTOCOL.md`): when Recallic's own answer check finds nothing, the memories still go to the
  answering model. No custom answer or judge prompt: MemoryBench's defaults.
- **Models:** gpt-4o-mini answers and judges (OpenAI's complimentary daily tokens; gpt-4o's daily allowance cannot
  cover a full run, and the harness cannot split one across days).
- **Benchmark:** LongMemEval-S (cleaned), all 500 questions, as MemoryBench loads it.

## Rules

- A 24-question sample (4 per question type, `-s 4`, run `recallic-lme-test`) was run only to check the provider works
  and to measure tokens: 15 of 24 right, 1,923 context tokens per question. Nothing in Recallic was changed after it.
- LongMemEval is a public test set: Recallic is not tuned on it. The full run is done once with the setup above and
  published whatever the result, with its report (`data/runs/<run>/report.json`).
- Reproduce: clone MemoryBench at the commit above, add the provider, start a Recallic server, set `RECALLIC_URL`,
  `RECALLIC_API_KEY` (a service key) and `OPENAI_API_KEY`, then

      bun run src/index.ts run -p recallic -b longmemeval -m gpt-4o-mini -j gpt-4o-mini -l 500 -r recallic-lme-full

  (`-l 500` makes the harness store the full question list, so a stopped run resumes all 500; see "Resume fix".)

## Result

Run `recallic-lme-full` finished 2026-12-06: 306 of 500 right (61.2%), Hit@10 87.4%. Report and breakdown in
[`eval/results/memorybench/longmemeval-s-2026-12-06/`](../results/memorybench/longmemeval-s-2026-12-06/README.md).
