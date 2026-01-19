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
    """
    Minimal tool-using agent.

    The model client is expected to have:
      client.messages.create(model=..., max_tokens=..., messages=[...], tools=[...]) -> response

    Where response.content is a list of ContentBlock dicts in this exercise protocol.
    """

    def __init__(self, client: Any, tools: Iterable[ToolDefinition], *, model: str = "fake-model", max_tokens: int = 256):
        self.client = client
        self.tools = list(tools)
        self.model = model
        self.max_tokens = max_tokens

    def _tool_specs(self) -> list[dict[str, Any]]:
        """Return tool specs for the model call (name/description/input_schema)."""
        return [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in self.tools
        ]

    def _execute_tool_use(self, tool_use: ContentBlock) -> ContentBlock:
        """
        Execute a single tool_use ContentBlock and return a tool_result ContentBlock.

        tool_use shape:
          {"type":"tool_use","id":str,"name":str,"input":dict}
        """
        # TODO: implement per EXERCISE.md
        raise NotImplementedError

    def _call_model(self, conversation: list[Message]) -> list[ContentBlock]:
        """Call the model client and return the assistant content blocks."""
        # TODO: implement (should use self.model/self.max_tokens, pass messages + tool specs)
        raise NotImplementedError

    def run_turn(self, conversation: list[Message], user_text: str) -> list[Message]:
        """
        Run one user turn, including any tool-chaining, returning the updated conversation.
        """
        # TODO: implement per EXERCISE.md
        raise NotImplementedError

