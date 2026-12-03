"""Recallic Save: a Langflow component that stores what a user told your flow, so later runs can recall it.

Self-contained on purpose: this one file can be pasted into Langflow's custom component editor or dropped into a
components folder. It uses the `recallic` Python SDK when it is installed and plain HTTP otherwise.
"""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.request
from typing import Any

from lfx.custom.custom_component.component import Component
from lfx.io import DropdownInput, IntInput, MessageTextInput, Output, SecretStrInput, StrInput
from lfx.schema.message import Message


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


class RecallicSaveComponent(Component):
    display_name = "Recallic Save"
    description = (
        "Stores what the user said (or a fact about them) in a self-hosted Recallic server, so later runs "
        "can recall it. No LLM calls."
    )
    documentation: str = "https://github.com/Recallic/Recallic/tree/main/integrations/langflow"
    icon = "brain"
    name = "RecallicSave"

    inputs = [
        MessageTextInput(
            name="message",
            display_name="Message",
            info="What to remember, in the user's words, e.g. the user's chat message.",
            tool_mode=True,
            required=True,
        ),
        MessageTextInput(
            name="recallic_user_id",
            display_name="User ID",
            info="Whose memory to write. Needed with a service key; leave empty with a user's own key.",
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
            name="memory_type",
            display_name="Memory Type",
            options=["private", "shared"],
            value="private",
            info="'private': only this agent reads it back. 'shared': all of this user's agents can.",
            advanced=True,
        ),
        IntInput(name="timeout", display_name="Timeout (seconds)", value=30, advanced=True),
    ]

    outputs = [
        Output(display_name="Status", name="status_message", method="save_message"),
    ]

    def _save(self) -> dict:
        body = {
            "content": str(self.message or "")[:20000],
            "agent_id": self.agent_id or "langflow",
            "memory_type": self.memory_type or "private",
            "user_id": _user(self.recallic_user_id),
            "metadata": {"speaker": "User", "source": "langflow"},
        }
        return _recallic_post(self.recallic_url, self.api_key, "/memory/store", body, float(self.timeout or 30))

    async def save_message(self) -> Message:
        if not str(self.message or "").strip():
            text = "Nothing to store (empty message)."
        else:
            status = (await asyncio.to_thread(self._save) or {}).get("status")
            text = {"stored": "Saved.", "skipped_duplicate": "Already remembered."}.get(
                status, f"Not stored ({status})."
            )
        self.status = text
        return Message(text=text)
