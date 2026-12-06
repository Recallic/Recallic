"""backend/audit.py: one audit event per request, handed to an access provider that keeps an audit log."""
import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient

from backend import access, audit
from backend.api.middleware.auth import acting_user, verify_api_key


class Audited:
    """A provider with its own keys ("k-alice", "k-guest"), one partition per requested space, and an audit log."""
    events = []

    def authenticate(self, key):
        return {"k-alice": {"user_id": "alice", "role": "spaces", "spaces": True},
                "k-guest": {"user_id": "guest", "role": "spaces", "spaces": True}}.get(key)

    def partition(self, principal, requested_user_id=None, write=False):
        if principal["user_id"] == "guest" and write:
            raise HTTPException(status_code=403, detail="read only")
        return f"part_{requested_user_id or 'own'}"

    def readable(self, principal, requested_user_id=None):
        return ["part_own"]

    def scoped(self, principal):
        return True

    def audit(self, event):
        Audited.events.append(event)


@pytest.fixture
def client(monkeypatch):
    Audited.events = []
    access._cache.update(spec="test", provider=Audited())
    monkeypatch.setattr(access, "provider", lambda: access._cache["provider"])
    app = FastAPI()
    app.add_middleware(audit.AuditMiddleware)

    @app.post("/memory/{memory_id}")
    def write(memory_id: int, space: str = None, auth=Depends(verify_api_key)):
        acting_user(auth, space, write=True)
        audit.note(memory_ids=memory_id)
        return {"ok": True, "writer": access.writer(auth, "claimed-name")}

    @app.get("/read")
    def read(auth=Depends(verify_api_key)):
        acting_user(auth)
        audit.note(memory_ids=[1, 2], count=2)
        return {"ok": True}
    yield TestClient(app)
    access._cache.update(spec=None, provider=None)


def test_a_write_is_one_event_with_who_where_and_what(client):
    r = client.post("/memory/7", params={"space": "sp_backend"}, headers={"X-API-Key": "k-alice"})
    assert r.status_code == 200 and r.json()["writer"] == "alice"     # the key's principal, not the claimed name
    (ev,) = Audited.events
    assert ev["path"] == "/memory/{memory_id}" and ev["method"] == "POST" and ev["status"] == 200
    assert ev["principal"]["user_id"] == "alice" and ev["key_prefix"] == "k-alice"
    assert ev["requested"] == ["sp_backend"] and ev["partitions"] == ["part_sp_backend"] and ev["memory_ids"] == [7]


def test_refusals_are_audited_too(client):
    assert client.post("/memory/7", params={"space": "sp_backend"}, headers={"X-API-Key": "k-guest"}).status_code == 403
    assert client.get("/read", headers={"X-API-Key": "nope"}).status_code == 403
    assert client.get("/read").status_code == 401
    denied, unknown, missing = Audited.events
    assert denied["status"] == 403 and denied["principal"]["user_id"] == "guest" and denied["requested"] == ["sp_backend"]
    assert denied["partitions"] == []                                  # nothing was granted
    assert unknown["status"] == 403 and unknown["principal"] is None and unknown["key_prefix"] == "nope"
    assert missing["status"] == 401 and missing["principal"] is None


def test_reads_log_ids_and_counts_never_the_question(client):
    client.get("/read", headers={"X-API-Key": "k-alice"})
    (ev,) = Audited.events
    assert ev["memory_ids"] == [1, 2] and ev["count"] == 2 and "query" not in ev


def test_no_audit_without_a_provider_that_keeps_one(monkeypatch):
    access._cache.update(spec=None, provider=None)
    app = FastAPI()
    app.add_middleware(audit.AuditMiddleware)
    seen = []

    @app.get("/x")
    def x():
        audit.note(memory_ids=1)   # outside an audited request: a no-op
        seen.append(True)
        return {}
    assert TestClient(app).get("/x").status_code == 200 and seen


def test_a_failing_audit_never_fails_the_request(client, monkeypatch):
    monkeypatch.setattr(Audited, "audit", lambda self, ev: 1 / 0)
    assert client.get("/read", headers={"X-API-Key": "k-alice"}).status_code == 200


def test_writer_for_recallic_keys_stays_the_label():
    access._cache.update(spec=None, provider=None)
    assert access.writer({"user_id": "u1", "role": "user"}, "my-agent") == "my-agent"


# -- access.audit_required: nothing goes through unlogged -------------------------------------------------------------

def test_strict_mode_refuses_when_the_log_cannot_be_written(client, monkeypatch):
    monkeypatch.setenv("RECALLIC_AUDIT_REQUIRED", "1")
    monkeypatch.setattr(Audited, "audit_ready", lambda self: False, raising=False)
    ran = []
    monkeypatch.setattr(Audited, "partition", lambda self, *a, **k: ran.append(1) or "part_own")
    r = client.post("/memory/7", headers={"X-API-Key": "k-alice"})
    assert r.status_code == 503 and "audit" in r.json()["detail"]
    assert ran == [] and Audited.events == []          # the endpoint never ran


def test_strict_mode_replaces_the_response_when_the_row_fails(client, monkeypatch):
    monkeypatch.setenv("RECALLIC_AUDIT_REQUIRED", "1")
    monkeypatch.setattr(Audited, "audit", lambda self, ev: 1 / 0)
    r = client.get("/read", headers={"X-API-Key": "k-alice"})
    assert r.status_code == 503 and "audit log" in r.json()["detail"]


def test_strict_mode_passes_when_the_row_is_written(client, monkeypatch):
    monkeypatch.setenv("RECALLIC_AUDIT_REQUIRED", "1")
    monkeypatch.setattr(Audited, "audit_ready", lambda self: True, raising=False)
    assert client.get("/read", headers={"X-API-Key": "k-alice"}).status_code == 200
    (ev,) = Audited.events
    assert ev["status"] == 200 and ev["memory_ids"] == [1, 2]


def test_strict_mode_without_an_audit_log_refuses_everything(monkeypatch):
    monkeypatch.setenv("RECALLIC_AUDIT_REQUIRED", "1")
    access._cache.update(spec=None, provider=None)
    app = FastAPI()
    app.add_middleware(audit.AuditMiddleware)

    @app.get("/x")
    def x():
        return {}
    assert TestClient(app).get("/x").status_code == 503


def test_default_mode_is_lenient(monkeypatch):
    monkeypatch.delenv("RECALLIC_AUDIT_REQUIRED", raising=False)
    assert audit.required() is False
