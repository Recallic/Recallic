"""
Public memory API. Every endpoint is authenticated; `user_id` in a request is
honoured only for service/admin keys (see backend/api/middleware/auth.py).

Handlers are plain `def` so FastAPI runs them in its thread pool — the
blocking SQLite / engine work never stalls the event loop.
"""
import json
import time
from typing import Annotated, List, Literal, Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AfterValidator, BaseModel, Field

from backend import access, audit, settings
from backend.api.deps import get_memory_manager
from backend.api.middleware.auth import (ID_PATTERN, acting_user, check_id, one_import_at_a_time, rate_limit_reads,
                                         rate_limit_writes, verify_api_key)
from backend.utils.internal_client import engine_get, EngineError

router = APIRouter(prefix="/memory", tags=["Public Memory API"])


# Request bounds (config.yaml api.*). Ids end up in index names, SQL rows and logs.
UserId = Optional[Annotated[str, Field(max_length=128, pattern=ID_PATTERN)]]
AgentId = Annotated[str, Field(min_length=1, max_length=128, pattern=ID_PATTERN)]


def _bounded_metadata(value):
    """Metadata is stored with every memory: at most api.max_metadata_bytes as JSON."""
    if value is not None:
        limit = int(settings.get("api.max_metadata_bytes", 16384))
        if len(json.dumps(value, default=str)) > limit:
            raise ValueError(f"metadata is larger than {limit} bytes as JSON")
    return value


Metadata = Annotated[Optional[dict], AfterValidator(_bounded_metadata)]


