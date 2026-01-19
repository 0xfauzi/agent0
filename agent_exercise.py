from __future__ import annotations

from typing import Any


class Agent:
    """
    Tool-using agent.

    Implement this class according to EXERCISE.md.

    The model client interface:
        response = client.messages.create(
            model=str,
            max_tokens=int,
            messages=[...],
            tools=[...]
        )
        # response.content is a list of content blocks

    You must design:
    - How tools are represented (the structure passed to __init__)
    - How to look up and execute tools
    - Context compaction when conversation exceeds max_context_messages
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
        raise NotImplementedError

    def run_turn(self, conversation: list[dict], user_text: str) -> list[dict]:
        """
        Run one user turn, including any tool chaining, and return the updated conversation.
        """
        raise NotImplementedError
