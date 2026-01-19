from __future__ import annotations

import pytest

from agent_exercise import Agent
from tests.fakes import FakeClient


# Tools are passed as tuples: (name, description, input_schema, function)
# where function(input: dict) -> tuple[str, str | None] returns (result, error)
# Candidates must support this format.


def _text(s: str):
    return {"type": "text", "text": s}


def _tool_use(tid: str, name: str, input_dict: dict):
    return {"type": "tool_use", "id": tid, "name": name, "input": input_dict}


def _tool_result(tid: str, content: str, is_error: bool):
    return {"type": "tool_result", "tool_use_id": tid, "content": content, "is_error": is_error}


def test_happy_path_tool_then_answer():
    """Model calls a tool, receives result, then answers."""
    client = FakeClient(
        scripted_contents=[
            [_tool_use("t1", "echo", {"text": "hi"})],
            [_text("done")],
        ]
    )

    def echo_tool(inp: dict):
        return f"echo:{inp['text']}", None

    tools = [
        ("echo", "Echo input text", {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}, echo_tool),
    ]
    agent = Agent(client, tools)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "start")

    # Conversation: user -> assistant(tool_use) -> user(tool_result) -> assistant(text)
    assert [m["role"] for m in conv] == ["user", "assistant", "user", "assistant"]
    assert conv[0]["content"] == [_text("start")]
    assert conv[1]["content"][0]["type"] == "tool_use"
    assert conv[2]["content"] == [_tool_result("t1", "echo:hi", False)]
    assert conv[3]["content"] == [_text("done")]

    # Model was called twice with tools passed through
    assert len(client.messages.calls) == 2
    assert client.messages.calls[0]["tools"][0]["name"] == "echo"


def test_unknown_tool_name_returns_tool_not_found():
    """Unknown tool name should return is_error=True with 'tool not found'."""
    client = FakeClient(scripted_contents=[[_tool_use("t1", "nope", {"x": 1})], [_text("ok")]])
    agent = Agent(client, tools=[])

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")

    assert conv[2]["role"] == "user"
    assert conv[2]["content"] == [_tool_result("t1", "tool not found", True)]


def test_tool_returns_error_sets_is_error_true():
    """Tool returning an error string should set is_error=True."""
    client = FakeClient(scripted_contents=[[_tool_use("t1", "fail", {"x": 1})], [_text("recovered")]])

    def fail_tool(inp: dict):
        return "", "bad input"

    tools = [
        ("fail", "Always fails", {"type": "object"}, fail_tool),
    ]
    agent = Agent(client, tools)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")
    assert conv[2]["content"] == [_tool_result("t1", "bad input", True)]
    assert conv[-1]["content"] == [_text("recovered")]


def test_tool_exception_is_caught_and_reported():
    """Tool raising an exception should be caught and reported as error."""
    client = FakeClient(scripted_contents=[[_tool_use("t1", "boom", {"x": 1})], [_text("handled")]])

    def boom(inp: dict):
        raise ValueError("kaboom")

    tools = [
        ("boom", "Throws", {"type": "object"}, boom),
    ]
    agent = Agent(client, tools)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")
    assert conv[2]["content"] == [_tool_result("t1", "kaboom", True)]


def test_multiple_tool_uses_in_one_assistant_message_are_all_executed_in_order():
    """Multiple tool_use blocks in one message should all be executed in order."""
    client = FakeClient(
        scripted_contents=[
            [_tool_use("t1", "echo", {"text": "a"}), _tool_use("t2", "echo", {"text": "b"})],
            [_text("done")],
        ]
    )

    def echo(inp: dict):
        return inp["text"], None

    tools = [
        ("echo", "Echo", {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}, echo),
    ]
    agent = Agent(client, tools)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")

    assert conv[2]["content"] == [
        _tool_result("t1", "a", False),
        _tool_result("t2", "b", False),
    ]


def test_context_compaction_limits_messages_sent_to_model():
    """Agent must not send more than max_context_messages to the model."""
    # Create a long chain: model keeps calling tools, building up conversation
    # With max_context_messages=4, we should never send more than 4 messages to model
    client = FakeClient(
        scripted_contents=[
            [_tool_use("t1", "count", {})],
            [_tool_use("t2", "count", {})],
            [_tool_use("t3", "count", {})],
            [_tool_use("t4", "count", {})],
            [_tool_use("t5", "count", {})],
            [_text("done")],
        ]
    )

    call_count = 0
    def count_tool(inp: dict):
        nonlocal call_count
        call_count += 1
        return str(call_count), None

    tools = [
        ("count", "Returns incrementing count", {"type": "object"}, count_tool),
    ]
    agent = Agent(client, tools, max_context_messages=4)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "start counting")

    # Verify compaction: no model call should have received more than 4 messages
    for call in client.messages.calls:
        assert len(call["messages"]) <= 4, (
            f"Model received {len(call['messages'])} messages, max allowed is 4"
        )

    # But the returned conversation can be longer (it's the full history)
    # The agent just compacts what it sends to the model
    assert call_count == 5  # All 5 tool calls should have executed


def test_context_compaction_preserves_recent_messages():
    """Compacted context should preserve the most recent messages."""
    client = FakeClient(
        scripted_contents=[
            [_tool_use("t1", "echo", {"text": "first"})],
            [_tool_use("t2", "echo", {"text": "second"})],
            [_tool_use("t3", "echo", {"text": "third"})],
            [_text("done")],
        ]
    )

    def echo(inp: dict):
        return inp["text"], None

    tools = [
        ("echo", "Echo", {"type": "object"}, echo),
    ]
    agent = Agent(client, tools, max_context_messages=4)

    conv: list[dict] = []
    conv = agent.run_turn(conv, "go")

    # The last model call should include the most recent tool result
    last_call = client.messages.calls[-1]
    last_messages = last_call["messages"]

    # Find if "third" appears in the last call's messages (it should, as most recent)
    messages_str = str(last_messages)
    assert "third" in messages_str, "Most recent context should be preserved"
