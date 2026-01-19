### Agent Fundamentals Exercise (60 minutes)

You are implementing a minimal **tool-using agent loop**. This exercise is intentionally small and **offline**: we provide a fake model client in tests that emits deterministic `tool_use` blocks.

### Goal

Implement:
- **A message protocol** (messages + content blocks)
- **An agent loop** that:
  - sends a conversation to a model client
  - executes tool calls when requested
  - feeds tool results back to the model
  - stops at the right time

### Constraints

- **Timebox**: 60 minutes
- **No network calls**: your solution must pass tests without API keys.
- **Focus**: correctness + clarity over extra features.
- **Do not change the tests**.

### What you need to implement

Open `agent_exercise.py` and implement the TODOs.

You must support this protocol (Python dicts; no external framework required):

- **Message**
  - `{"role": "user" | "assistant", "content": [ContentBlock, ...]}`

- **ContentBlock** (one of)
  - **Text**: `{"type": "text", "text": str}`
  - **Tool use**: `{"type": "tool_use", "id": str, "name": str, "input": dict}`
  - **Tool result**: `{"type": "tool_result", "tool_use_id": str, "content": str, "is_error": bool}`

Tools are registered with:
- `name: str`
- `description: str`
- `input_schema: dict` (JSON schema-like dict, opaque to your code; just pass through)
- `function(input: dict) -> tuple[str, str | None]` returning `(result, error)` where `error is None` means success.

### Agent behavior requirements

Implement `Agent.run_turn(conversation, user_text)`:
- Append the user message (single `text` block) to `conversation`
- Call the model client with:
  - `messages=conversation`
  - `tools=[{"name","description","input_schema"}, ...]` in the same order as registered
- Append the assistant message returned by the model to `conversation`
- If the assistant message contains **any** `tool_use` blocks:
  - execute each tool in order
  - create a `tool_result` block for each tool call
  - append a new **user** message whose `content` is the list of tool results
  - call the model again (repeat until no `tool_use` blocks are returned)
- Return the updated `conversation`

Error handling:
- If a tool name is unknown, return a `tool_result` with `is_error=True` and content `"tool not found"`.
- If a tool function returns a non-`None` error, set `is_error=True` and `content=error`.
- If a tool function raises an exception, catch it and return `is_error=True` with `content=str(exc)`.

Stop condition:
- Stop tool-chaining when the latest assistant message contains **no** `tool_use` blocks.

### How we score

- **Protocol correctness (40%)**: message/content shapes, tool_result wiring, ordering.
- **Loop correctness (40%)**: repeat-until-no-tools, no duplicate user reads, no infinite loop in test scenarios.
- **Code quality (20%)**: small functions, readable names, minimal complexity, good typing (optional).

### Running

If you have `pytest` installed:

```bash
pytest -q
```

