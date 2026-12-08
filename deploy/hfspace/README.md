---
title: Recallic, agent memory without an LLM
emoji: 🧠
colorFrom: indigo
colorTo: gray
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
license: other
short_description: Dated facts that change, no LLM, says "I don't know"
---

# Recallic: agent memory without an LLM

Tell it dated facts, ask about now or the past, and watch it say "I don't know" when nothing it was told answers
the question. Storing and answering run on this free CPU with small local models; no LLM and no API key are used.

- How it compares with Mem0 and Zep on facts that change: [the full test](https://dev.to/ayishikd/agent-memory-without-an-llm-testing-it-against-mem0-and-zep-on-facts-that-change-4l4j)
- Run it yourself: `pip install "recallic[local]"`
- [recallic.com](https://www.recallic.com)

The Recallic engine is source-available under the Functional Source License (FSL); the SDKs are Apache 2.0.
