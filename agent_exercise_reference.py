from __future__ import annotations

from typing import Any, Callable


ContentBlock = dict[str, Any]
Message = dict[str, Any]
ToolFn = Callable[[dict[str, Any]], tuple[str, str | None]]


class Tool:
    """Internal representation of a tool."""

    def __init__(self, name: str, description: str, input_schema: dict[str, Any], function: ToolFn):
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.function = function

    def to_spec(self) -> dict[str, Any]:
        return {"name": self.name, "description": self.description, "input_schema": self.input_schema}


class Agent:
    """
    Tool-using agent with context compaction.

    Tools are passed as tuples: (name, description, input_schema, function)
    where function(input: dict) -> tuple[str, str | None] returns (result, error).
    """

    def __init__(
        self,
        client: Any,
        tools,
        *,
        model: str = "fake-model",
        max_tokens: int = 256,
        max_context_messages: int = 10,
    ):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens
        self.max_context_messages = max_context_messages

        # Convert tuples to internal Tool objects, store in dict for O(1) lookup
        self._tools: dict[str, Tool] = {}
        for tool_tuple in tools:
            name, description, input_schema, function = tool_tuple
            self._tools[name] = Tool(name, description, input_schema, function)

    def _tool_specs(self) -> list[dict[str, Any]]:
        """Return tool specs for the model call."""
        return [tool.to_spec() for tool in self._tools.values()]

    def _execute_tool(self, tool_use: ContentBlock) -> ContentBlock:
        """Execute a single tool_use block and return a tool_result block."""
        tool_id = tool_use["id"]
        name = tool_use["name"]
        input_dict = tool_use.get("input", {})

        tool = self._tools.get(name)
        if tool is None:
            return {"type": "tool_result", "tool_use_id": tool_id, "content": "tool not found", "is_error": True}

        try:
            result, error = tool.function(input_dict)
            if error is not None:
                return {"type": "tool_result", "tool_use_id": tool_id, "content": error, "is_error": True}
            return {"type": "tool_result", "tool_use_id": tool_id, "content": result, "is_error": False}
        except Exception as exc:
            return {"type": "tool_result", "tool_use_id": tool_id, "content": str(exc), "is_error": True}

    def _compact(self, messages: list[Message]) -> list[Message]:
        """Compact messages to fit within max_context_messages limit.

        Always returns a new list to avoid reference issues with callers
        that may store the result.
        """
        if len(messages) <= self.max_context_messages:
            return list(messages)  # Return a copy
        # Simple sliding window: keep most recent messages
        return messages[-self.max_context_messages :]

    def _call_model(self, conversation: list[Message]) -> list[ContentBlock]:
        """Call the model with compacted context."""
        compacted = self._compact(conversation)
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=compacted,
            tools=self._tool_specs(),
        )
        return list(resp.content)

    def _has_tool_use(self, blocks: list[ContentBlock]) -> bool:
        """Check if any block is a tool_use."""
        return any(b.get("type") == "tool_use" for b in blocks)

    def _get_tool_uses(self, blocks: list[ContentBlock]) -> list[ContentBlock]:
        """Extract tool_use blocks from content."""
        return [b for b in blocks if b.get("type") == "tool_use"]

    def run_turn(self, conversation: list[Message], user_text: str) -> list[Message]:
        """Run one user turn, including any tool chaining, and return the updated conversation."""
        # Append user message
        conversation.append({"role": "user", "content": [{"type": "text", "text": user_text}]})

        while True:
            # Call model
            assistant_blocks = self._call_model(conversation)
            conversation.append({"role": "assistant", "content": assistant_blocks})

            # Check for tool calls
            tool_uses = self._get_tool_uses(assistant_blocks)
            if not tool_uses:
                return conversation

            # Execute tools and append results
            tool_results = [self._execute_tool(tu) for tu in tool_uses]
            conversation.append({"role": "user", "content": tool_results})
