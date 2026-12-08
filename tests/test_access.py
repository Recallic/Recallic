import pytest
from fastapi import HTTPException

from backend import access
from backend.api.middleware.auth import acting_user

USER = {"user_id": "alice", "role": "user"}
SERVICE = {"user_id": "svc", "role": "service"}


@pytest.fixture(autouse=True)
def fresh_provider():
    access._cache.update(spec=None, provider=None)
    yield
    access._cache.update(spec=None, provider=None)


def test_default_provider_is_todays_rule():
    assert acting_user(USER) == "alice"
    assert acting_user(USER, "alice", write=True) == "alice"
    with pytest.raises(HTTPException) as e:
        acting_user(USER, "bob")
    assert e.value.status_code == 403
    assert acting_user(SERVICE, "bob", write=True) == "bob"
    assert access.provider().readable(USER) == ["alice"]


class TeamSpace:
    """A stand-in for Recallic Spaces: everyone in the 'team' role shares one partition; writes are logged."""
    writes = []

    def partition(self, principal, requested_user_id=None, write=False):
        if write:
            TeamSpace.writes.append(principal["user_id"])
        if principal.get("role") == "guest" and write:
            raise HTTPException(status_code=403, detail="guests read only")
        return "sp_team"

    def readable(self, principal, requested_user_id=None):
        return ["sp_team"]


def test_configured_provider_is_loaded_and_decides(monkeypatch):
    from backend import settings
    real_get = settings.get
    monkeypatch.setattr(settings, "get", lambda key, default=None: {"provider": "tests.test_access:TeamSpace"}
                        if key == "access" else real_get(key, default))
    loaded = access.provider()  # imported by module path, so it may be a second copy of this test module's class
    assert type(loaded).__name__ == "TeamSpace"
    type(loaded).writes.clear()
    assert acting_user(USER, write=True) == "sp_team"
    assert acting_user({"user_id": "bob", "role": "user"}) == "sp_team"
    assert type(loaded).writes == ["alice"]  # only the write asked with write=True
    with pytest.raises(HTTPException):
        acting_user({"user_id": "g1", "role": "guest"}, write=True)


def test_provider_from_the_environment_overrides_the_setting(monkeypatch):
    # dogfooding finding 5 (6 Dec 2026): plugging in Recallic Spaces needed a copy of config.yaml
    monkeypatch.setenv("RECALLIC_ACCESS_PROVIDER", "tests.test_access:TeamSpace")
    assert type(access.provider()).__name__ == "TeamSpace"
    monkeypatch.setenv("RECALLIC_ACCESS_PROVIDER", "")
    assert isinstance(access.provider(), access.DefaultAccess)  # empty: the setting (unset here) decides


def test_bad_provider_setting_fails_loudly(monkeypatch):
    from backend import settings
    real_get = settings.get
    monkeypatch.setattr(settings, "get", lambda key, default=None: {"provider": "no_colon_here"}
                        if key == "access" else real_get(key, default))
    with pytest.raises(RuntimeError):
        access.provider()


def test_two_users_share_a_space_through_the_api(client, api_keys, monkeypatch):
    monkeypatch.setattr(access, "provider", lambda: TeamSpace())
    r = client.post("/memory/store", json={"content": "The team chose PostgreSQL for orders."},
                    headers=api_keys["alice"])
    assert r.status_code == 200
    r = client.post("/memory/recall", json={"query": "Which database did the team choose for orders?",
                                            "keep_on_decline": True}, headers=api_keys["bob"])
    assert r.status_code == 200
    assert any("PostgreSQL" in m["content"] for m in r.json()["data"]["memories"])


class KeyedSpace(TeamSpace):
    """A provider with its own keys, as Recallic Spaces has."""

    def authenticate(self, key):
        return {"user_id": "pr_agent1", "role": "spaces"} if key == "rs_test-key" else None


def test_provider_keys_are_accepted_and_unknown_keys_still_refused(client, api_keys, monkeypatch):
    monkeypatch.setattr(access, "provider", lambda: KeyedSpace())
    h = {"X-API-Key": "rs_test-key"}
    assert client.post("/memory/store", json={"content": "Deploys need two approvals."}, headers=h).status_code == 200
    r = client.post("/memory/recall", json={"query": "How many approvals do deploys need?", "keep_on_decline": True},
                    headers=api_keys["alice"])
    assert any("two approvals" in m["content"] for m in r.json()["data"]["memories"])  # same space via TeamSpace
    assert client.post("/memory/recall", json={"query": "x"}, headers={"X-API-Key": "rs_wrong"}).status_code == 403


def test_recall_across_partitions_ranks_them_together(client, api_keys):
    from backend.api.deps import get_memory_manager
    mm = get_memory_manager()
    mm.store("space_a", "The checkout page uses the Stripe payment element.")
    mm.store("space_b", "The payments API retries a failed charge twice.")
    mm.store("space_c", "The payments API is secret and must never be seen.")
    out = mm.retrieve("space_a", "How do payments work on checkout and in the API?", limit=10, keep_on_decline=True,
                      partitions=["space_a", "space_b"])
    texts = {m["content"]: m.get("user_id") for m in out["memories"]}
    assert texts.get("The checkout page uses the Stripe payment element.") == "space_a"
    assert texts.get("The payments API retries a failed charge twice.") == "space_b"
    assert "The payments API is secret and must never be seen." not in texts  # space_c was not asked for
    alone = mm.retrieve("space_a", "How does the payments API retry?", limit=10, keep_on_decline=True)
    assert all(m.get("user_id") == "space_a" for m in alone["memories"])  # no partitions: one partition, as before


def test_default_provider_adds_no_routes():
    assert access.provider_routers() == []


class SessionSpace(TeamSpace):
    """A provider that also signs requests in without a key (as Recallic Spaces does with its session cookie)."""

    def authenticate_request(self, request):
        if request.cookies.get("session") == "good":
            return {"user_id": "pr_person1", "role": "spaces", "key_prefix": "session"}
        return None


def test_provider_may_sign_in_a_request_without_a_key(client, api_keys, monkeypatch):
    monkeypatch.setattr(access, "provider", lambda: SessionSpace())
    try:
        client.cookies.set("session", "good")
        assert client.post("/memory/store", json={"content": "Standup is at 10."}).status_code == 200
        monkeypatch.setattr(access, "provider", lambda: TeamSpace())  # a provider without the hook: as before
        assert client.post("/memory/recall", json={"query": "x"}).status_code == 401
        monkeypatch.setattr(access, "provider", lambda: SessionSpace())
        client.cookies.set("session", "bad")
        r = client.post("/memory/recall", json={"query": "x"})
        assert r.status_code == 401 and "API key missing" in r.json()["detail"]
    finally:
        client.cookies.clear()
