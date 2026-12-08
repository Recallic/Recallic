"""
Access hook: which memory partition a request may read and write.

Every memory store (SQLite rows, the vector index, facts, recall logs) is partitioned by one id, today the user id.
The API never picks that id itself: it asks the access provider (via middleware/auth.py `acting_user`).

The default provider is Recallic's own rule: a key acts as its own user; a service or admin key may name another
user. Another provider (Recallic Spaces: orgs, spaces, groups, grants) plugs in with the setting

    access:
      provider: "recallic_spaces.access:provider"     # "module:attribute"; a class or factory is called once

or the environment variable RECALLIC_ACCESS_PROVIDER (same value; overrides the setting).

A provider implements:

    partition(principal, requested_user_id=None, write=False) -> str
        the one partition this request reads or writes; raise HTTPException(403) to refuse
    readable(principal, requested_user_id=None) -> list[str]
        every partition this request may search (the first is its own); used by recall across spaces
    scoped(principal) -> bool             (optional)
        True when access is decided per partition (space) for this principal: Recallic's older per-agent
        private/shared flag then does not apply inside a partition, and recall searches every readable partition
    routers() -> list[fastapi.APIRouter]  (optional)
        extra endpoints the server mounts at startup (Recallic Spaces: its /org admin API)
    authenticate(key) -> dict | None      (optional)
        a principal for a key Recallic's own key file does not know (the provider's own keys); the dict needs
        `user_id` (used for rate limits and logs) and may carry anything the provider's other methods read
    authenticate_request(request) -> dict | None   (optional)
        a principal for a request that carries no X-API-Key (Recallic Spaces: a browser session cookie); called
        only when the header is missing; may raise HTTPException (e.g. 403 for a missing CSRF token)
    describe(writer_ids) -> dict          (optional)
        {writer id: {"kind", "name"}} for the people and agents the provider knows (recall shows who wrote what)
    audit(event)                          (optional)
        one event per request, from backend/audit.py; the provider keeps the audit log
    audit_ready() -> bool                 (optional)
        whether the audit log can be written now; with access.audit_required on, False refuses the request (503)

`principal` is the verified key record from middleware/auth.py (`user_id`, `role`, ...).
"""
import importlib
import os
import threading

from fastapi import HTTPException

from backend import settings

_lock = threading.Lock()
_cache = {"spec": None, "provider": None}


class DefaultAccess:
    """Today's rule: a key acts as its own user; service and admin keys may act for any user they name."""

    def partition(self, principal, requested_user_id=None, write=False):
        if requested_user_id and requested_user_id != principal["user_id"]:
            if principal.get("role") not in ("service", "admin"):
                raise HTTPException(status_code=403, detail="This key may only access its own user")
            return requested_user_id
        return principal["user_id"]

    def readable(self, principal, requested_user_id=None):
        return [self.partition(principal, requested_user_id)]


def provider():
    """The configured access provider (setting access.provider), loaded once per value; DefaultAccess if unset."""
    # RECALLIC_ACCESS_PROVIDER overrides the setting, so a deployment can plug in Recallic Spaces without a config copy
    spec = (os.environ.get("RECALLIC_ACCESS_PROVIDER") or "").strip() or \
        (settings.get("access", {}) or {}).get("provider") or None
    with _lock:
        if _cache["provider"] is not None and _cache["spec"] == spec:
            return _cache["provider"]
        if not spec:
            obj = DefaultAccess()
        else:
            module, _, attr = str(spec).partition(":")
            if not module or not attr:
                raise RuntimeError(f"access.provider must be 'module:attribute', got {spec!r}")
            obj = getattr(importlib.import_module(module), attr)
            if isinstance(obj, type) or (callable(obj) and not all(hasattr(obj, m) for m in ("partition", "readable"))):
                obj = obj()  # a class or factory
            if not all(callable(getattr(obj, m, None)) for m in ("partition", "readable")):
                raise RuntimeError(f"access.provider {spec!r} has no partition() and readable()")
        _cache.update(spec=spec, provider=obj)
        return obj


def scoped(principal):
    """Whether the provider decides this principal's access per partition (space); False for Recallic's own keys."""
    fn = getattr(provider(), "scoped", None)
    return bool(fn(principal)) if callable(fn) else False


def provider_routers():
    """Endpoints the configured provider adds to the server (mounted once, at startup)."""
    fn = getattr(provider(), "routers", None)
    return list(fn()) if callable(fn) else []


def writer(principal, requested_agent_id=None):
    """Who a write is recorded as. For a per-space key (scoped) it is the key's own principal, never a name the
    caller sends, so provenance cannot be faked; otherwise Recallic's caller-chosen agent_id (a label)."""
    return principal["user_id"] if scoped(principal) else (requested_agent_id or "default_agent")


def describe(writer_ids):
    """{writer id: {"kind", "name"}} for writer ids the provider knows (Recallic Spaces' people and agents)."""
    fn = getattr(provider(), "describe", None)
    ids = [w for w in dict.fromkeys(writer_ids) if w]
    return (fn(ids) or {}) if callable(fn) and ids else {}
