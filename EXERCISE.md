### Agent Fundamentals Exercise (60 minutes)

Implement a **tool-using agent** from scratch. This exercise is offline: we provide a fake model client in tests that emits deterministic responses.

### Goal

Build an agent that can:
- Register and execute tools
- Maintain a conversation with a model
- Handle the tool-use loop until completion
- Manage context size

### Constraints

- **Timebox**: 60 minutes
- **No network calls**: tests run without API keys
- **Do not change the tests**

### What you are given

**A fake model client** (`tests/fakes.py`) that behaves like the Anthropic SDK:
```python
response = client.messages.create(
    model=str,
    max_tokens=int,
    messages=[...],
    tools=[...]
)
```

**Sample conversation** showing the message protocol:
```python
[
    {"role": "user", "content": [{"type": "text", "text": "What is 2+2?"}]},
    {"role": "assistant", "content": [
        {"type": "text", "text": "I'll calculate that."},
        {"type": "tool_use", "id": "call_1", "name": "calculator", "input": {"expr": "2+2"}}
    ]},
    {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "call_1", "content": "4", "is_error": False}
    ]},
    {"role": "assistant", "content": [{"type": "text", "text": "The answer is 4."}]}
]
```

**Tool input format** (what tests pass to you):
```python
tools = [
    (name, description, input_schema, callable),
    ...
]
# callable(input: dict) -> tuple[str, str | None]
# Returns (result, error) where error is None on success
```

### What you must implement

Create an `Agent` class in `agent_exercise.py`:

```python
class Agent:
    def __init__(self, client, tools, *, model="fake-model", max_tokens=256, max_context_messages=10):
        ...

    def run_turn(self, conversation: list[dict], user_text: str) -> list[dict]:
        """
        Process a user message and return the updated conversation.

        The agent should call the model, execute any requested tools,
        and continue until the model produces a final response.

        The conversation passed to the model must never exceed
        max_context_messages. How you enforce this is up to you.
        """
        ...
```

### Design considerations

You will need to decide:

- How tools are stored and looked up
- How the agent loop detects completion
- How tool execution errors are surfaced to the model
- How context compaction works when conversations grow long

The tests define correct behavior. Run `pytest -v` to see what's expected.

### Running

```bash
pytest -q
```

### Evaluation

- **Architecture (40%)**: Clean separation of concerns. Appropriate abstractions - neither too clever nor too naive.
- **Correctness (30%)**: All tests pass. Edge cases handled.
- **Context management (15%)**: Compaction works. Strategy is defensible.
- **Code quality (15%)**: Readable. Minimal complexity. Sensible naming.
