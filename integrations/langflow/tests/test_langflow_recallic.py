"""
Live tests against a running Recallic:
    RECALLIC_URL=http://127.0.0.1:8000 RECALLIC_SERVICE_KEY=rx_... pytest tests

They build the real Langflow component classes, call their output methods as a flow run does, and check the three
ways Langflow loads them: installed extension, components folder, and pasted custom-component code.
"""
import asyncio
import os
import sys
import uuid
from pathlib import Path

import pytest
from langflow_recallic import DECLINE_NOTE, NOT_SURE_NOTE, RecallicRecallComponent, RecallicSaveComponent
from lfx.schema.message import Message

URL, KEY = os.environ.get("RECALLIC_URL"), os.environ.get("RECALLIC_SERVICE_KEY")
pytestmark = pytest.mark.skipif(not (URL and KEY), reason="needs RECALLIC_URL and RECALLIC_SERVICE_KEY")

PKG = Path(__file__).resolve().parents[1] / "src" / "langflow_recallic"


def _user():
    return f"lf-{uuid.uuid4().hex[:8]}"


def _conn(user, **kw):
    return dict(recallic_user_id=user, recallic_url=URL, api_key=KEY, agent_id="langflow-test", timeout=120, **kw)


def _save(user, text, cls=RecallicSaveComponent):
    return asyncio.run(cls(**_conn(user), message=text).save_message())


def _recall(user, query, cls=RecallicRecallComponent, **kw):
    comp = cls(**_conn(user, **kw), query=query)

    async def both():
        return await comp.recall_message(), await comp.recall_data()

    return asyncio.run(both())


def test_save_recall_and_decline():
    user = _user()
    saved = _save(user, "I moved to Pune in March, and my sister Mira is a pediatrician in Goa.")
    assert isinstance(saved, Message) and saved.text == "Saved."
    assert _save(user, "I moved to Pune in March, and my sister Mira is a pediatrician in Goa.").text \
        == "Already remembered."

    msg, rows = _recall(user, "Which city did I move to?")
    assert isinstance(msg, Message) and "Pune" in msg.text
    assert rows and "Pune" in rows[0].get_text() and rows[0].data["source"] == "recallic"

    msg, rows = _recall(user, "What is my brother's name?", mode="cautious")
    # a decline that still found memories (keep_on_decline) shows them with the "not sure" note
    assert msg.text == DECLINE_NOTE or msg.text.endswith(NOT_SURE_NOTE)
    assert "don't have a record" in msg.text
    assert rows == []  # Memory Data stays empty on a decline

    msg, rows = _recall(user, "What is my brother's name?", mode="cautious", keep_on_decline=False)
    assert msg.text == DECLINE_NOTE and rows == []


def test_users_are_kept_apart():
    a, b = _user(), _user()
    _save(a, "My dog is called Bruno.")
    msg, rows = _recall(b, "What is my dog called?")
    assert "Bruno" not in msg.text and rows == []


def test_empty_inputs_make_no_call():
    assert _save(_user(), "  ").text.startswith("Nothing to store")
    msg, rows = _recall(_user(), "")
    assert msg.text == DECLINE_NOTE and rows == []


def test_works_without_the_sdk(monkeypatch):
    """Pasted into a Langflow that lacks the `recallic` package, the components fall back to plain HTTP."""
    monkeypatch.setitem(sys.modules, "recallic.client", None)  # makes `from recallic.client import ...` fail
    user = _user()
    assert _save(user, "I work at a bakery in Lisbon.").text == "Saved."
    msg, _ = _recall(user, "Where do I work?")
    assert "Lisbon" in msg.text


def test_loads_as_installed_extension_and_components_folder():
    from lfx.extension.loader import discover_inline_bundles, load_extension

    ext = load_extension(PKG)
    assert not ext.errors
    assert {c.class_name for c in ext.components} == {"RecallicRecallComponent", "RecallicSaveComponent"}
    folder = discover_inline_bundles([PKG / "components"])
    assert {c.class_name for r in folder for c in r.components} == {"RecallicRecallComponent",
                                                                    "RecallicSaveComponent"}


def test_pasted_code_builds_and_runs():
    """What Langflow's custom component editor does with pasted code: build the class from source, then run it."""
    from lfx.custom.validate import create_class, extract_class_name

    user = _user()
    classes = {}
    for name in ("recallic_save.py", "recallic_recall.py"):
        code = (PKG / "components" / "recallic" / name).read_text()
        classes[name] = create_class(code, extract_class_name(code))
    assert _save(user, "My favourite tea is masala chai.", cls=classes["recallic_save.py"]).text == "Saved."
    msg, _ = _recall(user, "What is my favourite tea?", cls=classes["recallic_recall.py"])
    assert "masala chai" in msg.text


def test_frontend_node_hides_the_key():
    comp = RecallicRecallComponent(**_conn(_user()), query="x")
    node = comp.to_frontend_node()
    field = node["data"]["node"]["template"]["api_key"]
    assert field["password"] is True
    assert {o["name"] for o in node["data"]["node"]["outputs"]} == {"memories", "memory_data"}
