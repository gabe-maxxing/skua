# Kaoly 2 proposal

Keep Kaoly 1’s English sentences and .kao files. Design a new OCaml compiler
that resolves names and checks static types, contracts and budgets at build
time. Emit ordinary OCaml with explicit counters for dynamic limits.

Hypothetical syntax only

```text
Choose a move from a Position.
Requires the position has a legal move.
Spend at most 500 nodes.
Ensures the result is legal in the position.
```

Proposed semantics — charge each visited node once, including nested calls.
Reject unbounded recursion. On exhaustion return a typed budget error.
A successful result must satisfy the postcondition. Keep the registry and
agent handoff outside the runtime. No compiler in Phase 0.
