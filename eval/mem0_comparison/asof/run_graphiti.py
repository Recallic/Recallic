"""
Zep's open-source engine (Graphiti) side of PROTOCOL.md amendment 9. Graphiti environment (graphiti-core 0.32.1),
Neo4j 5.26 on bolt://localhost:17687.

    python eval/mem0_comparison/asof/run_graphiti.py OUT_DIR LEDGER [--limit N]

Each scenario is its own group; each message one add_episode(message, "User: <message>", reference_time=<date>).
Writes OUT_DIR/graphiti.json (resumable per scenario). --limit stores only the first N scenarios (cost calibration).
"""
import argparse
import asyncio
import json
import pathlib
import sys
import time
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
import budget  # noqa: E402

import os
SETS = [ROOT / p for p in os.environ.get("ASOF_SETS", "eval/data/fresh/as_of/scenarios.jsonl,"
                                         "eval/data/fresh/as_of/scenarios2.jsonl").split(",")]


def day(d):
    return f"{d:%Y-%m-%d}" if d else None


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir"); ap.add_argument("ledger"); ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    ledger = budget.install(args.ledger)
    from graphiti_core import Graphiti
    from graphiti_core.cross_encoder.openai_reranker_client import OpenAIRerankerClient
    from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
    from graphiti_core.llm_client.config import LLMConfig
    from graphiti_core.llm_client.openai_client import OpenAIClient
    from graphiti_core.nodes import EpisodeType
    g = Graphiti("bolt://localhost:17687", "neo4j", "recallic-test-pw",
                 llm_client=OpenAIClient(config=LLMConfig(model="gpt-4o-mini", small_model="gpt-4o-mini")),
                 embedder=OpenAIEmbedder(OpenAIEmbedderConfig(embedding_model="text-embedding-3-small")),
                 cross_encoder=OpenAIRerankerClient(config=LLMConfig(model="gpt-4o-mini")))
    await g.build_indices_and_constraints()
    out_dir = pathlib.Path(args.out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "graphiti.json"
    out = json.load(open(path)) if path.exists() else {}
    scenarios = [(f"s{si}-{i}", json.loads(line)) for si, p in enumerate(SETS) for i, line in enumerate(open(p))]
    if args.limit:
        scenarios = scenarios[:args.limit]
    sem, lock = asyncio.Semaphore(args.workers), asyncio.Lock()

    async def run(user, s):
        if f"{user}|0" in out:
            return
        async with sem:
            gid = user.replace("|", "_")
            store_ms, errors = [], 0
            for k, msg in enumerate(s["messages"]):
                when = datetime.strptime(msg["date"], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
                t0 = time.perf_counter()
                try:
                    await g.add_episode(name=f"{gid}-m{k}", episode_body=f"User: {msg['text']}",
                                        source_description="chat with the user", reference_time=when,
                                        source=EpisodeType.message, group_id=gid)
                except budget.BudgetExceeded:
                    raise
                except Exception as e:
                    if "budget stop" in str(e):
                        raise
                    errors += 1; print(f"add error {user}: {type(e).__name__}: {str(e)[:150]}", flush=True)
                store_ms.append(round((time.perf_counter() - t0) * 1000, 1))
            rows = {}
            for qi, q in enumerate(s["questions"]):
                t0 = time.perf_counter()
                edges = await g.search(q["q"], group_ids=[gid], num_results=10)
                rows[f"{user}|{qi}"] = {
                    "memories": [f"{e.fact} (valid from {day(e.valid_at) or 'unknown'} to {day(e.invalid_at) or 'present'})"
                                 for e in edges][:10],
                    "ms": round((time.perf_counter() - t0) * 1000, 1),
                    "store_ms": store_ms if qi == 0 else None, "store_errors": errors}
            async with lock:
                out.update(rows)
                json.dump(out, open(path, "w"), indent=1)
                print(f"{user}: done, spent ${ledger.spent():.3f}", flush=True)

    await asyncio.gather(*(run(u, s) for u, s in scenarios))
    await g.close()
    print(f"graphiti: {len(out)} questions, spent ${ledger.spent():.3f}")


if __name__ == "__main__":
    asyncio.run(main())
