from __future__ import annotations

import json

import pytest

from agent_exercise import Agent, ToolDefinition
from tests.fakes import FakeClient


def _text(s: str):
    return {"type": "text", "text": s}


def _tool_use(tid: str, name: str, input_dict: dict):
    return {"type": "tool_use", "id": tid, "name": name, "input": input_dict}


def _tool_result(tid: str, content: str, is_error: bool):
    return {"type": "tool_result", "tool_use_id": tid, "content": content, "is_error": is_error}


def test_happy_path_tool_then_answer():
    # Model: call tool -> then answer after seeing tool_result
    client = FakeClient(
        scripted_contents=[
            [_tool_use("t1", "echo", {"text": "hi"})],
            [_text("done")],
        ]
    )

    def echo_tool(inp: dict):
        return f"echo:{inp['text']}", None

    tools = [
        ToolDefinition(
            name="echo",
            description="Echo input text",
            input_schema={"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
            function=echo_tool,
        )
    ]
    agent = Agent(client, tools)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "start")

    # Conversation should include: user -> assistant(tool_use) -> user(tool_result) -> assistant(text)
    assert [m["role"] for m in conv] == ["user", "assistant", "user", "assistant"]
    assert conv[0]["content"] == [_text("start")]
    assert conv[1]["content"][0]["type"] == "tool_use"
    assert conv[2]["content"] == [_tool_result("t1", "echo:hi", False)]
    assert conv[3]["content"] == [_text("done")]

    # Model was called twice with tools passed through
    assert len(client.messages.calls) == 2
    assert client.messages.calls[0]["tools"][0]["name"] == "echo"


def test_unknown_tool_name_returns_tool_not_found():
    client = FakeClient(scripted_contents=[[_tool_use("t1", "nope", {"x": 1})], [_text("ok")]])
    agent = Agent(client, tools=[])

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")

    assert conv[2]["role"] == "user"
    assert conv[2]["content"] == [_tool_result("t1", "tool not found", True)]


def test_tool_returns_error_sets_is_error_true():
    client = FakeClient(scripted_contents=[[_tool_use("t1", "fail", {"x": 1})], [_text("recovered")]])

    def fail_tool(inp: dict):
        return "", "bad input"

    agent = Agent(
        client,
        tools=[
            ToolDefinition(
                name="fail",
                description="Always fails",
                input_schema={"type": "object"},
                function=fail_tool,
            )
        ],
    )

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")
    assert conv[2]["content"] == [_tool_result("t1", "bad input", True)]
    assert conv[-1]["content"] == [_text("recovered")]


def test_tool_exception_is_caught_and_reported():
    client = FakeClient(scripted_contents=[[_tool_use("t1", "boom", {"x": 1})], [_text("handled")]])

    def boom(inp: dict):
        raise ValueError("kaboom")

    agent = Agent(
        client,
        tools=[
            ToolDefinition(
                name="boom",
                description="Throws",
                input_schema={"type": "object"},
                function=boom,
            )
        ],
    )

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")
    assert conv[2]["content"] == [_tool_result("t1", "kaboom", True)]


def test_multiple_tool_uses_in_one_assistant_message_are_all_executed_in_order():
    client = FakeClient(
        scripted_contents=[
            [_tool_use("t1", "echo", {"text": "a"}), _tool_use("t2", "echo", {"text": "b"})],
            [_text("done")],
        ]
    )

    def echo(inp: dict):
        return inp["text"], None

    agent = Agent(
        client,
        tools=[
            ToolDefinition(
                name="echo",
                description="Echo",
                input_schema={"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
                function=echo,
            )
        ],
    )

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")

    assert conv[2]["content"] == [
        _tool_result("t1", "a", False),
        _tool_result("t2", "b", False),
    ]

