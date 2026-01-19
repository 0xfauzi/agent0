### Interviewer Guide (60 minutes)

This exercise is designed to test whether the candidate understands agents as **a protocol-driven control loop**: messages → model → tool calls → tool results → model.

### What you hand the candidate

- `EXERCISE.md`
- `agent_exercise.py`
- `tests/`

Avoid giving them `agent_exercise_reference.py`.

### Suggested interview flow

- **0–5 min**: Candidate reads `EXERCISE.md`, you confirm constraints (offline, don’t change tests).
- **5–45 min**: Implementation.
- **45–55 min**: Debug + tighten (edge cases, ordering).
- **55–60 min**: Debrief: ask them to explain the loop and error semantics.

### Scoring (quick sheet)

Rate each 0–2 (0=no, 1=partial, 2=yes). Total /10.

- **Protocol correctness**: message roles + content block shapes exactly as spec/tests.
- **Tool dispatch**: correct lookup by name; unknown tool handled.
- **Tool errors**: `(result, error)` respected; exceptions caught; `is_error` set correctly.
- **Loop correctness**: repeats until no `tool_use`; executes multiple tool calls in order; doesn’t add extra user inputs.
- **Code quality**: readable, small helpers, minimal duplication; sensible typing.

### Strong signals

- They identify the “agent” as the **while loop that closes the feedback loop** (tool_result appended as a user message).
- They keep the conversation mutations simple and explicit.
- They preserve tool ordering and handle multiple tool calls in one assistant message.
- They add minimal validation without over-engineering (e.g., check `type=="tool_use"`).

### Common pitfalls (useful prompts)

- **Pitfall**: They append tool results as an assistant message.
  - Prompt: “What role should tool results be, and why?”
- **Pitfall**: They call the model once even if tool calls exist.
  - Prompt: “How does the model see tool output and decide the next step?”
- **Pitfall**: They re-add user text after tool results (double user turn).
  - Prompt: “When do we read new user input?”
- **Pitfall**: They ignore unknown tools or crash on exceptions.
  - Prompt: “How should the agent recover from tool failures?”

### Optional follow-ups if they finish early

- Add a **max tool-chain depth** guard (e.g., 10) and raise a clear error if exceeded.
- Add light **input validation** (ensure `tool_use["input"]` is a dict).
- Ask how they’d extend this for “memory”, “planning”, or “evals”.

