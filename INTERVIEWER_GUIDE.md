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

### If candidate gets stuck

**Stuck on message protocol**: "Look at the sample conversation in EXERCISE.md. What pattern do you see for how tool results are sent back?"

**Stuck on loop structure**: "When does the model need to see the tool result? What triggers another model call?"

**Stuck on compaction**: "Run the last two tests. What are they checking? How could you ensure the model never sees too many messages?"

**Stuck on the reference bug**: "The test is checking what the model received. Print out `client.messages.calls` - are the recorded messages what you expect?"

**Completely lost (15+ min no progress)**: Consider giving them the loop pseudocode:
```
while True:
    response = call_model(messages)
    add assistant message
    if no tool_use: return
    execute tools, add results as user message
```
This is a significant hint - note it in scoring.

### Adjusting difficulty by level

| Level | Adjustment |
|-------|------------|
| **Senior** | Use as-is. Expect completion with 5-10 min to spare. |
| **Staff** | Ask them to implement max_iterations guard. Expect discussion of production concerns (observability, timeouts). |
| **Principal/VP** | After completion, ask them to sketch how they'd add streaming support or async tool execution. Focus debrief on system design trade-offs. |
| **Senior struggling** | Offer the loop pseudocode at 30 min if no progress. Reduce scope: "Just get the happy path working first." |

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

### Design alternatives and trade-offs

Use these to probe candidate understanding. A strong candidate can articulate why they chose their approach and discuss alternatives.

#### Tool storage strategies

| Strategy | Pros | Cons |
|----------|------|------|
| **Dict by name** (preferred) | O(1) lookup, simple | Assumes unique names |
| **List of tuples** | Preserves input format | O(n) lookup on every call |
| **Tool class with dict** | Encapsulation, easy to extend with metadata | More code for a 60-min exercise |
| **Namespace-aware dict** (e.g., `math.add`) | Supports tool grouping, avoids collisions | Over-engineering for this scope |

*Probe*: "Why did you choose this storage approach? What happens if you have 1000 tools?"

**Strong answers**:
- "Dict gives O(1) lookup by name. With 1000 tools, list scan is O(n) per call - that adds up if the model makes many tool calls per turn."
- "I used a class to wrap tool data so I can add methods like `to_spec()` without spreading dict-building logic everywhere."

