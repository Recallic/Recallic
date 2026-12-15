"""
Recallic as an MCP server: give Claude Desktop, Cursor, or any Model Context Protocol
client a memory that you own and that works with every model.

    RECALLIC_API_KEY=rx_... python -m recallic.mcp_server

Environment:
    RECALLIC_API_KEY    your Recallic API key (required)
    RECALLIC_URL        API base URL (default http://localhost:8000)
    RECALLIC_AGENT_ID   agent name for memories written through this client (default "mcp")
    RECALLIC_USER_ID    with a service key: the end user this server acts for
    RECALLIC_SPACE      with a Recallic Spaces key (rs_...): the space store_memory writes to by default (name or
                        id). The model can name another space it may write to; recall searches every space the
                        key can read unless the model names some.

Claude Desktop / Cursor configuration (mcpServers):

    "recallic": {
      "command": "python", "args": ["-m", "recallic.mcp_server"],
      "env": {"RECALLIC_API_KEY": "rx_...", "RECALLIC_AGENT_ID": "claude-desktop"}
    }

Memories written by one client with memory_type "shared" are visible to every client and
agent of the same user; "private" ones only to the agent that wrote them.

Implementation: JSON-RPC 2.0 over stdio, one message per line (the MCP stdio transport);
no dependencies beyond the SDK. Logs go to stderr — stdout carries only protocol messages.
"""
import json
import os
import sys

def _version():
    try:
        from importlib.metadata import version
        return version("recallic")
    except Exception:  # running from a source checkout without the package installed
        return "0.0.0"


from .context import UNSURE_NOTE, VALIDITY, _when, memory_notes  # noqa: E402

SERVER_INFO = {"name": "recallic", "version": _version()}
SUPPORTED_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

INSTRUCTIONS = (
    "Recallic is the user's long-term memory. Call recall_memory before answering questions that may "
    "depend on what the user told you earlier. Each memory is dated; a fact stays true until a later memory changes "
    "it. If the status is ABSTAINED, Recallic is not sure the memories shown answer the question: use them only if one "
    "clearly does, otherwise say you don't know; with NO_MATCH, say you don't know rather than guessing. Call store_memory when the user shares a durable fact or preference. "
    "When the user or the team settles a decision (what was chosen, about what, and why), call record_decision; to "
    "answer why something was chosen, whether it still holds or what came before it, call why. "
    "When a recalled memory was what answered the user, call confirm_answer. When the user corrects something "
    "you recalled, call update_memory on that memory instead of storing a second, contradicting one."
)

LOCAL_INSTRUCTIONS = (  # RECALLIC_LOCAL_DIR: only recall, store, forget and export exist
    "Recallic is the user's long-term memory. Call recall_memory before answering questions that may "
    "depend on what the user told you earlier. Each memory is dated; a fact stays true until a later memory changes "
    "it. If the status is ABSTAINED, Recallic is not sure the memories shown answer the question: use them only if one "
    "clearly does, otherwise say you don't know; with NO_MATCH, say you don't know rather than guessing. Call "
    "store_memory when the user shares a durable fact or preference, or changes one (the newer memory wins). Call "
    "forget_memory when the user asks you to forget something."
)

