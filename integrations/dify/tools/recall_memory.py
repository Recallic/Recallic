from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from recallic_client import recall, summarize_recall


class RecallMemoryTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        query = str(tool_parameters.get("query") or "").strip()
        if not query:
            raise ValueError("query is required.")
        user_id = str(tool_parameters.get("user_id") or "").strip() or self.runtime.user_id
        if not user_id:
            raise ValueError("user_id is required: no user_id was given and Dify passed no user.")
        limit = tool_parameters.get("limit")
        data = recall(self.runtime.credentials, query, user_id=user_id,
                      agent_id=tool_parameters.get("agent_id") or None,
                      mode=tool_parameters.get("mode") or None,
                      limit=int(limit) if limit not in (None, "") else None)
        text, result = summarize_recall(data)
        yield self.create_text_message(text)
        yield self.create_json_message(result)
