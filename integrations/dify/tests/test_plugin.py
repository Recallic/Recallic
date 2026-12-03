"""
Tests against a running Recallic server.

    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests

Skipped when RECALLIC_SERVICE_KEY is not set. The manifest checks run without a server.
"""
import os
import sys
import uuid
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dify_plugin.core.entities.plugin.setup import PluginConfiguration  # noqa: E402
from dify_plugin.entities.tool import ToolProviderConfiguration  # noqa: E402
from dify_plugin.errors.tool import ToolProviderCredentialValidationError  # noqa: E402

from provider.recallic import RecallicProvider  # noqa: E402
from recallic_client import NO_RECORD, NOT_SURE, VALIDITY, summarize_recall  # noqa: E402
from tools.recall_memory import RecallMemoryTool  # noqa: E402
from tools.store_memory import StoreMemoryTool  # noqa: E402

URL = os.environ.get("RECALLIC_URL", "http://127.0.0.1:8000")
KEY = os.environ.get("RECALLIC_SERVICE_KEY")
live = pytest.mark.skipif(not KEY, reason="set RECALLIC_SERVICE_KEY to a service key")


def creds():
    return {"recallic_url": URL, "api_key": KEY}


def run(tool, **params):
    messages = list(tool.invoke(params))
    text = next(m.message.text for m in messages if m.type.value == "text")
    data = next(m.message.json_object for m in messages if m.type.value == "json")
    return text, data


def test_manifest_and_provider_yaml_load(monkeypatch):
    monkeypatch.chdir(ROOT)
    manifest = yaml.safe_load((ROOT / "manifest.yaml").read_text())
    PluginConfiguration(**manifest)
    assert manifest["privacy"] == "PRIVACY.md" and (ROOT / "PRIVACY.md").exists()
    assert (ROOT / "_assets" / manifest["icon"]).exists()
    provider = ToolProviderConfiguration(**yaml.safe_load((ROOT / "provider/recallic.yaml").read_text()))
    assert [t.identity.name for t in provider.tools] == ["recall_memory", "store_memory"]
    assert {c.name: c.type.value for c in provider.credentials_schema} == {
        "recallic_url": "text-input", "api_key": "secret-input"}


@live
def test_valid_credentials_pass():
    RecallicProvider().validate_credentials(creds())


@live
@pytest.mark.parametrize("bad", [{"api_key": "not-a-real-key"}, {"api_key": ""},
                                 {"recallic_url": "http://127.0.0.1:9"}, {"recallic_url": "ftp://x"}])
def test_bad_credentials_fail(bad):
    with pytest.raises(ToolProviderCredentialValidationError) as e:
        RecallicProvider().validate_credentials({**creds(), **bad})
    assert KEY not in str(e.value)


@live
def test_store_then_recall_and_other_user_has_no_record():
    alice = f"dify-test-{uuid.uuid4().hex[:10]}"
    bob = f"dify-test-{uuid.uuid4().hex[:10]}"
    store = StoreMemoryTool.from_credentials(creds())
    recall = RecallMemoryTool.from_credentials(creds())

    text, data = run(store, content="I moved to Lisbon in March.", user_id=alice)
    assert text == "Saved." and data["status"] == "stored" and data["memory_id"]

    text, data = run(recall, query="Where did I move?", user_id=alice, limit=3)
    assert data["status"] == "CONSISTENT" and data["found"]
    assert "Lisbon" in text
    assert any("Lisbon" in m["content"] for m in data["memories"])

    text, data = run(recall, query="Where did I move?", user_id=bob)
    assert text == NO_RECORD
    assert data["found"] is False and data["memories"] == [] and data["status"] != "CONSISTENT"


@live
def test_user_id_defaults_to_dify_user():
    user = f"dify-test-{uuid.uuid4().hex[:10]}"
    store = StoreMemoryTool.from_credentials(creds(), user_id=user)
    recall = RecallMemoryTool.from_credentials(creds(), user_id=user)
    assert run(store, content="My sister's name is Priya.")[0] == "Saved."
    text, data = run(recall, query="What is my sister's name?", mode="balanced")
    assert data["found"] and "Priya" in text
    # the same question for an explicit, different user finds nothing
    text, _ = run(recall, query="What is my sister's name?", user_id=user + "-other")
    assert text == NO_RECORD


@live
def test_duplicate_store_is_reported():
    user = f"dify-test-{uuid.uuid4().hex[:10]}"
    store = StoreMemoryTool.from_credentials(creds())
    run(store, content="I am allergic to peanuts.", user_id=user)
    text, data = run(store, content="I am allergic to peanuts.", user_id=user)
    assert data["status"] == "skipped_duplicate" and text.startswith("Already saved")


def test_summarize_recall_keeps_declined_memories_with_a_not_sure_note():
    mems = [{"id": 1, "content": "I moved to Lisbon in March.", "timestamp": 1741000000}]
    text, data = summarize_recall({"status": "CONSISTENT", "memories": mems, "answer": {"text": "Lisbon"}})
    assert text.splitlines() == ["Answer: Lisbon", "Stored memories:", VALIDITY, "- [03 Mar 2025] I moved to Lisbon in March."]
    assert data["found"] is True and "message" not in data

    text, data = summarize_recall({"status": "ABSTAINED", "memories": mems, "answer": {"text": "Lisbon"}})
    assert "- [03 Mar 2025] I moved to Lisbon in March." in text and text.endswith(NOT_SURE)
    assert not text.startswith("Answer:")
    assert data["found"] is False and data["memories"][0]["content"] == "I moved to Lisbon in March."
    assert data["message"] == NOT_SURE

    text, data = summarize_recall({"status": "ABSTAINED", "memories": []})
    assert text == NO_RECORD and data["found"] is False and data["memories"] == []


def test_recall_sends_keep_on_decline(monkeypatch):
    import recallic_client
    sent = []
    monkeypatch.setattr(recallic_client, "request", lambda creds, method, path, body=None, params=None: sent.append(body) or {})
    recallic_client.recall({}, "q", user_id="u")
    recallic_client.recall({}, "q", user_id="u", keep_on_decline=False)
    assert [b["keep_on_decline"] for b in sent] == [True, False]


def test_unreachable_server_error_hides_url_credentials():
    """A URL carrying a user:password@ part or a query must not appear in the error with them."""
    import recallic_client
    creds = {"recallic_url": "http://admin:s3cr3t@127.0.0.1:9/base?token=abc", "api_key": "rx_test_not_a_key"}
    with pytest.raises(recallic_client.RecallicError) as err:
        recallic_client.request(creds, "GET", "/memory/stats")
    msg = str(err.value)
    assert "http://127.0.0.1:9/base" in msg
    for secret in ("admin", "s3cr3t", "token=abc", "rx_test_not_a_key"):
        assert secret not in msg
