"""
Multi-agent readiness suite: what a team evaluating Recallic for several agents and users would check first.
Runs the real server (FastAPI app + the C++ vector engine + the default embedder and answer check) on fresh storage;
no LLM anywhere.

    .venv/bin/python eval/readiness/run_readiness.py [--scale N] [--json OUT]

Checks (each passes or fails, with details):
  cross_agent_shared    an agent's shared memory is found by another agent of the same user
  private_isolation     an agent's private memory is not found by another agent; its own recall finds it
  cross_user_isolation  one user's key never sees another user's memories, nor may it name another user_id;
                        a service key (the app's backend) may act for a user
  auth                  no key -> 401, unknown key -> 403
  knowledge_update      a decision restated with a new value: recall answers the new one, the old is not served
  decision_why          "why did we pick X": the memory with the reason is served
  concurrent_writes     8 agents storing at once: every write lands, none duplicated, each findable
  deletion              a deleted memory is never served again and is listed in /memory/deletions;
                        erasing a user removes every memory of that user and nobody else's
  scale                 N memories (default 100,000) in one user's store: store throughput, recall latency
                        p50/p95, and planted facts still found
"""
import argparse
import json
import os
import pathlib
import random
import secrets
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_engine():
    import requests
    binary = os.environ.get("RECALLIC_ENGINE_BIN", str(ROOT / "backend/infra_cpp/build/memory_service"))
    key, port = secrets.token_hex(16), _free_port()
    env = dict(os.environ, RECALLIC_INTERNAL_KEY=key, RECALLIC_ENGINE_PORT=str(port), RECALLIC_ENGINE_HOST="127.0.0.1")
    proc = subprocess.Popen([binary], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    for _ in range(200):
        try:
            if requests.get(f"{url}/health", timeout=0.5).status_code == 200:
                return proc, url, key
        except requests.RequestException:
            time.sleep(0.05)
    raise RuntimeError("engine did not start")


class Suite:
    def __init__(self, client, keys):
        self.c, self.k, self.results = client, keys, {}

    def h(self, who):
        return {"X-API-Key": self.k[who]}

    def store(self, who, content, agent="default_agent", memory_type="private", user_id=None, timestamp=None):
        body = {"content": content, "agent_id": agent, "memory_type": memory_type}
        if user_id:
            body["user_id"] = user_id
        if timestamp:
            body["timestamp"] = timestamp
        for _ in range(50):
            r = self.c.post("/memory/store", json=body, headers=self.h(who))
            if r.status_code != 429:
                return r
            time.sleep(0.05)
        return r

    def recall(self, who, query, agent="default_agent", user_id=None, limit=10):
        body = {"query": query, "agent_id": agent, "limit": limit, "keep_on_decline": True}
        if user_id:
            body["user_id"] = user_id
        for _ in range(50):
            r = self.c.post("/memory/recall", json=body, headers=self.h(who))
            if r.status_code != 429:
                return r
            time.sleep(0.05)
        return r

    def texts(self, r):
        return [m["content"] for m in (r.json().get("data") or {}).get("memories", [])] if r.status_code == 200 else []

    def answer(self, r):
        d = (r.json().get("data") or {}) if r.status_code == 200 else {}
        return ((d.get("answer") or {}).get("text") or "") if d.get("status") == "CONSISTENT" else ""

    def check(self, name, passed, **details):
        self.results[name] = {"passed": bool(passed), **details}
        print(f"{'PASS' if passed else 'FAIL'}  {name}  {json.dumps(details, default=str)[:300]}", flush=True)

    # ----------------------------------------------------------------------------------------------------------
    def cross_agent_shared(self):
        fact = "The team chose PostgreSQL for the orders service."
        self.store("alice", fact, agent="planner", memory_type="shared")
        r = self.recall("alice", "Which database did the team choose for the orders service?", agent="coder")
        self.check("cross_agent_shared", fact in self.texts(r), answer=self.answer(r))

    def private_isolation(self):
        note = "Planner scratch note: the staging deploy password rotates every Friday."
        self.store("alice", note, agent="planner", memory_type="private")
        other = self.texts(self.recall("alice", "When does the staging deploy password rotate?", agent="coder"))
        own = self.texts(self.recall("alice", "When does the staging deploy password rotate?", agent="planner"))
        self.check("private_isolation", note not in other and note in own,
                   other_agent_sees_it=note in other, own_agent_finds_it=note in own)

    def cross_user_isolation(self):
        secret = "Alice's salary review is on 3 March with Priya."
        self.store("alice", secret, memory_type="shared")
        bob_sees = secret in self.texts(self.recall("bob", "When is the salary review with Priya?"))
        bob_names_alice = self.recall("bob", "When is the salary review with Priya?", user_id="alice").status_code
        service_for_alice = secret in self.texts(self.recall("service", "When is the salary review with Priya?",
                                                             user_id="alice"))
        bob_writes_as_alice = self.store("bob", "planted by bob", user_id="alice").status_code
        self.check("cross_user_isolation", not bob_sees and bob_names_alice == 403 and service_for_alice
                   and bob_writes_as_alice == 403,
                   bob_sees_alice=bob_sees, bob_recall_as_alice_status=bob_names_alice,
                   bob_store_as_alice_status=bob_writes_as_alice, service_key_acts_for_alice=service_for_alice)

    def auth(self):
        none = self.c.post("/memory/recall", json={"query": "anything"}).status_code
        bad = self.c.post("/memory/recall", json={"query": "anything"}, headers={"X-API-Key": "rx_" + "0" * 40}).status_code
        self.check("auth", none == 401 and bad == 403, no_key=none, unknown_key=bad)

    def knowledge_update(self):
        t = time.time() - 30 * 86400
        self.store("carol", "The orders service database is PostgreSQL.", memory_type="shared", timestamp=t)
        self.store("carol", "The orders service database is MySQL.", memory_type="shared", timestamp=t + 20 * 86400)
        r = self.recall("carol", "Which database does the orders service use?")
        texts = self.texts(r)
        self.check("knowledge_update", "mysql" in self.answer(r).lower()
                   and "The orders service database is PostgreSQL." not in texts,
                   answer=self.answer(r), old_value_served="The orders service database is PostgreSQL." in texts)

    def decision_why(self):
        self.store("dave", "We picked PostgreSQL for the billing service.", memory_type="shared")
        reason = "PostgreSQL won for billing because it supports row-level locking and the team already runs it."
        self.store("dave", reason, memory_type="shared")
        for filler in ["Standup moved to 10am.", "The design review is on Thursday.", "Raj is on leave next week."]:
            self.store("dave", filler, memory_type="shared")
        texts = self.texts(self.recall("dave", "Why did we pick PostgreSQL for billing?", limit=5))
        self.check("decision_why", reason in texts[:3], reason_rank=(texts.index(reason) + 1) if reason in texts else None)

    def concurrent_writes(self, agents=8, per_agent=50):
        errors, codes = [], {}
        lock = threading.Lock()

        def worker(a):
            for j in range(per_agent):
                try:
                    r = self.store("erin", f"Agent {a} logged ticket T{a:02d}{j:03d} as resolved.", agent=f"agent{a}",
                                   memory_type="shared")
                    with lock:
                        codes[r.status_code] = codes.get(r.status_code, 0) + 1
                except Exception as e:  # pragma: no cover
                    errors.append(repr(e))
        threads = [threading.Thread(target=worker, args=(a,)) for a in range(agents)]
        t0 = time.time()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        secs = time.time() - t0
        exported = self.c.get("/memory/export", headers=self.h("erin")).json().get("data") or {}
        items = exported.get("memories") if isinstance(exported, dict) else exported
        contents = [m.get("content") for m in (items or [])]
        expected = agents * per_agent
        sample = random.Random(7).sample(range(expected), 20)
        found = 0
        for k in sample:
            a, j = divmod(k, per_agent)
            if f"Agent {a} logged ticket T{a:02d}{j:03d} as resolved." in self.texts(
                    self.recall("erin", f"ticket T{a:02d}{j:03d}", agent="reviewer")):
                found += 1
        self.check("concurrent_writes", not errors and len(contents) == expected and len(set(contents)) == expected
                   and found == len(sample), writes=expected, stored=len(contents), distinct=len(set(contents)),
                   errors=len(errors), status_codes=codes, seconds=round(secs, 1), sampled_found=f"{found}/{len(sample)}")

    def deletion(self):
        mid = self.store("frank", "Frank's passport number is P7654321.").json()["data"]["memory_id"]
        self.store("frank", "Frank prefers aisle seats.")
        self.store("grace", "Grace prefers window seats.")
        d = self.c.delete(f"/memory/{mid}", headers=self.h("frank")).status_code
        gone = "Frank's passport number is P7654321." not in self.texts(self.recall("frank", "What is Frank's passport number?"))
        listed = self.c.get("/memory/deletions", headers=self.h("frank")).status_code == 200
        wiped = self.c.post("/internal/clear", json={"user_id": "frank"}, headers=self.h("admin"))
        frank_left = self.texts(self.recall("frank", "What seats does Frank prefer?"))
        grace_left = self.texts(self.recall("grace", "What seats does Grace prefer?"))
        self.check("deletion", d == 200 and gone and listed and wiped.status_code == 200 and not frank_left
                   and "Grace prefers window seats." in grace_left,
                   delete_status=d, deleted_not_served=gone, deletions_listed=listed,
                   erase_user_status=wiped.status_code, frank_memories_after_erase=len(frank_left),
                   other_user_untouched="Grace prefers window seats." in grace_left)

    def scale(self, n):
        rnd = random.Random(11)
        people = ["Anna", "Raj", "Priya", "Tom", "Lena", "Omar", "Mei", "Carlos", "Sara", "Ivan", "Zoe", "Kofi"]
        things = ["deploy", "invoice", "design review", "sprint plan", "incident", "budget", "roadmap", "API change",
                  "customer call", "migration", "release note", "test run", "hiring loop", "security audit"]
        verbs = ["updated", "reviewed", "closed", "opened", "moved", "commented on", "approved", "blocked", "shipped"]
        planted = {f"The {w} vault code is {rnd.randint(100000, 999999)}.": w
                   for w in ["Neptune", "Orion", "Kestrel", "Juniper", "Basalt", "Marigold", "Quartz", "Sable",
                             "Tundra", "Willow"]}
        base = time.time() - 400 * 86400
        msgs = [f"{rnd.choice(people)} {rnd.choice(verbs)} the {rnd.choice(things)} #{i} for project "
                f"{rnd.choice(['Atlas', 'Beacon', 'Comet', 'Delta', 'Ember', 'Falcon'])}." for i in range(n)]
        at = {rnd.randrange(n): p for p in planted}
        t0, batch = time.time(), 100  # api.max_batch_items
        for s in range(0, n, batch):
            items = []
            for i in range(s, min(n, s + batch)):
                items.append({"content": at.get(i, msgs[i]), "timestamp": base + i * 300})
            for _ in range(50):
                r = self.c.post("/memory/store_batch", json={"items": items, "user_id": "scale"}, headers=self.h("service"))
                if r.status_code != 429:
                    break
                time.sleep(0.1)
            if r.status_code != 200:
                self.check("scale", False, error=r.text[:200], at=s)
                return
            if (s // batch) % 50 == 0:
                print(f"  scale: stored {s + len(items)} / {n} ({time.time() - t0:.0f} s)", flush=True)
        store_s = time.time() - t0
        lat, found = [], 0
        for p, w in planted.items():
            t = time.perf_counter()
            r = self.recall("service", f"What is the {w} vault code?", user_id="scale")
            lat.append((time.perf_counter() - t) * 1000)
            found += p in self.texts(r)
        for q in rnd.sample(msgs, 90):
            t = time.perf_counter()
            self.recall("service", "What happened with the " + q.split(" the ", 1)[1].split(" for ")[0] + "?", user_id="scale")
            lat.append((time.perf_counter() - t) * 1000)
        lat.sort()
        self.check("scale", found == len(planted), memories=n, store_seconds=round(store_s, 1),
                   stores_per_second=round(n / store_s, 1), recall_ms_p50=round(statistics.median(lat), 1),
                   recall_ms_p95=round(lat[int(0.95 * len(lat)) - 1], 1), planted_found=f"{found}/{len(planted)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=int, default=100000)
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    storage = tempfile.mkdtemp(prefix="recallic_readiness_")
    proc, url, key = start_engine()
    os.environ.update(RECALLIC_STORAGE_ROOT=storage, RECALLIC_ENGINE_URL=url, RECALLIC_INTERNAL_KEY=key)
    try:
        from backend import settings
        settings.reload()
        from backend.api import keys
        import backend.brain.models.model_router as mr

        def no_llm(self, *a, **k):
            raise AssertionError("an LLM was called")
        mr.ModelRouter.route = no_llm
        ks = {u: keys.create(u, role) for u, role in [("alice", "user"), ("bob", "user"), ("carol", "user"),
                                                     ("dave", "user"), ("erin", "user"), ("frank", "user"),
                                                     ("grace", "user")]}
        ks["service"] = keys.create("svc", "service")
        ks["admin"] = keys.create("admin", "admin")
        from fastapi.testclient import TestClient
        import server
        with TestClient(server.app) as client:
            s = Suite(client, ks)
            for name in ["auth", "cross_agent_shared", "private_isolation", "cross_user_isolation", "knowledge_update",
                         "decision_why", "concurrent_writes", "deletion"]:
                getattr(s, name)()
            if args.scale:
                s.scale(args.scale)
        out = {"date": time.strftime("%Y-%m-%d"), "llm_calls": 0, "checks": s.results,
               "passed": sum(v["passed"] for v in s.results.values()), "total": len(s.results)}
        print(f"\n{out['passed']} / {out['total']} passed")
        if args.json:
            pathlib.Path(args.json).parent.mkdir(parents=True, exist_ok=True)
            json.dump(out, open(args.json, "w"), indent=1)
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