**Weak answers**: "I just used what was easiest" (no complexity awareness), "A list works fine" (doesn't consider scale).

**Red flag**: Candidate iterates through list on every lookup but can't explain why that's acceptable.

#### Tool execution patterns

| Pattern | Pros | Cons |
|---------|------|------|
| **Sequential, in-order** (required) | Deterministic, simple | Can't parallelize independent calls |
| **Parallel execution** | Faster for independent tools | Ordering ambiguity, error handling complexity |
| **Lazy/deferred execution** | Could batch or optimize | Unnecessary complexity here |

*Probe*: "The model returned three tool calls. In what order do you execute them? Does order matter?"

**Strong answers**:
- "I execute them in the order they appear in the response. The model may have intended a sequence - tool B might depend on tool A's side effects."
- "Order matters for side effects. If tool 1 writes a file and tool 2 reads it, reversing them breaks the flow."
- "For this exercise I went sequential, but in production you might analyze dependencies and parallelize independent calls."

**Weak answers**: "I just loop through them" (doesn't consider why order matters), "Order doesn't matter" (wrong - side effects exist).

**Follow-up**: "What if two tools are independent - say, fetching weather and stock prices? Would you parallelize?" Good candidates discuss async patterns or concurrent.futures.

#### Error handling approaches

| Approach | Pros | Cons |
|----------|------|------|
| **Return error in tool_result** (required) | Model sees error, can retry or explain | Requires is_error flag handling |
| **Raise exception, abort turn** | Simpler code | Model never sees what went wrong |
| **Retry with backoff** | Resilience for transient failures | Over-engineering, fake client is deterministic |
| **Silent fallback value** | Never fails | Model gets bad data, silent corruption |

*Probe*: "What happens if a tool raises an exception? Should the agent crash or continue?"

**Strong answers**:
- "Catch the exception, return a tool_result with is_error=True and the exception message. The model can then decide to retry, try a different approach, or explain the failure to the user."
- "Crashing loses the entire conversation. The model is better equipped to handle errors gracefully than a blanket crash."
- "I wrap tool execution in try/except and surface the error. But I'd also log it separately for debugging - the model might not report it accurately."

**Weak answers**: "Let it crash so we know something went wrong" (loses context, bad UX), "Ignore the error and continue" (silent failure).

**Red flag**: Candidate catches exception but returns success with empty content - this corrupts model state.

**Follow-up**: "What if the tool hangs forever?" Strong candidates mention timeouts, threading, or signal handlers.

#### Compaction strategies

| Strategy | Pros | Cons |
|----------|------|------|
| **Sliding window** (most common) | Simple, preserves recent context | Loses early context abruptly |
| **Keep first + last N** | Preserves system context and recent | Middle context lost, fixed split ratio |
| **Summarization placeholder** | Signals to model that history was compressed | Requires summary generation (not available offline) |
| **Token-based truncation** | More accurate than message count | Requires tokenizer, more complex |
| **Semantic compaction** | Keeps relevant messages | Requires embeddings/search, over-engineering |
| **Drop tool results first** | Preserves conversation flow | May lose important tool output |

*Probe*: "What's the failure mode of your compaction? When would it produce bad results?"

**Expected answers by strategy**:
- **Sliding window**: "If the user's original request is in message 1 and we drop it, the model loses the goal. Multi-step tasks fail when early instructions are compacted away."
- **Keep first + last N**: "The split ratio is arbitrary. A long tool chain might need more recent context than we preserve."
- **Drop tool results first**: "If a later tool call depends on an earlier result that was dropped, the model hallucinates or re-calls the tool."

**Weak answers**: "It might lose some context" (too vague), "It shouldn't fail" (no awareness of trade-offs).

**Strong follow-up**: "How would you know if compaction caused a problem in production?" Good candidates mention logging what was dropped, or tracking task completion rates before/after compaction events.

**The reference bug**: Many candidates return the original list when under the limit. Since the FakeClient stores references, all recorded calls end up showing the final conversation state. The fix: always return a copy.

```python
# Bug: returns same reference
def _compact(self, messages):
    if len(messages) <= self.max_context_messages:
        return messages  # BAD: same reference

# Fix: always copy
def _compact(self, messages):
    if len(messages) <= self.max_context_messages:
        return list(messages)  # GOOD: new list
```

#### Loop termination strategies

| Strategy | Pros | Cons |
|----------|------|------|
| **No tool_use blocks** (required) | Clear signal from model | Relies on model behavior |
| **Max iterations guard** | Prevents infinite loops | May cut off valid long chains |
| **Stop token detection** | Works with streaming | Not applicable to this protocol |
| **Timeout** | Prevents runaway execution | Time-based, not deterministic |

*Probe*: "What if the model keeps calling tools forever? How would you guard against that?"

**Strong answers**:
- "Add a max_iterations parameter. After N loops, return what we have or raise an error. The limit should be configurable since valid tasks vary in length."
- "Track loop count and bail out with an error message to the model like 'Maximum tool calls exceeded' - this lets the model explain the situation to the user."
- "In production, combine iteration limit with a timeout. A tool might succeed but take forever, so counting iterations isn't enough."

**Weak answers**: "The model wouldn't do that" (naive - models misbehave), "Just let it run" (resource exhaustion).

**Follow-up**: "How would you set the limit? What's too low vs too high?" Good candidates discuss it depends on task type - a simple Q&A needs 2-3 calls, a complex multi-step task might need 20+. They might suggest making it configurable per-request or using heuristics.

**Bonus insight**: Some candidates note that an infinite loop might indicate a bug in tool design (tool always returns partial results that trigger another call). Logging the loop helps debug this.

### Reference implementation notes

See `agent_exercise_reference.py` for a working solution. Key design choices:
- `Tool` class encapsulates tool data with `to_spec()` method
- `_tools` dict keyed by name for O(1) lookup
- `_compact()` always returns a new list (handles reference issue)
- Clean separation: `_execute_tool`, `_call_model`, `_get_tool_uses`, `run_turn`
