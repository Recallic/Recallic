"""Recallic Recall: a Langflow component that looks up what a user told your flow before.

Self-contained on purpose: this one file can be pasted into Langflow's custom component editor or dropped into a
components folder. It uses the `recallic` Python SDK when it is installed and plain HTTP otherwise.
"""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from lfx.custom.custom_component.component import Component
from lfx.io import BoolInput, DropdownInput, IntInput, MessageTextInput, Output, SecretStrInput, StrInput
from lfx.schema.data import Data
from lfx.schema.message import Message

DECLINE_NOTE = (
    "No stored memory of this user answers this. If it depends on something they would have told you before, "
    "say you don't have a record of it rather than guess about their past."
)
HEADER = "Things this user told you before (newest facts win; use only what bears on the question):"
VALIDITY_NOTE = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE_NOTE = (
    "Recallic is not sure these answer the message: if none of them does, say you don't have a record of it "
    "rather than guess."
)
SERVER_DEFAULT = "Server default"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """urllib keeps custom headers on a redirect, so following one would send X-API-Key to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ARG002
        return None


_NO_REDIRECTS = urllib.request.build_opener(_NoRedirect)


def _recallic_post(base_url: str, api_key: str, path: str, body: dict, timeout: float) -> dict:
    """POST to Recallic and return the response's `data`. Uses the SDK when installed."""
    body = {k: v for k, v in body.items() if v is not None}
    try:
        from recallic.client import MemoryClient
    except ImportError:
        MemoryClient = None  # noqa: N806
    if MemoryClient is not None:
        return MemoryClient(api_key, base_url, timeout).request("POST", path, data=body)
    req = urllib.request.Request(
        base_url.rstrip("/") + path,
        data=json.dumps(body).encode(),
        headers={"X-API-Key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with _NO_REDIRECTS.open(req, timeout=timeout) as res:  # (the URL is the user's server)
            return json.loads(res.read().decode()).get("data")
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            msg = (f"Recallic answered with a redirect (HTTP {e.code}); redirects are not followed, so the API key is "
                   "only sent to the configured URL. Set the Recallic URL to the final address.")
            raise RuntimeError(msg) from None
        detail = e.read().decode(errors="replace")
        msg = f"Recallic returned HTTP {e.code}: {detail[:300]}"
        raise RuntimeError(msg) from e


def _user(user_id: Any) -> str | None:
    text = str(user_id or "").strip()
    return text or None


def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return ""


def _answered(out: dict) -> bool:
    return out.get("status") == "CONSISTENT" and bool(out.get("memories"))


def format_memories(out: dict, limit: int = 5) -> str:
    """A Recallic recall result as text for a model: the dated memories, or the no-record note when there are none.

    A recall made with keep_on_decline=True brings back memories even when Recallic declines; they are shown, with a
    note that Recallic is not sure they answer the message.
    """
    memories = (out.get("memories") or [])[:limit]
    if not memories:
        return DECLINE_NOTE
    lines = [HEADER, VALIDITY_NOTE]
    for m in memories:
        when = _when(m.get("timestamp"))
        lines.append(f"- {('[' + when + '] ') if when else ''}{m.get('content_resolved') or m.get('content', '')}")
    computed = out.get("computed_answer")
    if computed and computed.get("text"):
        lines.append(
            f"Worked out from these memories: {computed['text']} ({(out.get('receipt') or {}).get('computed', '')})."
        )
    if out.get("status") != "CONSISTENT":
        lines.append(NOT_SURE_NOTE)
    return "\n".join(lines)


class RecallicRecallComponent(Component):
    display_name = "Recallic Recall"
    description = (
        "Looks up what this user told you before, from a self-hosted Recallic server, each memory dated. When "
        "Recallic finds nothing, returns a note saying there is no record; when it declines but found memories, "
        "they come with a note that Recallic is not sure they answer."
    )
    documentation: str = "https://github.com/Recallic/Recallic/tree/main/integrations/langflow"
    icon = "brain"
    name = "RecallicRecall"

    inputs = [
        MessageTextInput(
            name="query",
            display_name="Query",
            info="What to look up, usually the user's latest message.",
            tool_mode=True,
            required=True,
        ),
        MessageTextInput(
            name="recallic_user_id",
            display_name="User ID",
            info="Whose memory to read. Needed with a service key; leave empty with a user's own key.",
        ),
        StrInput(
            name="recallic_url",
            display_name="Recallic URL",
            value="http://localhost:8000",
            info="Your Recallic server.",
        ),
        SecretStrInput(
            name="api_key",
            display_name="Recallic API Key",
            info="A Recallic key. Role 'service' acts for the User ID; a user key acts for itself.",
            required=True,
        ),
        StrInput(
            name="agent_id",
            display_name="Agent ID",
            value="langflow",
            info="Recallic agent id. Each agent reads back what it wrote, and what any agent shared.",
            advanced=True,
        ),
        DropdownInput(
            name="mode",
            display_name="Mode",
            options=[SERVER_DEFAULT, "cautious", "cautious_lite", "balanced", "helpful"],
            value=SERVER_DEFAULT,
            info="'cautious' declines more (more \"I don't know\"); 'cautious_lite' is cautious with one second look "
            "before declining (server from Dec 2026); 'helpful' answers more counting, ordering "
            "and 'how long between' questions.",
            advanced=True,
        ),
        BoolInput(
            name="keep_on_decline",
            display_name="Keep Memories On Decline",
            value=True,
            info="When Recallic declines but found memories, still put them in Memories, with a note that Recallic "
            "is not sure they answer. Off: a decline gives the no-record note only. Memory Data stays empty on a "
            "decline either way.",
            advanced=True,
        ),
        IntInput(name="limit", display_name="Max Memories", value=5, advanced=True),
        IntInput(name="timeout", display_name="Timeout (seconds)", value=30, advanced=True),
    ]

    outputs = [
        Output(display_name="Memories", name="memories", method="recall_message"),
        Output(display_name="Memory Data", name="memory_data", method="recall_data"),
    ]

    def _recall(self) -> dict:
        """One recall per run, shared by both outputs."""
        if not str(self.query or "").strip():
            return {"status": "ABSTAINED", "memories": []}
        mode = None if self.mode in (None, "", SERVER_DEFAULT) else self.mode
        body = {
            "query": str(self.query or "")[:2000],
            "limit": int(self.limit or 5),
            "agent_id": self.agent_id or "langflow",
            "user_id": _user(self.recallic_user_id),
            "mode": mode,
            "keep_on_decline": bool(getattr(self, "keep_on_decline", True)),
        }
        key = json.dumps([self.recallic_url, body], sort_keys=True)
        cached = getattr(self, "_recallic_cache", None)
        if cached and cached[0] == key:
            return cached[1]
        out = _recallic_post(self.recallic_url, self.api_key, "/memory/recall", body, float(self.timeout or 30))
        self._recallic_cache = (key, out)
        return out

    async def recall_message(self) -> Message:
        out = await asyncio.to_thread(self._recall)
        text = format_memories(out, int(self.limit or 5))
        self.status = text
        return Message(text=text)

    async def recall_data(self) -> list[Data]:
        out = await asyncio.to_thread(self._recall)
        if not _answered(out):
            self.status = DECLINE_NOTE
            return []
        rows = [
            Data(
                text=m.get("content_resolved") or m.get("content", ""),
                data={
                    "id": m.get("id"),
                    "timestamp": m.get("timestamp"),
                    "score": m.get("score"),
                    "agent_id": m.get("agent_id"),
                    "source": "recallic",
                },
            )
            for m in out["memories"][: int(self.limit or 5)]
        ]
        self.status = rows
        return rows