TOOLS = [
    {"name": "recall_memory",
     "description": "Answer a question from what the user told you in earlier conversations. Use it before answering "
                    "anything that may depend on the user's past statements (where they live, preferences, plans). "
                    "For memories the user did not ask about but that matter to their current message, use "
                    "relevant_memories instead. For a nested question, recall one step at a time: for \"Who "
                    "manages the team my sister works on?\" first recall \"Which team does my sister work on?\", then "
                    "use that answer in the next recall. Read-only. Returns status: CONSISTENT (an answer was found: the "
                    "matching memories, each dated, with its extracted answer span and relevance), ABSTAINED "
                    "(Recallic is not sure: the related memories are shown, use one only if it clearly answers, "
                    "otherwise tell the user you don't know, don't guess) or NO_MATCH (nothing related); plus the reason for the decision and a recall_id for confirm_answer.",
     "annotations": {"title": "Recall memory", "readOnlyHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "query": {"type": "string", "description": "The question in natural language, e.g. \"Where does the user live now?\"."},
         "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5,
                   "description": "Maximum number of memories returned."},
         "deep": {"type": "boolean", "default": False,
                  "description": "Read the candidates more carefully (slower). Use when the answer is spread over "
                                 "several things the user said, e.g. 'what are all the places I've visited?'."},
         "spaces": {"type": "array", "items": {"type": "string"},
                    "description": "Recallic Spaces only: search just these spaces (names or ids). Default: every "
                                   "space you can read."}},
         "required": ["query"]}},
    {"name": "store_memory",
     "description": "Save a durable fact, preference, plan or decision the user shared, for later conversations. "
                    "Write it as the user would say it, e.g. \"I'm allergic to peanuts.\" Don't store small talk or "
                    "your own replies. To correct an existing memory use update_memory, not a second store. An exact "
                    "duplicate is not stored again. Storing makes no LLM call. Returns the status and the new memory_id.",
     "annotations": {"title": "Store memory", "readOnlyHint": False, "destructiveHint": False,
                     "idempotentHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "content": {"type": "string", "description": "The memory in the user's own words (up to 20,000 characters)."},
         "memory_type": {"type": "string", "enum": ["shared", "private"], "default": "shared",
                         "description": "shared: visible to all of the user's agents; private: only this one."},
         "space": {"type": "string",
                   "description": "Recallic Spaces only: the space to save it in (name or id). Default: the space "
                                  "this server is set up for."}},
         "required": ["content"]}},
    {"name": "record_decision",
     "description": "Record a decision that has been made and is settled: what was chosen (choice) about what "
                    "(subject), why, and what else was considered. Only record a decision the user or the team has "
                    "actually made, not a proposal, an opinion or an option still being weighed. A later decision on "
                    "the same subject replaces it as the current one; the earlier one is kept as history. The record "
                    "says it was decided through this key (you), so answers always show who recorded it. Makes no "
                    "LLM call. Returns the memory_id and whether it replaced an earlier decision.",
     "annotations": {"title": "Record decision", "readOnlyHint": False, "destructiveHint": False,
                     "idempotentHint": False, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "subject": {"type": "string", "description": "What the decision is about, in a few words, the way the team "
                                                     "names it, e.g. \"orders database\". Use the same words for a "
                                                     "later decision on the same thing."},
         "choice": {"type": "string", "description": "What was chosen, e.g. \"PostgreSQL\"."},
         "reasons": {"type": "array", "items": {"type": "string"},
                     "description": "Why it was chosen, short phrases in the user's words."},
         "alternatives": {"type": "array", "items": {"type": "string"},
                          "description": "Options that were considered and not chosen."},
         "sources": {"type": "array", "items": {"type": "string"},
                     "description": "Where it was decided: a link, ticket, doc or meeting."},
         "space": {"type": "string",
                   "description": "Recallic Spaces only: the space the decision belongs to (name or id). Default: the "
                                  "space this server is set up for."}},
         "required": ["subject", "choice"]}},
    {"name": "why",
     "description": "Answer a question about a recorded decision: why something was chosen, what was chosen for a "
                    "subject, whether a decision still holds, what was used before, or what it was chosen over. "
                    "Read-only. When a recorded decision matches, returns the answer with who recorded it and when, "
                    "the reasons, alternatives and sources, and the subject's history (replaced decisions included); "
                    "otherwise it falls back to an ordinary memory recall, with the same statuses as recall_memory.",
     "annotations": {"title": "Why", "readOnlyHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "question": {"type": "string", "description": "The question, e.g. \"Why did we pick Postgres for orders?\"."},
         "spaces": {"type": "array", "items": {"type": "string"},
                    "description": "Recallic Spaces only: search just these spaces (names or ids). Default: every "
                                   "space you can read."}},
         "required": ["question"]}},
    {"name": "confirm_answer",
     "description": "Report which memories from a recall_memory result actually answered the user, after you used "
                    "them in your reply. Call it at most once per recall, only with memory ids from that recall; skip "
                    "it when the recall did not help. It changes no memory text: it trains the ranking so similar "
                    "questions find these memories first. Returns how many candidates were labelled.",
     "annotations": {"title": "Confirm answer", "readOnlyHint": False, "destructiveHint": False,
                     "idempotentHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "recall_id": {"type": "string", "description": "The recall_id printed by recall_memory."},
         "memory_ids": {"type": "array", "items": {"type": "integer"},
                        "description": "Ids of the memories (the [memory N] numbers) that answered the question."}},
         "required": ["recall_id", "memory_ids"]}},
    {"name": "relevant_memories",
     "description": "Given what the user just said, return memories worth keeping in mind even though they did not "
                    "ask (e.g. an allergy when they mention a restaurant), each with the reason. Use it on a new user "
                    "message; to answer a question, use recall_memory instead. Read-only.",
     "annotations": {"title": "Relevant memories", "readOnlyHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "message": {"type": "string", "description": "The user's latest message, as they wrote it."}},
         "required": ["message"]}},
    {"name": "update_memory",
     "description": "Correct a memory the user says is wrong or out of date (e.g. 'it was Mumbai, not Pune'): find "
                    "it with recall_memory, then replace its text. It keeps the date it was originally said; the old "
                    "version is deleted. If the old version was believed and acted on, and the user may later ask why "
                    "('why did I think it was Monday?'), set keep_previous: it is kept as withdrawn and never used to "
                    "answer.",
     "annotations": {"title": "Update memory", "readOnlyHint": False, "destructiveHint": True,
                     "idempotentHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "memory_id": {"type": "integer", "description": "The [memory N] id from recall_memory."},
         "content": {"type": "string", "description": "The corrected memory, written as the user would say it."},
         "keep_previous": {"type": "boolean", "default": False,
                           "description": "Keep the old version as a withdrawn record. Leave false when the user "
                                          "wants the old text gone."},
         "reason": {"type": "string", "description": "With keep_previous: why it was wrong, in a few words."}},
         "required": ["memory_id", "content"]}},
    {"name": "forget_memory",
     "description": "Permanently delete one memory, only when the user asks you to forget it. It also removes the "
                    "memory's search index entry, long-term copy and timeline entry, and cannot be undone. If the "
                    "memory is wrong rather than unwanted, use update_memory instead. Find the id with recall_memory.",
     "annotations": {"title": "Forget memory", "readOnlyHint": False, "destructiveHint": True,
                     "idempotentHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "memory_id": {"type": "integer", "description": "The [memory N] id from recall_memory."}},
                     "required": ["memory_id"]}},
    {"name": "export_memories",
     "description": "Export all of the user's memories in the open recallic-memory format.",
     "annotations": {"title": "Export memories", "readOnlyHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {}}},
]


def _log(*args):
    print(*args, file=sys.stderr, flush=True)


# Tools that work on the embedded engine (RECALLIC_LOCAL_DIR): the others need a Recallic server.
LOCAL_TOOLS = ("recall_memory", "store_memory", "forget_memory", "export_memories")


class _Local:
    """LocalMemory (pip install "recallic[local]") behind the calls RecallicMCP makes of Memory: memories live in a
    folder on this machine, no server, no API key."""

    def __init__(self, path, agent_id):
        from . import LocalMemory  # ImportError with the install hint when recallic-engine is missing
        self.m = LocalMemory(path, agent_id=agent_id)

    def spaces(self):
        return []

    def recall(self, query, limit=5, agent_id=None, keep_on_decline=None, deep=None, **_):
        try:
            return self.m.recall(query, agent_id=agent_id, limit=limit, deep=deep, keep_on_decline=keep_on_decline)
        except TypeError:  # recallic-engine before 0.1.6
            return self.m.recall(query, agent_id=agent_id, limit=limit, deep=deep)

    def store(self, content, agent_id=None, memory_type="private", **_):
        return self.m.store(content, agent_id=agent_id, memory_type=memory_type)

    def delete(self, memory_id, **_):
        return self.m.delete(memory_id)

    def export(self, **_):
        return self.m.export()


class RecallicMCP:
    def __init__(self, memory, agent_id="mcp", user_id=None, space=None, local=False):
        # user_id: with a "service" key, the end user this server acts for (RECALLIC_USER_ID); None: the key's own user
        # space: with a Recallic Spaces key, the space store_memory writes to by default (RECALLIC_SPACE, name or id)
        self.memory, self.agent_id, self.user_id = memory, agent_id, user_id or None
        self._u = {"user_id": self.user_id} if self.user_id else {}  # passed only when set
        self.default_space, self._space_rows = space or None, None
        self.local = local  # embedded engine: only LOCAL_TOOLS

    # -- Recallic Spaces ----------------------------------------------------
    def _spaces(self):
        """The spaces this key can use ([] on a server or key without Recallic Spaces); asked once, then kept."""
        if self._space_rows is None:
            try:
                self._space_rows = list(self.memory.spaces() or [])
            except Exception:
                return []  # not a Spaces key, or the server is not reachable yet: ask again next time
        return self._space_rows

    def _space_name(self, space_id):
        return next((r.get("name") for r in self._spaces() if r.get("id") == space_id), None)

    def _resolve(self, ref, write=False):
        """A space id from a name or id the model gave; a clear error listing the choices otherwise."""
        rows = [r for r in self._spaces() if not write or r.get("level") in ("write", "manage")]
        if not self._spaces():
            raise ValueError("this Recallic server has no spaces for this key; leave out the space")
        key = str(ref).strip()
        hit = next((r for r in rows if r.get("id") == key), None) or \
            next((r for r in rows if str(r.get("name", "")).casefold() == key.casefold()), None)
        if not hit:
            names = ", ".join(r.get("name") or r.get("id") for r in rows) or "none"
            raise ValueError(f"no space {key!r} you can {'write to' if write else 'read'}; choose one of: {names}")
        return hit["id"]

    def tools(self):
        """The tool list, with the spaces this key can use named in the descriptions (Recallic Spaces only)."""
        if self.local:
            return [t for t in TOOLS if t["name"] in LOCAL_TOOLS]
        rows = self._spaces()
        if not rows:
            return TOOLS
        def names(write):
            return ", ".join(r.get("name") or r["id"] for r in rows
                             if not write or r.get("level") in ("write", "manage"))
        out = []
        for t in TOOLS:
            t = json.loads(json.dumps(t))
            props = t["inputSchema"]["properties"]
            if "space" in props:
                default = ((self._space_name(self.default_space) or self.default_space) if self.default_space
                           else "your own private space")
                props["space"]["description"] += f" Spaces you can write to: {names(True)}. Default here: {default}."
            if "spaces" in props:
                props["spaces"]["description"] += f" Spaces you can read: {names(False)}."
            out.append(t)
        return out

    # -- tools ------------------------------------------------------------
    def _recall(self, query, limit=5, deep=False, spaces=None):
        # keep_on_decline: memories even when Recallic is unsure (measured: more right answers, eval/results/
        # mem0_comparison/asof-fresh4-2026-12-03); each memory dated, a fact holds until a later memory changes it
        extra = {"deep": True} if deep else {}
        if spaces:
            extra["spaces"] = [self._resolve(x) for x in ([spaces] if isinstance(spaces, str) else spaces)]
        out = self.memory.recall(query, limit=int(limit), agent_id=self.agent_id, keep_on_decline=True,
                                 **({} if spaces else self._u), **extra)
        return self._format(out)

    def _format(self, out):
        zone = out.get("timezone")
        lines = [f"status: {out.get('status')}", f"reason: {(out.get('receipt') or {}).get('reason', '')}",
                 f"recall_id: {out.get('recall_id')}"]
        memories = out.get("memories", [])
        if memories:
            lines.append(VALIDITY)
        for m in memories:
            when = _when(m.get("timestamp"), zone)
            where = self._space_name(m.get("space")) if m.get("space") else None
            answer = f" | answer: {m['answer']}" if m.get("answer") and out.get("status") == "CONSISTENT" else ""
            lines.append(f"- [memory {m.get('id')}]{(' [' + where + ']') if where else ''}"
                         f"{(' [' + when + ']') if when else ''} "
                         f"{m.get('content_resolved') or m.get('content')}{answer}{memory_notes(m, zone, ids=True)} "
                         f"(relevance {m.get('relevance')})")
        if memories and out.get("status") != "CONSISTENT":
            lines.append(UNSURE_NOTE)
        return "\n".join(lines)

    def _store(self, content, memory_type="shared", space=None):
        target = space or self.default_space
        if target:
            sid = self._resolve(target, write=True)
            out = self.memory.store(content, agent_id=self.agent_id, memory_type=memory_type, space=sid)
            return f"{out.get('status')}: memory {out.get('memory_id')} in {self._space_name(sid) or sid}"
        out = self.memory.store(content, agent_id=self.agent_id, memory_type=memory_type, **self._u)
        return f"{out.get('status')}: memory {out.get('memory_id')}"

    def _record_decision(self, subject, choice, reasons=None, alternatives=None, sources=None, space=None):
        fields = {"reasons": reasons or [], "alternatives": alternatives or [], "sources": sources or []}
        target = space or self.default_space
        if target:
            sid = self._resolve(target, write=True)
            out = self.memory.decide(subject, choice, agent_id=self.agent_id, memory_type="shared", space=sid, **fields)
            where = f" in {self._space_name(sid) or sid}"
        else:
            out = self.memory.decide(subject, choice, agent_id=self.agent_id, memory_type="shared", **self._u, **fields)
            where = ""
        text = f"{out.get('status')}: decision on {out.get('subject')} = {choice} (memory {out.get('memory_id')}){where}"
        if out.get("replaces"):
            text += f"; it replaces the earlier decision (memory {out['replaces']}), which is kept as history"
        if out.get("current") is False:
            text += "; a later decision on this subject is still the current one"
        return text

    def _why(self, question, spaces=None):
        extra = {}
        if spaces:
            extra["spaces"] = [self._resolve(x) for x in ([spaces] if isinstance(spaces, str) else spaces)]
        out = self.memory.recall(question, limit=5, agent_id=self.agent_id, keep_on_decline=True,
                                 **({} if spaces else self._u), **extra)
        dec = out.get("decision")
        if out.get("intent") != "decision" or not dec:
            return "no recorded decision matches; ordinary recall:\n" + self._format(out)
        zone = out.get("timezone")
        where = self._space_name(dec.get("space")) if dec.get("space") else None
        lines = [f"answer: {(out.get('answer') or {}).get('text', '')}",
                 f"decision on {dec.get('subject')}{(' [' + where + ']') if where else ''}, history oldest first:"]
        for d in dec.get("history") or []:
            who = d.get("decided_by") or {}
            who = who.get("name") or who.get("id") if isinstance(who, dict) else who
            when = _when(d.get("decided_at"), zone)
            state = "CURRENT" if d.get("replaced_by") is None else f"replaced by memory {d['replaced_by']}"
            line = f"- [memory {d.get('memory_id')}] {d.get('choice')} ({state}; recorded by {who}"
            line += f", {when})" if when else ")"
            for label, key in (("why", "reasons"), ("considered instead", "alternatives"), ("sources", "sources")):
                if d.get(key):
                    line += f"; {label}: {'; '.join(d[key])}"
            lines.append(line)
        if dec.get("also_matched"):
            lines.append("other matching decisions: " + ", ".join(dec["also_matched"]))
        return "\n".join(lines)

    def _confirm(self, recall_id, memory_ids):
        out = self.memory.feedback(recall_id, [int(i) for i in memory_ids], **self._u)
        return f"confirmed ({out.get('labelled_candidates')} candidates labelled)"

    def _relevant(self, message):
        rows = self.memory.proactive(message, agent_id=self.agent_id, **self._u)
        return "\n".join(f"- [memory {r['memory_id']}] {r['content']} ({r['why']})" for r in rows) or "nothing relevant"

    def _update(self, memory_id, content, keep_previous=False, reason=None):
        extra = {"keep_previous": True, "reason": reason} if keep_previous else {}
        out = self.memory.update(int(memory_id), content, **extra, **self._u)
        note = ""
        if keep_previous and out.get("status") != "unchanged":
            note = ("; the old version is kept as withdrawn" if out.get("previous_kept")
                    else "; the old version was deleted (this server cannot keep withdrawn versions)")
        return f"{out.get('status')}: memory {memory_id} is now memory {out.get('memory_id')}{note}"

    def _forget(self, memory_id):
        self.memory.delete(int(memory_id), **self._u)
        return f"memory {memory_id} deleted"

    def _export(self):
        return json.dumps(self.memory.export(**self._u), ensure_ascii=False)

    def call_tool(self, name, args):
        handlers = {"recall_memory": self._recall, "store_memory": self._store, "confirm_answer": self._confirm,
                    "forget_memory": self._forget, "update_memory": self._update, "relevant_memories": self._relevant, "export_memories": self._export,
                    "record_decision": self._record_decision, "why": self._why}
        if name not in handlers or (self.local and name not in LOCAL_TOOLS):
            raise KeyError(name)
        return handlers[name](**(args or {}))

    # -- protocol ---------------------------------------------------------
    def handle(self, msg):
        """Response dict for a request, or None for a notification."""
        method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
        if mid is None:  # notification (e.g. notifications/initialized): no reply
            return None
        try:
            if method == "initialize":
                asked = params.get("protocolVersion")
                version = asked if asked in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
                result = {"protocolVersion": version, "capabilities": {"tools": {"listChanged": False}},
                          "serverInfo": SERVER_INFO,
                          "instructions": LOCAL_INSTRUCTIONS if self.local else INSTRUCTIONS}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.tools()}
            elif method == "tools/call":
                try:
                    text = self.call_tool(params.get("name"), params.get("arguments"))
                    result = {"content": [{"type": "text", "text": text}], "isError": False}
                except KeyError:
                    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"unknown tool {params.get('name')!r}"}}
                except Exception as e:  # tool failures are reported to the model, not as protocol errors
                    result = {"content": [{"type": "text", "text": f"Recallic error: {e}"}], "isError": True}
            else:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}
        return {"jsonrpc": "2.0", "id": mid, "result": result}

    def serve(self, stdin=None, stdout=None):
        stdin, stdout = stdin or sys.stdin, stdout or sys.stdout  # looked up per call, not when the module loads
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                stdout.write(json.dumps({"jsonrpc": "2.0", "id": None,
                                         "error": {"code": -32700, "message": "parse error"}}) + "\n")
                stdout.flush()
                continue
            reply = self.handle(msg)
            if reply is not None:
                stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
                stdout.flush()


