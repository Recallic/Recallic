"""
The public Recallic demo on the Oracle Cloud VM: the same API as deploy/modal/demo.py (which it replaces), served by
uvicorn under systemd (deploy/oracle/recallic-demo.service) and reached only through a Cloudflare Tunnel from the
gate Worker at demo-api.recallic.com (deploy/cloudflare/demo-gate).

Safe to leave public:
* No API keys exist on the server. Requests without the gate secret (GATE_SECRET, shared with the Worker) are refused.
* Each browser session gets its own user id, so visitors never see each other's memories.
* Limits per session (messages, length), per visitor (requests per minute) and for everyone per day.
* Memories live under RECALLIC_STORAGE_ROOT, a systemd RuntimeDirectory: deleted whenever the service stops, and the
  service restarts every night (recallic-demo-reset.timer), so nothing outlives a day.
"""
import os
import sys

APP_DIR = os.environ.get("RECALLIC_APP_DIR", "/opt/recallic-demo/app")
sys.path.insert(0, APP_DIR)
os.chdir(APP_DIR)

MAX_MESSAGES = 5           # per visitor: per session AND per IP, per 24 hours
MAX_CHARS = 400            # per message or question
PER_MINUTE = 20            # requests per visitor (IP) per minute
DAILY_REQUESTS = 3000      # all visitors together per UTC day, so nobody can run up the compute bill
DAY_ZERO = 1_767_225_600   # 2026-01-01 UTC: demo messages are dated one day apart from here

from backend import settings  # noqa: E402
settings.reload()
from backend.api.deps import get_memory_manager  # noqa: E402

mm = get_memory_manager()
mm.store("demo-warmup", "Warm-up message.", agent_id="demo")
mm.retrieve("demo-warmup", "warm up?", agent_id="demo")  # loads every model before the first visitor

ALLOWED_ORIGINS: list = []   # browsers never call this directly: only the Cloudflare Worker does (server to server)


def build():
    import collections
    import re
    import threading
    import time

    from fastapi import FastAPI, HTTPException, Request
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel, Field

    api = FastAPI(title="Recallic demo", docs_url=None, redoc_url=None, openapi_url=None)
    api.add_middleware(CORSMiddleware, allow_origins=ALLOWED_ORIGINS, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])
    hits = collections.defaultdict(collections.deque)
    counts = collections.Counter()
    ip_stores = collections.defaultdict(collections.deque)
    daily = {"day": "", "n": 0}
    lock = threading.Lock()

    import hmac
    gate = os.environ["GATE_SECRET"]

    def gated(request: Request):
        # only the Cloudflare Worker at demo-api.recallic.com knows the secret: everything else is refused,
        # including wake-up pings
        if not hmac.compare_digest(request.headers.get("x-demo-gate") or "", gate):
            raise HTTPException(403, "Use the demo at https://www.recallic.com/demo")

    def client_ip(request: Request) -> str:
        return request.headers.get("x-demo-client") or "?"  # the visitor's IP, as the Worker saw it

    def limit(request: Request):
        ip = client_ip(request)
        now = time.time()
        with lock:
            today = time.strftime("%Y-%m-%d", time.gmtime(now))
            if daily["day"] != today:
                daily.update(day=today, n=0)
            if daily["n"] >= DAILY_REQUESTS:
                raise HTTPException(429, "The demo has had a busy day. Please come back tomorrow.")
            daily["n"] += 1
            q = hits[ip]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= PER_MINUTE:
                raise HTTPException(429, "Too many requests from you in a minute; try again shortly.")
            q.append(now)

    def user(session: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9_-]{8,64}", session):
            raise HTTPException(422, "bad session id")
        return f"demo-{session}"

    class Store(BaseModel):
        session: str = Field(max_length=64)
        content: str = Field(min_length=1, max_length=MAX_CHARS)

    class Recall(BaseModel):
        session: str = Field(max_length=64)
        query: str = Field(min_length=1, max_length=MAX_CHARS)

    @api.get("/health")
    def health(request: Request):
        gated(request)
        return {"status": "ok"}

    @api.post("/store")
    def store(body: Store, request: Request):
        gated(request)
        limit(request)
        uid = user(body.session)
        ip = client_ip(request)
        now = time.time()
        with lock:
            q = ip_stores[ip]
            while q and now - q[0] > 86400:
                q.popleft()
            if counts[uid] >= MAX_MESSAGES or len(q) >= MAX_MESSAGES:
                raise HTTPException(429, f"The demo keeps {MAX_MESSAGES} messages per visitor. Ask about them, "
                                         "or come back tomorrow for a fresh start.")
            counts[uid] += 1
            q.append(now)
            day = counts[uid]
        # each message counts as one day after the previous one (a week of texting), so "the newest fact wins"
        # works as it does in real use, where messages arrive days apart rather than within one second
        ts = DAY_ZERO + day * 86400
        out = mm.store(uid, body.content, agent_id="demo", timestamp=ts)
        return {"status": out["status"], "memory_id": out["memory_id"], "ms": out.get("total_ms")}

    @api.post("/recall")
    def recall(body: Recall, request: Request):
        gated(request)
        limit(request)
        out = mm.retrieve(user(body.session), body.query, agent_id="demo", limit=3)
        best = out.get("answer") or {}
        first = (out.get("memories") or [{}])[0]
        # show the answer the receipt states: the first memory's (an update is ranked first). The top-level
        # `answer` can still hold an older, higher-confidence answer; see the note in the project memory.
        shown = first.get("answer") or best.get("later_answer") or best.get("text")
        return {
            "status": out.get("status"),
            "answer": shown,
            "replaced": best.get("text") if best.get("text") and best.get("text") != shown else None,
            "memories": [{"content": m.get("content"), "answer": m.get("answer")} for m in (out.get("memories") or [])[:3]],
            "reason": (out.get("receipt") or {}).get("reason"),
            "latency_ms": out.get("latency_ms"),
        }

    return api


api = build()
