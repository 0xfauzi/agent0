### Agent Fundamentals Exercise (60 minutes)

You are implementing a **tool-using agent** from scratch. This exercise is intentionally small and **offline**: we provide a fake model client in tests that emits deterministic responses.

### Goal

Design and implement:
- **A tool registration system** - how tools are defined and made available to the agent
- **An agent loop** that:
  - sends conversations to a model client
  - detects and executes tool calls
  - feeds tool results back to the model
  - stops when appropriate
- **Context compaction** - the agent must limit conversation size

### Constraints

- **Timebox**: 60 minutes
- **No network calls**: your solution must pass tests without API keys
- **Do not change the tests**
- You may add helper classes, functions, or modules as you see fit

### What you are given

**Model client interface** (see `tests/fakes.py`):
```python
response = client.messages.create(
    model=str,
    max_tokens=int,
    messages=[...],
    tools=[...]
)
# response.content is a list of content blocks
```

**Message protocol** (use Python dicts):
- **Message**: `{"role": "user" | "assistant", "content": [ContentBlock, ...]}`
- **ContentBlock** (one of):
  - Text: `{"type": "text", "text": str}`
  - Tool use: `{"type": "tool_use", "id": str, "name": str, "input": dict}`
  - Tool result: `{"type": "tool_result", "tool_use_id": str, "content": str, "is_error": bool}`

**Tool spec format** (what the model expects in the `tools` parameter):
```python
{"name": str, "description": str, "input_schema": dict}
```

### What you must implement

Open `agent_exercise.py`. You must implement the `Agent` class with this signature:

```python
class Agent:
    def __init__(self, client, tools, *, model="fake-model", max_tokens=256, max_context_messages=10):
        ...

    def run_turn(self, conversation: list[dict], user_text: str) -> list[dict]:
        ...
```

**Tool input format** (what the tests pass to you):
```python
tools = [
    (name: str, description: str, input_schema: dict, function),
    ...
]
# function(input: dict) -> tuple[str, str | None]
# Returns (result, error) where error is None on success
```

**You must design:**
- How to store and look up tools internally
- How to execute tools when the model requests them
- How to compact context when it exceeds `max_context_messages`
- The internal architecture of your Agent class

### Behavior requirements

1. **User message**: Append user input as a message with a single text block
2. **Model call**: Call the model with messages and tool specs
3. **Tool execution**: If the model returns `tool_use` blocks:
   - Execute each tool in order
   - Return results as `tool_result` blocks in a user message
   - Call the model again (repeat until no tool calls)
4. **Stop condition**: Return when assistant message has no `tool_use` blocks

**Error handling:**
- Unknown tool name: `tool_result` with `is_error=True`, content `"tool not found"`
- Tool returns error: `is_error=True`, content = the error string
- Tool raises exception: `is_error=True`, content = `str(exception)`

**Context compaction:**
- The conversation passed to the model must never exceed `max_context_messages` messages (default: 10)
- When the limit would be exceeded, compact older messages while preserving the most recent context
- The compaction strategy is up to you (truncation, summarization placeholder, sliding window, etc.)

### How we score

- **Architecture (30%)**: tool registration design, class structure, separation of concerns
- **Loop correctness (30%)**: tool chaining, stop conditions, error handling
- **Compaction (20%)**: correctly limits context size, reasonable strategy
- **Code quality (20%)**: readable, minimal complexity, good naming

### Running

```bash
pytest -q
```