def _main_local(path, argv):
    """RECALLIC_LOCAL_DIR: memory in a folder on this machine (embedded engine), no server or key.
    `recallic-mcp --warmup` downloads the models once (about 630 MB, a few minutes) and exits, so that an MCP client's
    first tool call does not wait for the download."""
    stdout = sys.stdout
    sys.stdout = sys.stderr  # the engine's own log lines must never reach the protocol channel
    agent = os.environ.get("RECALLIC_AGENT_ID") or "mcp"
    try:
        local = _Local(path, agent)
    except ImportError as e:
        _log(str(e))
        return 1
    if "--warmup" in argv:
        _log(f"recallic: loading the local models (downloads them on first use) for {path} ...")
        info = local.m.warm_up() if hasattr(local.m, "warm_up") else {}
        _log(f"recallic: ready {info}")
        return 0
    _log(f"recallic MCP server ready (local memory in {path})")
    RecallicMCP(local, agent, local=True).serve(stdout=stdout)
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    local_dir = os.environ.get("RECALLIC_LOCAL_DIR")
    if local_dir:
        return _main_local(os.path.expanduser(local_dir), argv)
    from .memory import Memory
    key = (os.environ.get("RECALLIC_API_KEY") or os.environ.get("RECALLIX_API_KEY"))
    if not key:
        _log("RECALLIC_API_KEY is not set (or set RECALLIC_LOCAL_DIR to keep memory in a local folder, no server)")
        return 1
    memory = Memory(api_key=key, base_url=(os.environ.get("RECALLIC_URL") or os.environ.get("RECALLIX_URL") or "http://localhost:8000"))
    _log(f"recallic MCP server ready ({os.environ.get('RECALLIC_URL') or os.environ.get('RECALLIX_URL') or 'http://localhost:8000'})")
    RecallicMCP(memory, (os.environ.get("RECALLIC_AGENT_ID") or os.environ.get("RECALLIX_AGENT_ID") or "mcp"),
                os.environ.get("RECALLIC_USER_ID"), os.environ.get("RECALLIC_SPACE")).serve()
    return 0


if __name__ == "__main__":
    sys.exit(main())
