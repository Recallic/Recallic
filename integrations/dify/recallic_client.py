"""Small HTTP client for a Recallic server, shared by the provider and the tools.

Only the endpoints the plugin needs: GET /memory/stats (credential check), POST /memory/store and
POST /memory/recall. Every request carries the key in the X-API-Key header and has a timeout.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import requests

TIMEOUT = 30
NO_RECORD = ("No stored memory answers this. Do not guess about the user's past; "
             "say you have no record of it.")
VALIDITY = "(Each memory is dated. A fact stays true until a later memory changes it.)"
NOT_SURE = ("Recallic is not sure these answer the message: if none of them does, say you don't have a record of it "
            "rather than guess.")


class RecallicError(Exception):
    """An HTTP or connection error from the Recallic server, without the API key in the message."""


def _base_url(credentials: dict[str, Any]) -> str:
    url = str(credentials.get("recallic_url") or "").strip().rstrip("/")
    if not url:
        raise RecallicError("Recallic URL is missing.")
    if not url.startswith(("http://", "https://")):
        raise RecallicError("Recallic URL must start with http:// or https://.")
    return url


def _display_url(url: str) -> str:
    """The server URL for messages: scheme, host, port and path only, never a user:password@ part or a query."""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        if parts.port:
            host = f"{host}:{parts.port}"
        return urlunsplit((parts.scheme, host, parts.path, "", ""))
    except ValueError:
        return "the configured URL"


def _api_key(credentials: dict[str, Any]) -> str:
    key = str(credentials.get("api_key") or "").strip()
    if not key:
        raise RecallicError("Recallic API key is missing.")
    return key


def request(credentials: dict[str, Any], method: str, path: str, body: dict | None = None,
            params: dict | None = None) -> Any:
    """Calls the server and returns the response's `data`. Raises RecallicError."""
    url = _base_url(credentials) + path
    headers = {"X-API-Key": _api_key(credentials), "Accept": "application/json"}
    if body is not None:
        body = {k: v for k, v in body.items() if v is not None and v != ""}
    try:
        # Redirects are never followed: requests strips only Authorization on a cross-host redirect, so following
        # one would send X-API-Key to whatever host the Location names.
        res = requests.request(method, url, json=body, params=params, headers=headers, timeout=TIMEOUT,
                               allow_redirects=False)
    except requests.RequestException as e:
        raise RecallicError(f"Could not reach the Recallic server at {_display_url(url)}: "
                            f"{type(e).__name__}.") from None
    if 300 <= res.status_code < 400:
        raise RecallicError(f"The Recallic server at {_display_url(url)} answered with a redirect (HTTP {res.status_code}). "
                            "Redirects are not followed, so the API key is only sent to the configured URL: set the "
                            "Recallic URL to the final address (for example https:// instead of http://).")
    if res.status_code >= 400:
        try:
            detail = res.json().get("detail", res.text)
        except ValueError:
            detail = res.text
        raise RecallicError(f"Recallic returned HTTP {res.status_code}: {str(detail)[:300]}")
    try:
        return res.json().get("data")
    except ValueError:
        raise RecallicError("Recallic returned a response that is not JSON. Check the Recallic URL.") from None


def check_credentials(credentials: dict[str, Any]) -> None:
    """A cheap authenticated call: the key's own memory counts."""
    request(credentials, "GET", "/memory/stats")


def store(credentials: dict[str, Any], content: str, user_id: str | None,
          agent_id: str | None = None) -> dict:
    return request(credentials, "POST", "/memory/store",
                   body={"content": content, "user_id": user_id, "agent_id": agent_id}) or {}


def recall(credentials: dict[str, Any], query: str, user_id: str | None, agent_id: str | None = None,
           mode: str | None = None, limit: int | None = None, keep_on_decline: bool = True) -> dict:
    """keep_on_decline=True: a declined recall (ABSTAINED / NO_MATCH) still returns the memories it found."""
    return request(credentials, "POST", "/memory/recall",
                   body={"query": query, "user_id": user_id, "agent_id": agent_id,
                         "mode": mode, "limit": limit, "keep_on_decline": bool(keep_on_decline)}) or {}


def _when(ts: Any) -> str:
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%d %b %Y")
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def summarize_recall(data: dict) -> tuple[str, dict]:
    """Text for the model and a compact JSON result. Memories are returned whenever the recall carries them; when
    Recallic declined (status not CONSISTENT, memories kept with keep_on_decline) the text says it is not sure they
    answer, and `found` stays False. Without memories: the no-record message."""
    status = data.get("status") or "NO_MATCH"
    if not data.get("memories"):
        return NO_RECORD, {"status": status, "found": False, "answer": None, "memories": [],
                           "recall_id": data.get("recall_id"), "message": NO_RECORD}
    answered = status == "CONSISTENT"
    memories = [{"id": m.get("id"), "content": m.get("content_resolved") or m.get("content"),
                 "timestamp": m.get("timestamp"), "relevance": m.get("relevance"), "trust": m.get("trust"),
                 "answer": m.get("answer")}
                for m in data.get("memories") or []]
    answer = (data.get("answer") or {}).get("text") if answered else None
    lines = []
    if answer:
        lines.append(f"Answer: {answer}")
    lines.append("Stored memories:")
    lines.append(VALIDITY)
    for m in memories:
        when = _when(m["timestamp"])
        lines.append(f"- {('[' + when + '] ') if when else ''}{m['content']}")
    result = {"status": status, "found": answered, "answer": answer, "memories": memories,
              "recall_id": data.get("recall_id")}
    if not answered:
        lines.append(NOT_SURE)
        result["message"] = NOT_SURE
    return "\n".join(lines), result
