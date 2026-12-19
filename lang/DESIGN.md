# Kaoly 2 · Strategy language proposal

[Component map](../docs/ARCHITECTURE.md) · [Proof goals](../proofs/CONTRACTS.md)

Keep the English sentences and `.kao` files of Kaoly 1. Design a new OCaml
compiler. Use the external [Kaoly 1 client](../docs/kaoly-smoke.md) only for
build-time handoff. No strategy compiler exists in Phase 0.

## Hypothetical syntax only

```text
Choose a move from a Position.
Requires the position has a legal move.
Spend at most 500 nodes.
Ensures the result is legal in the position.
```

## Proposed compilation

1. Parse sentences into a syntax tree with source locations for errors.
2. Resolve names and types. Keep positions, moves, probabilities, node counts
   and durations distinct. Reject unbounded recursion.
3. Lower to a typed representation with explicit budget debits, branches
   and results. Write a small interpreter to specify its meaning.
4. Discharge static obligations where possible. Emit checks for dynamic
   conditions. Surface unresolved obligations and the guarantees they limit.
5. Generate specialised OCaml. Compare the interpreter with generated code
   before pursuing a semantics-preservation theorem. Keep registry lookups,
   LLMs, Prolog and bridge processes outside play.

## Proposed budget semantics

Charge one node before visiting it. A child strategy consumes the same budget.
If a caller starts with 500 and a probe spends 80, all remaining work shares
420. A second specialist cannot reset that count. Return a typed exhaustion
result if another debit would exceed the balance. Validate the postcondition
on success. Specify no-legal-move handling at the caller.

Open decisions include how to charge cache hits, retries and verification.
Record wall time and peak memory separately. A node bound alone cannot set a
deadline or RSS limit. See [Hoffmann, Das and Weng on resource analysis for OCaml](https://arxiv.org/abs/1611.00692)
and the [Rattle example compiler](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples/exprc/README.md).
