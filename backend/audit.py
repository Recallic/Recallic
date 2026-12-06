"""
Audit hook: one record per API request, handed to the access provider if it keeps an audit log (Recallic Spaces does).

Recallic itself stores nothing here. When the configured access provider (backend/access.py) has an `audit(event)`
method, AuditMiddleware builds one event per HTTP request and calls it after the response:

    {"time", "method", "path" (the route template, e.g. /memory/{memory_id}), "status" (the HTTP status, refusals
     included), "principal" (the verified key record, or None when the key was missing or unknown),
     "requested" (the space/user ids the request named), "partitions" (the partitions it was allowed to use),
     "memory_ids" (memories written, returned, changed or deleted), "count" (e.g. memories exported),
     "duration_ms"}

The question text of a recall is never put in the event. Endpoints add details with `note(...)`; the key check
(`principal`) and the access decision (`acting_user`) note theirs centrally, so a new endpoint is audited without
any change.

What happens when the audit log cannot be written is a setting, `access.audit_required` (env RECALLIC_AUDIT_REQUIRED):

    false (default)  the request goes through and the error is printed: an audit problem never takes the API down,
                     but that request has no audit row
    true             nothing goes through unlogged. Before a request runs, the provider's `audit_ready()` (optional)
                     must say the log can be written, else 503 and the request never runs. The row is written before
                     the response leaves; if that write fails the caller gets 503 instead of the response. (A write
                     that already happened stays done: the 503 tells the caller its outcome was not recorded.)
                     A provider with no audit() at all: every request is refused with 503.
"""
import contextvars
import json
import os
import time

_event = contextvars.ContextVar("recallic_audit_event", default=None)
_LISTS = ("requested", "partitions", "memory_ids")


def note(**fields):
    """Adds to the current request's audit event (no-op outside an audited request). List fields are extended."""
    ev = _event.get()
    if ev is None:
        return
    for k, v in fields.items():
        if v is None:
            continue
        if k in _LISTS:
            for x in (v if isinstance(v, (list, tuple, set)) else [v]):
                if x is not None and x not in ev[k]:
                    ev[k].append(x)
        else:
            ev[k] = v


def _sink():
    from backend.access import provider
    fn = getattr(provider(), "audit", None)
    return fn if callable(fn) else None


def required():
    """Whether a request that cannot be audited is refused (access.audit_required / RECALLIC_AUDIT_REQUIRED)."""
    env = (os.environ.get("RECALLIC_AUDIT_REQUIRED") or "").strip().lower()
    if env:
        return env in ("1", "true", "yes", "on")
    from backend import settings
    return bool((settings.get("access", {}) or {}).get("audit_required", False))


def _ready():
    """The provider's audit_ready() (optional): False or an exception means the log cannot be written now."""
    from backend.access import provider
    fn = getattr(provider(), "audit_ready", None)
    if not callable(fn):
        return True
    try:
        return bool(fn())
    except Exception as e:
        print(f"[Audit] provider audit_ready() failed: {e!r}")
        return False


async def _refuse(send, detail):
    body = json.dumps({"detail": detail}).encode()
    await send({"type": "http.response.start", "status": 503,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})


class AuditMiddleware:
    """Pure ASGI middleware: one audit event per HTTP request, when the access provider keeps an audit log."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        sink, strict = _sink(), required()
        if sink is None:
            if strict:
                return await _refuse(send, "audit required, but the access provider keeps no audit log")
            return await self.app(scope, receive, send)
        if strict and not _ready():
            return await _refuse(send, "the audit log cannot be written; request refused (audit required)")
        ev = {"time": time.time(), "method": scope.get("method"), "path": scope.get("path"), "status": None,
              "principal": None, "requested": [], "partitions": [], "memory_ids": []}
        token = _event.set(ev)  # the dict is shared with the endpoint's thread, which adds to it
        t0 = time.perf_counter()
        state = {"recorded": False, "refused": False}

        def record():
            state["recorded"] = True
            route = scope.get("route")
            if route is not None and getattr(route, "path", None):
                ev["path"] = route.path
            ev["duration_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            if ev["status"] is None:
                ev["status"] = 500
            try:
                sink(ev)
                return True
            except Exception as e:  # reported; refused below only when audit is required
                print(f"[Audit] provider audit() failed: {e!r}")
                return False

        async def send_wrapper(message):
            if state["refused"]:
                return  # the real response's body is dropped: the caller already has the 503
            if message["type"] == "http.response.start":
                ev["status"] = message["status"]
                if strict and not record():  # strict: logged before the response leaves, or no response
                    state["refused"] = True
                    return await _refuse(send, "the request could not be written to the audit log (audit required)")
            await send(message)
        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            _event.reset(token)
            if not state["recorded"]:
                record()