def envelope(data):
    return {"status": "success", "data": data, "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}


class StoreRequest(BaseModel):
    content: str = Field(min_length=1, max_length=20000)
    user_id: UserId = None
    # Recallic Spaces: the space to write to (an access provider decides whether this key may)
    space: UserId = None
    agent_id: AgentId = "default_agent"
    memory_type: Literal["private", "shared"] = "private"
    metadata: Metadata = None
    # where it came from (a PR, a ticket, a file); kept with the memory and returned by recall
    source: Optional[str] = Field(default=None, max_length=500)
    # When the message was originally said (Unix seconds). Default: now. Lets clients store a conversation after
    # the fact (agent frameworks that hand over a whole session) with its real dates, which recency, date answers
    # and computed answers depend on. Not more than a day in the future.
    timestamp: Optional[float] = Field(default=None, ge=0)
    # accepted for backward compatibility; no effect (no LLM; writes are searchable immediately)
    skip_llm: Optional[bool] = None
    sync_index: Optional[bool] = None


class RecallRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    user_id: UserId = None
    # Recallic Spaces: search only these spaces (default: every space the key may read)
    spaces: Optional[List[Annotated[str, Field(max_length=128, pattern=ID_PATTERN)]]] = Field(default=None, max_length=50)
    agent_id: AgentId = "default_agent"
    limit: int = Field(default=10, ge=1, le=100)
    # Deep recall: re-read the candidates with the re-ranker (recall.rerank). Better when the answer is
    # spread over several memories ("what activities has she done with her kids?"); slower. None = config.
    deep: Optional[bool] = None
    # A decline (status ABSTAINED) still returns the ranked results, low-confidence, answer null. Only for
    # callers that check `status`. None = config (recall.keep_results_on_decline, off by default).
    keep_on_decline: Optional[bool] = None
    # How readily recall answers: "cautious" (stricter reader; more "I don't know"), "cautious_lite" (cautious plus a
    # re-ranked retry on decline: fewer refusals, still declines most trick questions), "balanced" (default) or
    # "helpful" (rescue declined counting / ordering / time questions; fewer refusals). None = config recall.mode.
    mode: Optional[Literal["cautious", "cautious_lite", "balanced", "helpful"]] = None


class ProactiveRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    user_id: UserId = None
    agent_id: AgentId = "default_agent"
    limit: int = Field(default=5, ge=1, le=20)


class FeedbackRequest(BaseModel):
    recall_id: str = Field(max_length=64)
    relevant_memory_ids: List[int] = Field(default=[], max_length=100)
    user_id: UserId = None


def _with_source(metadata, source):
    if not source:
        return metadata
    out = dict(metadata or {})
    out["source"] = source
    return out


def _provenance(out, auth):
    """Recall results carry who wrote each memory and its source; the returned ids go to the audit log."""
    mems = out.get("memories", []) or []
    audit.note(memory_ids=[m.get("id") for m in mems])
    names = access.describe([m.get("agent_id") for m in mems]) if access.scoped(auth) else {}
    for m in mems:
        meta = m.get("metadata") or {}
        if isinstance(meta, str):
            try:
                meta = json.loads(meta)
            except ValueError:
                meta = {}
        client = meta.get("client") if isinstance(meta, dict) else None
        if isinstance(client, dict) and client.get("source"):
            m["source"] = client["source"]
        if access.scoped(auth):
            m["writer"] = {"id": m.get("agent_id"), **names.get(m.get("agent_id"), {})}
    return out


@router.post("/store")
def store_memory(request: StoreRequest, auth=Depends(verify_api_key)):
    user_id = acting_user(auth, request.space or request.user_id, write=True)
    rate_limit_writes(user_id)
    # inside a space, access is per space: the per-agent private flag would hide a teammate's memory
    memory_type = "shared" if access.scoped(auth) else request.memory_type
    if request.timestamp is not None and request.timestamp > time.time() + 86400:
        raise HTTPException(status_code=422, detail="timestamp is more than a day in the future")
    # per-space keys: the writer is the key's own principal, never a name the caller chooses
    writer = access.writer(auth, request.agent_id)
    result = get_memory_manager().store(user_id, request.content, agent_id=writer,
                                        memory_type=memory_type, client_metadata=_with_source(request.metadata, request.source),
                                        timestamp=request.timestamp)
    audit.note(memory_ids=result.get("memory_id"))
    return envelope({k: result.get(k) for k in
                     ("status", "memory_id", "importance", "schemas", "promoted", "indexed", "conflicts", "total_ms", "processing_log")})


class BatchItem(BaseModel):
    content: str = Field(min_length=1, max_length=20000)
    timestamp: Optional[float] = Field(default=None, ge=0)
    metadata: Metadata = None
    source: Optional[str] = Field(default=None, max_length=500)
    memory_type: Optional[Literal["private", "shared"]] = None


class StoreBatchRequest(BaseModel):
    items: List[BatchItem] = Field(min_length=1)
    user_id: UserId = None
    space: UserId = None
    agent_id: AgentId = "default_agent"
    memory_type: Literal["private", "shared"] = "private"


@router.post("/store_batch")
def store_memories(request: StoreBatchRequest, auth=Depends(verify_api_key)):
    """
    Stores several messages in one request (an agent framework handing over a session, a chat history).
    Same pipeline and result as storing them one by one in time order, with one embedding call per batch.
    `results` follow the order of `items`.
    """
    user_id = acting_user(auth, request.space or request.user_id, write=True)
    cap = int(settings.get("api.max_batch_items", 100))
    if len(request.items) > cap:
        raise HTTPException(status_code=413, detail=f"{len(request.items)} items in one batch; at most {cap} (split it up)")
    rate_limit_writes(user_id)
    future = time.time() + 86400
    for i, it in enumerate(request.items):
        if it.timestamp is not None and it.timestamp > future:
            raise HTTPException(status_code=422, detail=f"items[{i}].timestamp is more than a day in the future")
    with one_import_at_a_time(user_id):  # one bulk store per user at a time, so batches can't bypass the write limit
        items = [it.model_dump() for it in request.items]
        for it in items:
            it["metadata"] = _with_source(it.get("metadata"), it.pop("source", None))
            it.pop("agent_id", None)  # the writer is decided below, never per item
        if access.scoped(auth):  # per-space access: see store_memory
            for it in items:
                it["memory_type"] = "shared"
        results = get_memory_manager().store_many(user_id, items,
                                                  agent_id=access.writer(auth, request.agent_id),
                                                  memory_type="shared" if access.scoped(auth) else request.memory_type)
    keys = ("status", "memory_id", "importance", "schemas", "promoted", "indexed", "conflicts")
    audit.note(memory_ids=[r.get("memory_id") for r in results])
    return envelope({"stored": sum(r["status"] == "stored" for r in results),
                     "skipped_duplicates": sum(r["status"] != "stored" for r in results),
                     "results": [{k: r.get(k) for k in keys} for r in results]})


@router.post("/recall")
def recall_memory(request: RecallRequest, auth=Depends(verify_api_key)):
    if access.scoped(auth):
        # Recallic Spaces: every space the key may read (or the ones it names), searched together and ranked once
        requested = request.spaces or ([request.user_id] if request.user_id else None)
        audit.note(requested=list(requested or []))
        parts = access.provider().readable(auth, requested)
        audit.note(partitions=parts)
        if not parts:
            raise HTTPException(status_code=403, detail="this key has not been granted any space yet")
        rate_limit_reads(auth["user_id"], deep=bool(request.deep))
        out = get_memory_manager().retrieve(parts[0], request.query, agent_id=None, limit=request.limit,
                                            deep=request.deep, keep_on_decline=request.keep_on_decline,
                                            mode=request.mode, partitions=parts)
        for m in out.get("memories", []):
            m["space"] = m.get("user_id")
        if out.get("decision"):
            dec = out["decision"]
            dec["space"] = dec.pop("partition")
            _decided_by([dec], auth)
        return envelope(_provenance(out, auth))
    user_id = acting_user(auth, request.user_id)
    rate_limit_reads(user_id, deep=bool(request.deep))
    out = get_memory_manager().retrieve(user_id, request.query, agent_id=request.agent_id, limit=request.limit,
                                        deep=request.deep, keep_on_decline=request.keep_on_decline, mode=request.mode)
    if out.get("decision"):
        out["decision"]["user_id"] = out["decision"].pop("partition")
        _decided_by([out["decision"]], auth)
    return envelope(_provenance(out, auth))


@router.post("/proactive")
def proactive_memories(request: ProactiveRequest, auth=Depends(verify_api_key)):
    """Memories an agent should keep in mind for this message (e.g. an allergy when food is mentioned)."""
    user_id = acting_user(auth, request.user_id)
    rate_limit_reads(user_id)
    return envelope(get_memory_manager().proactive(user_id, request.message, request.agent_id, request.limit))


@router.post("/feedback")
def recall_feedback(request: FeedbackRequest, auth=Depends(verify_api_key)):
    """
    Marks which memories of a recall were useful: labels ranker training data (fit_ranker --from-db)
    and remembers the confirmed answer for similar future questions (recall.distillation).
    """
    user_id = acting_user(auth, request.user_id, write=True)
    n = get_memory_manager().recall_engine.confirm(request.recall_id, user_id, request.relevant_memory_ids)
    if n == 0:
        raise HTTPException(status_code=404, detail="Unknown recall_id for this user")
    return envelope({"labelled_candidates": n})


class ImportRequest(BaseModel):
    format: Literal["recallic", "recallix", "mem0", "text"] = "recallic"  # "recallix": same format, older name
    data: Union[dict, list, str]
    user_id: UserId = None
    agent_id: AgentId = "default_agent"
    memory_type: Literal["private", "shared"] = "private"


@router.get("/export")
def export_memories(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    """All of the user's memories in the open "recallic-memory" format (backend/tools/portable.py)."""
    from backend.tools.portable import export_user
    out = export_user(get_memory_manager(), acting_user(auth, user_id))
    audit.note(count=len(out.get("memories", [])) if isinstance(out, dict) else None)
    return envelope(out)


@router.post("/import")
def import_memories(request: ImportRequest, auth=Depends(verify_api_key)):
    """
    Imports a Recallic export, a Mem0 export, or plain text (one memory per line). Every memory
    goes through the normal store pipeline with its original timestamp; duplicates are skipped.
    """
    from backend.tools.portable import import_items, parse
    user_id = acting_user(auth, request.user_id, write=True)
    rate_limit_writes(user_id)
    try:
        items = parse(request.data, request.format)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    cap = int(settings.get("api.max_import_items", 5000))
    if len(items) > cap:
        raise HTTPException(status_code=413, detail=f"{len(items)} memories in one import; at most {cap} (split it up)")
    with one_import_at_a_time(user_id):  # one bulk store per user at a time, so imports can't bypass the write limit
        out = import_items(get_memory_manager(), user_id, items, access.writer(auth, request.agent_id),
                           "shared" if access.scoped(auth) else request.memory_type)
        audit.note(count=len(items))
        return envelope(out)


Item = Annotated[str, Field(min_length=1, max_length=500)]


class DecisionRequest(BaseModel):
    """A decision: what was chosen about a subject, why, and what else was considered (features/decisions.py)."""
    subject: str = Field(min_length=1, max_length=200)
    choice: str = Field(min_length=1, max_length=500)
    reasons: List[Item] = Field(default=[], max_length=20)
    alternatives: List[Annotated[str, Field(min_length=1, max_length=200)]] = Field(default=[], max_length=20)
    sources: List[Item] = Field(default=[], max_length=20)
    user_id: UserId = None
    # Recallic Spaces: the space the decision belongs to
    space: UserId = None
    agent_id: AgentId = "default_agent"
    memory_type: Literal["private", "shared"] = "private"
    metadata: Metadata = None
    # when the decision was made (Unix seconds), for recording older decisions; default now
    timestamp: Optional[float] = Field(default=None, ge=0)


def _decided_by(groups, auth):
    """Each decision's writer as {"id", ...name/kind for Spaces keys}; the writer is the key that recorded it."""
    ids = [d["decided_by"] for g in groups for d in g["history"]]
    names = access.describe(ids) if access.scoped(auth) else {}
    for g in groups:
        for d in g["history"]:
            d["decided_by"] = {"id": d["decided_by"], **names.get(d["decided_by"], {})}
    return groups


@router.post("/decision")
def record_decision(request: DecisionRequest, auth=Depends(verify_api_key)):
    """
    Records a decision as a memory written from its fields. A later decision on the same subject (in the same
    user's memory or space) becomes the current one; earlier ones are kept as its history, never deleted.
    """
    user_id = acting_user(auth, request.space or request.user_id, write=True)
    rate_limit_writes(user_id)
    memory_type = "shared" if access.scoped(auth) else request.memory_type
    if request.timestamp is not None and request.timestamp > time.time() + 86400:
        raise HTTPException(status_code=422, detail="timestamp is more than a day in the future")
    writer = access.writer(auth, request.agent_id)  # who decided: the key's own principal for Spaces keys
    try:
        result = get_memory_manager().decide(
            user_id, {"subject": request.subject, "choice": request.choice, "reasons": request.reasons,
                      "alternatives": request.alternatives, "sources": request.sources},
            agent_id=writer, memory_type=memory_type, client_metadata=request.metadata, timestamp=request.timestamp)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    # the subject and choice are memory content, so they stay out of the audit event (like a store's text)
    audit.note(memory_ids=result.get("memory_id"),
               detail={"replaces": result["replaces"]} if result.get("replaces") else None)
    return envelope({k: result.get(k) for k in
                     ("status", "memory_id", "subject", "current", "replaces", "conflicts", "total_ms")})


@router.get("/decisions")
def list_decisions(subject: Optional[str] = Query(None, min_length=1, max_length=200),
                   spaces: Optional[List[str]] = Query(None),
                   user_id: Optional[str] = None, agent_id: Optional[str] = None,
                   auth=Depends(verify_api_key)):
    """
    Decisions with their history: [{"subject", "space" (Spaces) or "user_id", "current", "history"}], latest first.
    With `subject`, only that subject's. Spaces keys see every space they may read (or the `spaces` named).
    """
    if spaces is not None:
        if len(spaces) > 50:
            raise HTTPException(status_code=422, detail="at most 50 spaces")
        for x in spaces:
            check_id(x, "space")
    if access.scoped(auth):
        parts = access.provider().readable(auth, spaces or ([user_id] if user_id else None))
        audit.note(requested=list(spaces or []), partitions=parts)
        if not parts:
            raise HTTPException(status_code=403, detail="this key has not been granted any space yet")
        rate_limit_reads(auth["user_id"])
        groups = get_memory_manager().decisions(parts, subject)
        for g in groups:
            g["space"] = g.pop("partition")
    else:
        uid = acting_user(auth, user_id)
        rate_limit_reads(uid)
        groups = get_memory_manager().decisions([uid], subject, agent_id=agent_id or "default_agent")
        for g in groups:
            g["user_id"] = g.pop("partition")
    audit.note(memory_ids=[d["memory_id"] for g in groups for d in g["history"]])
    return envelope(_decided_by(groups, auth))


@router.delete("/{memory_id}")
def delete_memory(memory_id: int, user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    uid = acting_user(auth, user_id, write=True)
    audit.note(memory_ids=memory_id)
    receipt = get_memory_manager().delete(uid, memory_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return envelope({"deleted": memory_id, "receipt": receipt})


class EditRequest(BaseModel):
    content: str = Field(min_length=1, max_length=20000)
    user_id: UserId = None
    # None keeps the memory's own metadata / original time
    metadata: Metadata = None
    timestamp: Optional[float] = Field(default=None, ge=0)
    # The old version was believed and turned out wrong: keep it as withdrawn (GET /memory/corrections), with the
    # reason. Off by default: people also edit to remove something, and then the old text must go.
    keep_previous: bool = False
    reason: Optional[str] = Field(default=None, max_length=500)


@router.put("/{memory_id}")
def edit_memory(memory_id: int, request: EditRequest, auth=Depends(verify_api_key)):
    """
    Replaces a memory's text. It is re-processed like a new store (facts, topics, embedding) with its original
    time, and the old version is deleted with a receipt (reason "edited"). The memory gets a new `memory_id`.
    keep_previous: the old version is kept as withdrawn instead (receipt reason "corrected"); it never answers.
    """
    uid = acting_user(auth, request.user_id, write=True)
    rate_limit_writes(uid)
    if request.timestamp is not None and request.timestamp > time.time() + 86400:
        raise HTTPException(status_code=422, detail="timestamp is more than a day in the future")
    if request.reason and not request.keep_previous:
        raise HTTPException(status_code=422, detail="reason is only kept with keep_previous")
    audit.note(memory_ids=memory_id)
    # per-space keys: the new version is recorded as written by the editor
    try:
        out = get_memory_manager().edit(uid, memory_id, request.content, metadata=request.metadata,
                                        timestamp=request.timestamp,
                                        agent_id=auth["user_id"] if access.scoped(auth) else None,
                                        keep_previous=request.keep_previous, reason=request.reason)
    except ValueError as e:  # a decision keeps its own history
        raise HTTPException(status_code=422, detail=str(e))
    if out:
        audit.note(memory_ids=out.get("memory_id"))
    if out is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    return envelope(out)


@router.get("/deletions")
def deletion_receipts(user_id: Optional[str] = None, limit: int = Query(100, ge=1, le=1000), auth=Depends(verify_api_key)):
    """This user's deletion receipts from the tamper-evident log (newest first)."""
    return envelope(get_memory_manager().audit.receipts(acting_user(auth, user_id), limit))


@router.get("/corrections")
def get_corrections(user_id: Optional[str] = None, memory_id: Optional[int] = Query(None, ge=1),
                    limit: int = Query(100, ge=1, le=1000), auth=Depends(verify_api_key)):
    """Statements withdrawn by a correction (PUT with keep_previous), latest first: what was believed, when it was
    said, recorded and withdrawn, why, and what replaced it. memory_id: only the versions behind that memory."""
    out = get_memory_manager().corrections.history(acting_user(auth, user_id), memory_id, limit)
    audit.note(memory_ids=[w["memory_id"] for w in out])
    return envelope(out)


@router.get("/known")
def get_known(at: float = Query(..., ge=0), user_id: Optional[str] = None, limit: int = Query(1000, ge=1, le=5000),
              auth=Depends(verify_api_key)):
    """What was on record at a past moment (Unix seconds), statements withdrawn since included and marked. Memories
    deleted, or edited without keep_previous, are gone and not listed."""
    out = get_memory_manager().corrections.known(acting_user(auth, user_id), at, limit)
    audit.note(count=len(out["memories"]))
    return envelope(out)


@router.get("/timeline")
def get_timeline(user_id: Optional[str] = None, limit: int = Query(50, ge=1, le=1000), auth=Depends(verify_api_key)):
    return envelope(get_memory_manager().timeline.get_sequence(acting_user(auth, user_id), limit))


@router.get("/insights")
def get_insights(user_id: Optional[str] = None, limit: int = Query(5, ge=1, le=100), auth=Depends(verify_api_key)):
    return envelope(get_memory_manager().reflective.get_reflections(acting_user(auth, user_id), limit))


@router.get("/world-state")
def get_world_state(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    return envelope(get_memory_manager().state_inference.get_states(acting_user(auth, user_id)))


@router.get("/prediction")
def get_prediction(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    return envelope(get_memory_manager().prediction_engine.predict(acting_user(auth, user_id)))


@router.get("/plan")
def get_plan(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    mm = get_memory_manager()
    uid = acting_user(auth, user_id)
    return envelope(mm.planning_engine.generate_plan(uid, mm.prediction_engine.predict(uid)))


@router.get("/stats")
def get_stats(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    mm = get_memory_manager()
    uid = acting_user(auth, user_id)
    return envelope({
        "user_id": uid,
        "episodic_memories": mm.episodic.count(uid),
        "timeline_events": mm.timeline.count(uid),
        "reflections": mm.reflective.count(uid),
        "archived_memories": mm.archive.count(uid),
        "world_state_keys": len(mm.state_inference.get_states(uid)),
    })


@router.get("/system/stats")
def get_system_stats(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    uid = acting_user(auth, user_id)
    try:
        status = engine_get("/status")
        namespace = engine_get("/namespaces").get(uid)
    except EngineError:
        raise HTTPException(status_code=503, detail="vector engine unavailable")
    if auth.get("role") != "admin":  # engine-wide counts (how many users, pending writes) are for admins
        status = {k: status.get(k) for k in ("status", "simd", "defaults") if k in status}
    return envelope({"engine": status, "user_index": namespace})


@router.get("/profile")
def get_profile(user_id: Optional[str] = None, auth=Depends(verify_api_key)):
    mm = get_memory_manager()
    uid = acting_user(auth, user_id)
    return envelope({"user_id": uid, "world_states": mm.state_inference.get_states(uid),
                     "top_reflections": mm.reflective.get_reflections(uid, limit=3)})
