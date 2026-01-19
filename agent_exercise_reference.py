from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Iterable


ContentBlock = dict[str, Any]
Message = dict[str, Any]

ToolFn = Callable[[dict[str, Any]], tuple[str, str | None]]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    input_schema: dict[str, Any]
    function: ToolFn


class Agent:
    def __init__(self, client: Any, tools: Iterable[ToolDefinition], *, model: str = "fake-model", max_tokens: int = 256):
        self.client = client
        self.tools = list(tools)
        self.model = model
        self.max_tokens = max_tokens

    def _tool_specs(self) -> list[dict[str, Any]]:
        return [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in self.tools]

    def _execute_tool_use(self, tool_use: ContentBlock) -> ContentBlock:
        tool_id = tool_use.get("id")
        name = tool_use.get("name")
        input_dict = tool_use.get("input", {})

        tool = next((t for t in self.tools if t.name == name), None)
        if tool is None:
            return {"type": "tool_result", "tool_use_id": tool_id, "content": "tool not found", "is_error": True}

        try:
            result, error = tool.function(input_dict)
            if error is not None:
                return {"type": "tool_result", "tool_use_id": tool_id, "content": error, "is_error": True}
            return {"type": "tool_result", "tool_use_id": tool_id, "content": result, "is_error": False}
        except Exception as exc:
            return {"type": "tool_result", "tool_use_id": tool_id, "content": str(exc), "is_error": True}

    def _call_model(self, conversation: list[Message]) -> list[ContentBlock]:
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=conversation,
            tools=self._tool_specs(),
        )
        return list(resp.content)

    @staticmethod
    def _tool_uses(blocks: list[ContentBlock]) -> list[ContentBlock]:
        return [b for b in blocks if b.get("type") == "tool_use"]

    def run_turn(self, conversation: list[Message], user_text: str) -> list[Message]:
        conversation.append({"role": "user", "content": [{"type": "text", "text": user_text}]})

        while True:
            assistant_blocks = self._call_model(conversation)
            conversation.append({"role": "assistant", "content": assistant_blocks})

            tool_uses = self._tool_uses(assistant_blocks)
            if not tool_uses:
                return conversation

            tool_results = [self._execute_tool_use(tu) for tu in tool_uses]
            conversation.append({"role": "user", "content": tool_results})

