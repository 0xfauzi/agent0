from __future__ import annotations

from typing import Any


class Agent:
    """Tool-using agent. See EXERCISE.md for requirements."""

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
