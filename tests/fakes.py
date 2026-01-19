from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class FakeResponse:
    content: list[dict[str, Any]]


class FakeMessagesAPI:
    def __init__(self, scripted_contents: list[list[dict[str, Any]]]):
        self._scripted = list(scripted_contents)
        self.calls: list[dict[str, Any]] = []

    def create(self, *, model: str, max_tokens: int, messages: list[dict[str, Any]], tools: list[dict[str, Any]]):
        # Record call for assertions
        self.calls.append(
            {
                "model": model,
                "max_tokens": max_tokens,
                "messages": messages,
                "tools": tools,
            }
        )

        if not self._scripted:
            raise RuntimeError("FakeMessagesAPI: no more scripted responses")
        return FakeResponse(content=self._scripted.pop(0))


class FakeClient:
    def __init__(self, scripted_contents: list[list[dict[str, Any]]]):
        self.messages = FakeMessagesAPI(scripted_contents)

