from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from recallic_client import store


class StoreMemoryTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        content = str(tool_parameters.get("content") or "").strip()
        if not content:
            raise ValueError("content is required.")
        user_id = str(tool_parameters.get("user_id") or "").strip() or self.runtime.user_id
        if not user_id:
            raise ValueError("user_id is required: no user_id was given and Dify passed no user.")
        data = store(self.runtime.credentials, content, user_id=user_id,
                     agent_id=tool_parameters.get("agent_id") or None)
        status = data.get("status")
        if status == "stored":
            text = "Saved."
        elif status == "skipped_duplicate":
            text = "Already saved; not stored again."
        else:
            text = f"Not saved ({status})."
        result = {"status": status, "memory_id": data.get("memory_id"),
                  "conflicts": data.get("conflicts") or []}
        yield self.create_text_message(text)
        yield self.create_json_message(result)
