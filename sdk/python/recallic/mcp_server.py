"""
Recallic as an MCP server: give Claude Desktop, Cursor, or any Model Context Protocol
client a memory that you own and that works with every model.

    RECALLIC_API_KEY=rx_... python -m recallic.mcp_server

Environment:
    RECALLIC_API_KEY    your Recallic API key (required)
    RECALLIC_URL        API base URL (default http://localhost:8000)
    RECALLIC_AGENT_ID   agent name for memories written through this client (default "mcp")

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


from .context import UNSURE_NOTE, VALIDITY, _when  # noqa: E402

SERVER_INFO = {"name": "recallic", "version": _version()}
SUPPORTED_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

INSTRUCTIONS = (
    "Recallic is the user's long-term memory. Call recall_memory before answering questions that may "
    "depend on what the user told you earlier. Each memory is dated; a fact stays true until a later memory changes "
    "it. If the status is ABSTAINED, Recallic is not sure the memories shown answer the question: use them only if one "
    "clearly does, otherwise say you don't know; with NO_MATCH, say you don't know rather than guessing. Call store_memory when the user shares a durable fact, preference or decision. "
    "When a recalled memory was what answered the user, call confirm_answer. When the user corrects something "
    "you recalled, call update_memory on that memory instead of storing a second, contradicting one."
)

TOOLS = [
    {"name": "recall_memory",
     "description": "Answer a question from what the user told you in earlier conversations. Use it before answering "
                    "anything that may depend on the user's past statements (where they live, preferences, plans). "
                    "For memories the user did not ask about but that matter to their current message, use "
                    "relevant_memories instead. Read-only. Returns status: CONSISTENT (an answer was found: the "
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
                                 "several things the user said, e.g. 'what are all the places I've visited?'."}},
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
                         "description": "shared: visible to all of the user's agents; private: only this one."}},
         "required": ["content"]}},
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
                    "version is deleted.",
     "annotations": {"title": "Update memory", "readOnlyHint": False, "destructiveHint": True,
                     "idempotentHint": True, "openWorldHint": False},
     "inputSchema": {"type": "object", "properties": {
         "memory_id": {"type": "integer", "description": "The [memory N] id from recall_memory."},
         "content": {"type": "string", "description": "The corrected memory, written as the user would say it."}},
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


class RecallicMCP:
    def __init__(self, memory, agent_id="mcp", user_id=None):
        # user_id: with a "service" key, the end user this server acts for (RECALLIC_USER_ID); None: the key's own user
        self.memory, self.agent_id, self.user_id = memory, agent_id, user_id or None
        self._u = {"user_id": self.user_id} if self.user_id else {}  # passed only when set

    # -- tools ------------------------------------------------------------
    def _recall(self, query, limit=5, deep=False):
        # keep_on_decline: memories even when Recallic is unsure (measured: more right answers, eval/results/
        # mem0_comparison/asof-fresh4-2026-12-03); each memory dated, a fact holds until a later memory changes it
        out = self.memory.recall(query, limit=int(limit), agent_id=self.agent_id, keep_on_decline=True, **self._u,
                                 **({"deep": True} if deep else {}))
        lines = [f"status: {out.get('status')}", f"reason: {(out.get('receipt') or {}).get('reason', '')}",
                 f"recall_id: {out.get('recall_id')}"]
        memories = out.get("memories", [])
        if memories:
            lines.append(VALIDITY)
        for m in memories:
            when = _when(m.get("timestamp"))
            answer = f" | answer: {m['answer']}" if m.get("answer") and out.get("status") == "CONSISTENT" else ""
            lines.append(f"- [memory {m.get('id')}]{(' [' + when + ']') if when else ''} "
                         f"{m.get('content_resolved') or m.get('content')}{answer} (relevance {m.get('relevance')})")
        if memories and out.get("status") != "CONSISTENT":
            lines.append(UNSURE_NOTE)
        return "\n".join(lines)

    def _store(self, content, memory_type="shared"):
        out = self.memory.store(content, agent_id=self.agent_id, memory_type=memory_type, **self._u)
        return f"{out.get('status')}: memory {out.get('memory_id')}"

    def _confirm(self, recall_id, memory_ids):
        out = self.memory.feedback(recall_id, [int(i) for i in memory_ids], **self._u)
        return f"confirmed ({out.get('labelled_candidates')} candidates labelled)"

    def _relevant(self, message):
        rows = self.memory.proactive(message, agent_id=self.agent_id, **self._u)
        return "\n".join(f"- [memory {r['memory_id']}] {r['content']} ({r['why']})" for r in rows) or "nothing relevant"

    def _update(self, memory_id, content):
        out = self.memory.update(int(memory_id), content, **self._u)
        return f"{out.get('status')}: memory {memory_id} is now memory {out.get('memory_id')}"

    def _forget(self, memory_id):
        self.memory.delete(int(memory_id), **self._u)
        return f"memory {memory_id} deleted"

    def _export(self):
        return json.dumps(self.memory.export(**self._u), ensure_ascii=False)

    def call_tool(self, name, args):
        handlers = {"recall_memory": self._recall, "store_memory": self._store, "confirm_answer": self._confirm,
                    "forget_memory": self._forget, "update_memory": self._update, "relevant_memories": self._relevant, "export_memories": self._export}
        if name not in handlers:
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
                          "serverInfo": SERVER_INFO, "instructions": INSTRUCTIONS}
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": TOOLS}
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

    def serve(self, stdin=sys.stdin, stdout=sys.stdout):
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


def main():
    from .memory import Memory
    key = (os.environ.get("RECALLIC_API_KEY") or os.environ.get("RECALLIX_API_KEY"))
    if not key:
        _log("RECALLIC_API_KEY is not set")
        return 1
    memory = Memory(api_key=key, base_url=(os.environ.get("RECALLIC_URL") or os.environ.get("RECALLIX_URL") or "http://localhost:8000"))
    _log(f"recallic MCP server ready ({os.environ.get('RECALLIC_URL') or os.environ.get('RECALLIX_URL') or 'http://localhost:8000'})")
    RecallicMCP(memory, (os.environ.get("RECALLIC_AGENT_ID") or os.environ.get("RECALLIX_AGENT_ID") or "mcp"),
                os.environ.get("RECALLIC_USER_ID")).serve()
    return 0


if __name__ == "__main__":
    sys.exit(main())
