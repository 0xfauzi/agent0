### Interviewer Guide (60 minutes)

This exercise tests whether the candidate can **design and implement** a tool-using agent from minimal scaffolding. Unlike a junior exercise that provides method stubs, this exercise requires architectural decisions around tool registration, execution, and context management.

### What you hand the candidate

- `EXERCISE.md`
- `agent_exercise.py` (minimal skeleton - just class signature)
- `tests/`

**Do not give them `agent_exercise_reference.py`.**

### What the candidate must design

1. **Tool storage**: How to convert input tuples into an internal representation for efficient lookup
2. **Tool execution**: How to dispatch tool calls, handle errors, catch exceptions
3. **Agent loop**: The while loop that chains tool calls until the model stops
4. **Context compaction**: How to limit messages sent to the model while preserving recent context

### Suggested interview flow

- **0-5 min**: Candidate reads `EXERCISE.md`. Confirm constraints: offline, don't change tests, 60 min timebox.
- **5-15 min**: Design phase. Watch how they approach the problem. Do they sketch out the class structure first? Jump straight to coding?
- **15-45 min**: Implementation. Core loop + tool execution.
- **45-55 min**: Compaction + edge cases + debugging.
- **55-60 min**: Debrief. Ask them to walk through their design decisions.

### Scoring (total /10)

Rate each 0-2 (0=missing/broken, 1=partial, 2=solid).

| Criterion | What to look for |
|-----------|------------------|
| **Architecture** | Clean separation of concerns. Tool storage with efficient lookup (dict preferred over list scan). Helper methods that do one thing. |
| **Loop correctness** | Repeats until no `tool_use`. Executes multiple tool calls in order. Tool results as user message. No extra user inputs injected. |
| **Error handling** | Unknown tool returns "tool not found". Tool errors surfaced correctly. Exceptions caught and reported. |
| **Compaction** | Messages to model never exceed limit. Recent context preserved. Reasonable strategy (sliding window, truncation, etc.). |
| **Code quality** | Readable. Minimal duplication. Sensible naming. Types optional but welcome. |

### Strong signals (VP-level indicators)

- **Designs before coding**: Sketches class structure, identifies key methods, considers edge cases before writing code.
- **Tool lookup efficiency**: Uses a dict keyed by name rather than linear search through list.
- **Compaction awareness**: Recognizes the reference issue (lists passed by reference) and handles it correctly - either by copying or by careful mutation.
- **Clean abstractions**: Creates a Tool class or similar to encapsulate tool data rather than passing tuples everywhere.
- **Articulates tradeoffs**: Can explain why they chose their compaction strategy. Discusses alternatives.

### Common pitfalls (useful prompts)

| Pitfall | Prompt |
|---------|--------|
| Tool results as assistant message | "What role should tool results have, and why does the protocol require that?" |
| Single model call even with tool uses | "How does the model see tool output to decide its next step?" |
| Re-adding user text after tool results | "When should we read new user input vs. continue the tool chain?" |
| Crashes on unknown tool or exception | "How should the agent recover gracefully from tool failures?" |
| Compaction not working (reference bug) | "The FakeClient stores the messages list. What happens when you pass the same list reference multiple times?" |
| No compaction implemented | "What happens when the conversation grows very long? Look at the last two tests." |

### Key insight for compaction

The FakeClient stores a **reference** to the messages list, not a copy. If the candidate's `_compact` returns the original list when under the limit, all recorded calls will show the final (large) conversation. The fix is to always return a **new list** (copy or slice).

### Follow-ups if they finish early

- "How would you handle parallel tool execution?"
- "What if a tool is async - how would you adapt the loop?"
- "How would you add a max tool-chain depth guard?"
- "How might you implement token-based compaction instead of message-count?"
- "How would you design this to support streaming responses?"

### Reference implementation notes

See `agent_exercise_reference.py` for a working solution. Key design choices:
- `Tool` class encapsulates tool data with `to_spec()` method
- `_tools` dict keyed by name for O(1) lookup
- `_compact()` always returns a new list (handles reference issue)
- Clean separation: `_execute_tool`, `_call_model`, `_get_tool_uses`, `run_turn`
