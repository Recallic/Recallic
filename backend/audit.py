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
any change. A provider whose audit() raises never fails the request: the error is printed.
"""
import contextvars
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


class AuditMiddleware:
    """Pure ASGI middleware: one audit event per HTTP request, when the access provider keeps an audit log."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        sink = _sink()
        if sink is None:
            return await self.app(scope, receive, send)
        ev = {"time": time.time(), "method": scope.get("method"), "path": scope.get("path"), "status": None,
              "principal": None, "requested": [], "partitions": [], "memory_ids": []}
        token = _event.set(ev)  # the dict is shared with the endpoint's thread, which adds to it
        t0 = time.perf_counter()

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                ev["status"] = message["status"]
            await send(message)
        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            _event.reset(token)
            route = scope.get("route")
            if route is not None and getattr(route, "path", None):
                ev["path"] = route.path
            ev["duration_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            if ev["status"] is None:
                ev["status"] = 500
            try:
                sink(ev)
            except Exception as e:  # an audit failure is reported, never turned into a failed request
                print(f"[Audit] provider audit() failed: {e!r}")
