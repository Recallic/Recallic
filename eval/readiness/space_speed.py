"""
Speed of recall across several spaces (memory partitions), the Recallic Spaces milestone 1 check:
"recall over 5 granted spaces stays under 2x the time of one space at 100,000 memories".

Runs the real engine and embedder, no LLM. The same 100,000 messages are stored twice:
  A  one partition with all 100,000                    (baseline)
  B  five partitions of 20,000, recalled together      (Recallic Spaces: a key granted five spaces)
  C  one 20,000 partition alone                        (reference)
10 planted facts (two per partition in B) must be found in A and B.

    .venv/bin/python eval/readiness/space_speed.py [--n 100000] [--json OUT]
"""
import argparse
import json
import os
import pathlib
import random
import secrets
import statistics
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval" / "readiness"))
from run_readiness import start_engine  # noqa: E402


def messages(n, rnd):
    people = ["Anna", "Raj", "Priya", "Tom", "Lena", "Omar", "Mei", "Carlos", "Sara", "Ivan", "Zoe", "Kofi"]
    things = ["deploy", "invoice", "design review", "sprint plan", "incident", "budget", "roadmap", "API change",
              "customer call", "migration", "release note", "test run", "hiring loop", "security audit"]
    verbs = ["updated", "reviewed", "closed", "opened", "moved", "commented on", "approved", "blocked", "shipped"]
    return [f"{rnd.choice(people)} {rnd.choice(verbs)} the {rnd.choice(things)} #{i} for project "
            f"{rnd.choice(['Atlas', 'Beacon', 'Comet', 'Delta', 'Ember', 'Falcon'])}." for i in range(n)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100000)
    ap.add_argument("--spaces", type=int, default=5)
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    storage = tempfile.mkdtemp(prefix="recallic_space_speed_")
    proc, url, key = start_engine()
    os.environ.update(RECALLIC_STORAGE_ROOT=storage, RECALLIC_ENGINE_URL=url, RECALLIC_INTERNAL_KEY=key)
    try:
        from backend import settings
        settings.reload()
        import backend.brain.models.model_router as mr

        def no_llm(self, *a, **k):
            raise AssertionError("an LLM was called")
        mr.ModelRouter.route = no_llm
        from backend.api.deps import get_memory_manager
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            mm = get_memory_manager()
        rnd = random.Random(11)
        n, k = args.n, args.spaces
        per = n // k
        msgs = messages(n, rnd)
        words = ["Neptune", "Orion", "Kestrel", "Juniper", "Basalt", "Marigold", "Quartz", "Sable", "Tundra", "Willow"]
        planted = {}
        for j, w in enumerate(words):  # two per space in layout B
            i = (j % k) * per + rnd.randrange(per)
            msgs[i] = f"The {w} vault code is {rnd.randint(100000, 999999)}."
            planted[w] = msgs[i]
        base = time.time() - 400 * 86400

        def store(part, items):
            t0 = time.time()
            for s in range(0, len(items), 100):
                with contextlib.redirect_stdout(io.StringIO()):
                    mm.store_many(part, [{"content": c, "timestamp": base + (s + x) * 300}
                                         for x, c in enumerate(items[s:s + 100])])
            return time.time() - t0

        t_a = store("all", msgs)
        print(f"A: stored {n} in one partition in {t_a:.0f} s", flush=True)
        parts = [f"space{i}" for i in range(k)]
        t_b = sum(store(parts[i], msgs[i * per:(i + 1) * per]) for i in range(k))
        print(f"B: stored {n} in {k} partitions in {t_b:.0f} s", flush=True)

        queries = [(w, f"What is the {w} vault code?") for w in words]
        queries += [(None, "What happened with the " + m.split(" the ", 1)[1].split(" for ")[0] + "?")
                    for m in rnd.sample([m for m in msgs if "vault" not in m], 90)]

        def run(label, user_id, partitions=None):
            lat, found = [], 0
            for w, q in queries:
                t = time.perf_counter()
                with contextlib.redirect_stdout(io.StringIO()):
                    out = mm.retrieve(user_id, q, limit=10, keep_on_decline=True, partitions=partitions)
                lat.append((time.perf_counter() - t) * 1000)
                if w and planted[w] in [m["content"] for m in out["memories"]]:
                    found += 1
            lat.sort()
            res = {"recall_ms_p50": round(statistics.median(lat), 1), "recall_ms_p95": round(lat[int(0.95 * len(lat)) - 1], 1),
                   "planted_found": f"{found}/{len(words)}"}
            print(label, res, flush=True)
            return res

        run("warm-up", "all")  # loads models; not reported
        a = run("A one partition, 100k", "all")
        b = run(f"B {k} partitions together", parts[0], parts)
        c = run("C one 20k partition (only its 2 planted facts can be found)", parts[0])
        ratio = round(b["recall_ms_p50"] / a["recall_ms_p50"], 2)
        out = {"date": time.strftime("%Y-%m-%d"), "memories": n, "spaces": k, "llm_calls": 0,
               "store_seconds": {"one_partition": round(t_a, 1), "five_partitions": round(t_b, 1)},
               "one_partition_100k": a, "five_partitions_together": b, "one_partition_20k": c,
               "ratio_p50_b_over_a": ratio, "passed": ratio < 2.0 and b["planted_found"] == f"{len(words)}/{len(words)}"}
        print(json.dumps(out, indent=1))
        if args.json:
            pathlib.Path(args.json).parent.mkdir(parents=True, exist_ok=True)
            json.dump(out, open(args.json, "w"), indent=1)
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
