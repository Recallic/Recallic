from typing import Any, Dict, List, Optional

from .client import MemoryClient, RecallicError


class Memory:
    """
    Recallic client.

        mem = Memory(api_key=os.environ["RECALLIC_API_KEY"])
        mem.store("I live in Pune.")
        hits = mem.recall("Where do I live?")

    `user_id` may only be passed with a service/admin key (multi-user apps);
    a user key always acts as its own user.
    """

    def __init__(self, api_key: str, base_url: str = "http://localhost:8000", timeout: float = 30):
        self.client = MemoryClient(api_key, base_url, timeout)

    def store(self, content: str, agent_id: str = "default_agent", memory_type: str = "private",
              user_id: Optional[str] = None, metadata: Optional[Dict] = None,
              timestamp: Optional[float] = None, space: Optional[str] = None,
              source: Optional[str] = None) -> Dict[str, Any]:
        """
        memory_type: "private" (only this agent) or "shared" (all of the user's agents).
        timestamp: when the message was originally said (Unix seconds; server 0.2.5+). Default: now.
        space: with a Recallic Spaces key (rs_...), the id of the space to write to. Default: the agent's own
        private space.
        source: where the message came from (a file, URL, ticket, tool...); recall returns it with the memory.
        """
        data = {"content": content, "agent_id": agent_id, "memory_type": memory_type,
                "user_id": user_id, "metadata": metadata, "timestamp": timestamp}
        if space:
            data["space"] = space
        if source:
            data["source"] = source
        return self.client.request("POST", "/memory/store", data=data)

    BATCH_SIZE = 100  # server api.max_batch_items

    def store_many(self, items: List[Any], agent_id: str = "default_agent", memory_type: str = "private",
                   user_id: Optional[str] = None, space: Optional[str] = None,
                   source: Optional[str] = None) -> Dict[str, Any]:
        """
        Stores several messages in as few requests as possible (server 0.2.6+; an older server gets one store
        per message). Each item is a string or {"content", "timestamp"?, "metadata"?, "memory_type"?, "source"?}.
        source: the source of every item that does not name its own.
        Same result as storing them one by one in time order; repeats are skipped.
        Returns {"stored", "skipped_duplicates", "results"}, with `results` in the order of `items`.
        """
        rows = [{"content": it} if isinstance(it, str) else dict(it) for it in items]
        for row in rows:
            if source and not row.get("source"):
                row["source"] = source
            if not row.get("source"):
                row.pop("source", None)
        results: List[Dict[str, Any]] = []
        for start in range(0, len(rows), self.BATCH_SIZE):
            chunk = rows[start:start + self.BATCH_SIZE]
            try:
                body = {"items": chunk, "agent_id": agent_id, "memory_type": memory_type, "user_id": user_id}
                if space:
                    body["space"] = space
                out = self.client.request("POST", "/memory/store_batch", data=body)
                results.extend(out["results"])
            except RecallicError as e:
                if e.status not in (404, 405):
                    raise
                for row in sorted(chunk, key=lambda r: (r.get("timestamp") is None, r.get("timestamp") or 0)):
                    row["_result"] = self.store(row["content"], agent_id=agent_id,
                                                memory_type=row.get("memory_type") or memory_type, user_id=user_id,
                                                metadata=row.get("metadata"), timestamp=row.get("timestamp"),
                                                space=space, source=row.get("source"))
                results.extend(row.pop("_result") for row in chunk)
        stored = sum(r.get("status") == "stored" for r in results)
        return {"stored": stored, "skipped_duplicates": len(results) - stored, "results": results}

    def recall(self, query: str, limit: int = 10, agent_id: str = "default_agent",
               user_id: Optional[str] = None, deep: Optional[bool] = None,
               keep_on_decline: Optional[bool] = None, mode: Optional[str] = None,
               spaces: Optional[Any] = None) -> Dict[str, Any]:
        """
        spaces: with a Recallic Spaces key (rs_...), search only these space ids (one id or a list). Default: every
        space the key can read, together; each memory then says its "space". Memory dates are in the server's time
        zone, given as out["timezone"].

        mode: how readily recall answers. "cautious" reads with a stricter reader (more "I don't know", fewer
        wrong answers to trick questions), "cautious_lite" is cautious with a second, re-ranked try before it
        declines (fewer refusals, still declines most trick questions; needs a server that has this mode), "balanced" is the default, "helpful" answers more counting / ordering / time questions (fewer
        refusals). Default: server setting (recall.mode).

        deep=True re-reads the candidates with a re-ranker: better when the answer is spread over
        several memories ("what activities has she done with her kids?"), but slower. Default: server setting.

        keep_on_decline=True: when recall declines (status "ABSTAINED"), still return the results it
        found, as low-confidence ("answer" stays None). Check out["status"] before using them as an
        answer. Default: server setting (off).
        """
        data = {"query": query, "limit": limit, "agent_id": agent_id, "user_id": user_id}
        if deep is not None:
            data["deep"] = deep
        if keep_on_decline is not None:
            data["keep_on_decline"] = keep_on_decline
        if mode is not None:
            data["mode"] = mode
        if spaces:
            data["spaces"] = [spaces] if isinstance(spaces, str) else list(spaces)
        return self.client.request("POST", "/memory/recall", data=data)

    def decide(self, subject: str, choice: str, reasons: Optional[List[str]] = None,
               alternatives: Optional[List[str]] = None, sources: Optional[List[str]] = None,
               agent_id: str = "default_agent", memory_type: str = "private", user_id: Optional[str] = None,
               space: Optional[str] = None, metadata: Optional[Dict] = None,
               timestamp: Optional[float] = None) -> Dict[str, Any]:
        """
        Records a decision (needs a server with decision memory; an older one answers 404):

            mem.decide("orders database", "PostgreSQL", reasons=["we need transactions"], alternatives=["MongoDB"])

        A later decision on the same subject becomes the current one; the earlier one is kept as its history, not
        deleted. Who decided is the key that records it (never taken from the request). reasons, alternatives,
        sources: short phrases (sources: a link, ticket or doc the decision came from).
        space: with a Recallic Spaces key (rs_...), the id of the space it belongs to.
        timestamp: when it was decided (Unix seconds), for recording older decisions. Default: now.
        Returns {"status", "memory_id", "subject", "current" (bool), "replaces" (memory id or None), ...}.
        """
        data = {"subject": subject, "choice": choice, "reasons": list(reasons or []),
                "alternatives": list(alternatives or []), "sources": list(sources or []), "agent_id": agent_id,
                "memory_type": memory_type, "user_id": user_id, "metadata": metadata, "timestamp": timestamp}
        if space:
            data["space"] = space
        return self.client.request("POST", "/memory/decision", data=data)

    def decisions(self, subject: Optional[str] = None, agent_id: str = "default_agent",
                  user_id: Optional[str] = None, spaces: Optional[Any] = None) -> List[Dict[str, Any]]:
        """
        Recorded decisions with their history, latest first: [{"subject", "current", "history", "space" or
        "user_id"}]. Each decision: {"memory_id", "subject", "choice", "reasons", "alternatives", "sources",
        "decided_by": {"id", "name"?, "kind"?}, "decided_at", "replaced_by"}; history is oldest first and its last
        entry is `current`. subject: only that subject's decisions. spaces: with a Spaces key, only these space ids.
        """
        params: Dict[str, Any] = {"subject": subject, "user_id": user_id,
                                  "agent_id": None if spaces else agent_id}
        if spaces:
            params["spaces"] = [spaces] if isinstance(spaces, str) else list(spaces)
        return self.client.request("GET", "/memory/decisions", params=_params(**params)) or []

    def why(self, question: str, agent_id: str = "default_agent", user_id: Optional[str] = None,
            spaces: Optional[Any] = None, limit: int = 5) -> Dict[str, Any]:
        """
        Asks about a recorded decision ("why did we pick Postgres?", "are we still on Jenkins?", "what did we use
        before Linear?"). Same result as recall(); when a recorded decision answered, out["intent"] is "decision",
        out["answer"]["text"] is the answer (with who decided and when) and out["decision"] holds the decision and
        its history. With no matching decision, it is an ordinary recall.
        """
        return self.recall(question, limit=limit, agent_id=agent_id, user_id=user_id, spaces=spaces)

    def spaces(self) -> List[Dict[str, Any]]:
        """
        The spaces a Recallic Spaces key (rs_...) can use: [{"id", "name", "level", "can_delete", "private"}], level
        "read", "write" or "manage". Raises RecallicError on a server without Recallic Spaces or with another key.
        """
        return (self.client.request("GET", "/org/whoami") or {}).get("spaces", [])

    def context(self, query: str, limit: int = 10, agent_id: str = "default_agent", user_id: Optional[str] = None,
                **recall_kwargs: Any) -> str:
        """
        Recalled memories as text to put in an LLM prompt: dated, with "a fact stays true until a later memory changes
        it", and kept even when Recallic itself is unsure (keep_on_decline), with a note saying so. See context.py.
        """
        from .context import format_context
        out = self.recall(query, limit=limit, agent_id=agent_id, user_id=user_id, keep_on_decline=True, **recall_kwargs)
        return format_context(out, limit)

    def answer(self, question: str, llm: Any, limit: int = 10, agent_id: str = "default_agent",
               user_id: Optional[str] = None, **recall_kwargs: Any) -> Dict[str, Any]:
        """
        Answer a question with your LLM and Recallic together: llm(system, user) -> str is asked first; when it says
        it does not know, Recallic's own checked answer is used if its reader is confident. Returns
        {"answer", "source": "llm" | "recallic" | "none", "llm_answer", "recall"}. Measured on facts that change over
        time (held-out, 71 questions, gpt-4o-mini): 61 right / 2 wrong, against 53 / 1 for the LLM alone.
        """
        from .context import answer
        return answer(self, question, llm, limit=limit, agent_id=agent_id, user_id=user_id, **recall_kwargs)

    def feedback(self, recall_id: str, relevant_memory_ids: List[int], user_id: Optional[str] = None) -> Dict[str, Any]:
        """Tell Recallic which recalled memories were useful (trains the ranker)."""
        return self.client.request("POST", "/memory/feedback", data={
            "recall_id": recall_id, "relevant_memory_ids": relevant_memory_ids, "user_id": user_id})

    def used(self, recall: Dict[str, Any], *memories: Any, user_id: Optional[str] = None) -> Dict[str, Any]:
        """
        One-line feedback after a recall, so Recallic learns from use:

            out = mem.recall("Where do I live?")
            mem.used(out)                       # the first memory answered it
            mem.used(out, out["memories"][2])   # or name the memories (or ids) your app actually used

        Recallic refits its ranking from this on a schedule and keeps a new fit only if it is better.
        """
        chosen = memories or recall.get("memories", [])[:1]
        ids = [int(m["id"] if isinstance(m, dict) else m) for m in chosen]
        return self.feedback(recall["recall_id"], ids, user_id=user_id)

    def none_used(self, recall: Dict[str, Any], user_id: Optional[str] = None) -> Dict[str, Any]:
        """Feedback that nothing in this recall was useful."""
        return self.feedback(recall["recall_id"], [], user_id=user_id)

    def proactive(self, message: str, agent_id: str = "default_agent", limit: int = 5,
                  user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Memories worth keeping in mind for a new message (no question needed), each with the reason."""
        return self.client.request("POST", "/memory/proactive", data={
            "message": message, "agent_id": agent_id, "limit": limit, "user_id": user_id})

    def export(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """All memories in the open "recallic-memory" format (portable to another Recallic)."""
        return self.client.request("GET", "/memory/export", params=_params(user_id=user_id))

    def import_memories(self, data: Any, format: str = "recallic", agent_id: str = "default_agent",
                        memory_type: str = "private", user_id: Optional[str] = None) -> Dict[str, Any]:
        """Import a Recallic export, a Mem0 export (format="mem0") or text, one memory per line (format="text")."""
        return self.client.request("POST", "/memory/import", data={
            "format": format, "data": data, "agent_id": agent_id, "memory_type": memory_type, "user_id": user_id})

    def update(self, memory_id: int, content: str, user_id: Optional[str] = None, metadata: Optional[Dict] = None,
               timestamp: Optional[float] = None, keep_previous: bool = False,
               reason: Optional[str] = None) -> Dict[str, Any]:
        """
        Replaces a memory's text (server 0.2.7+). It is re-processed like a new store with its original time
        (or `timestamp`) and metadata (or `metadata`); the old version is deleted with a receipt.
        Returns {"status": "edited" | "unchanged" | "merged", "memory_id" (new), "previous_memory_id", ...}.
        keep_previous: the old version turned out to be wrong and is worth remembering as such: it is kept as
        withdrawn, with `reason`, and never used to answer (see `corrections`). `previous_kept` in the result says whether it
        was kept: a server older than this option ignores it and deletes the old version.
        """
        data = {"content": content, "user_id": user_id, "metadata": metadata, "timestamp": timestamp}
        if keep_previous:
            data.update(keep_previous=True, reason=reason)
        return self.client.request("PUT", f"/memory/{memory_id}", data=data)

    def corrections(self, memory_id: Optional[int] = None, user_id: Optional[str] = None,
                    limit: int = 100) -> List[Dict[str, Any]]:
        """Withdrawn statements, latest first: what was believed, when it was said, recorded and withdrawn, why, and
        what replaced it. memory_id: only the versions behind that memory."""
        return self.client.request("GET", "/memory/corrections", params=_params(
            memory_id=memory_id, user_id=user_id, limit=limit))

    def known(self, at: float, user_id: Optional[str] = None, limit: int = 1000) -> Dict[str, Any]:
        """What was on record at `at` (Unix seconds), statements withdrawn since included and marked."""
        return self.client.request("GET", "/memory/known", params=_params(at=at, user_id=user_id, limit=limit))

    def delete(self, memory_id: int, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("DELETE", f"/memory/{memory_id}", params={"user_id": user_id} if user_id else None)

    def timeline(self, limit: int = 50, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/timeline", params=_params(limit=limit, user_id=user_id))

    def insights(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/insights", params=_params(user_id=user_id))

    def world_state(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/world-state", params=_params(user_id=user_id))

    def prediction(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/prediction", params=_params(user_id=user_id))

    def plan(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/plan", params=_params(user_id=user_id))

    def profile(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/profile", params=_params(user_id=user_id))

    def stats(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        return self.client.request("GET", "/memory/stats", params=_params(user_id=user_id))


def _params(**kw):
    return {k: v for k, v in kw.items() if v is not None} or None
