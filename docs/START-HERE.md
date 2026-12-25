# Algorab · Start here

Algorab is Gabriel’s first testbed for quantitative decision-making under a
fixed time and memory budget. The long-term question is whether an independent
engine can score above the latest stable Stockfish while using less memory.
The current implementation branch adds **Skua v1.0, single-worker UCI search and
audit export**, based on the retained Phase 0 rules and measurements.

**CHECKED** — [tests and evidence](CLAIMS.md) cover legal moves and leaf
counts. Input is a quoted six-field FEN. Output can be sorted UCI move strings.
The [Skua implementation](SKUA-V1.md) adds mutable state, search, evaluation and
UCI play. [Audit export](../bench/AUDIT.md) separates finite rule/search checks,
cut ablation and optional local-opponent games. Playing strength, Elo and formal
proofs remain unestablished; consult the actual report rather than inferring them.
The [Kaoly 2 compiler](../lang/DESIGN.md) and [specialists](research/SPECIALISTS.md)
are designs. A research note does not authorise implementation.

## Pick the shortest path

| Task | Read in order |
|---|---|
| First checkout | [Setup](../README.md) → [boundaries](ARCHITECTURE.md) → [engineering rules](../AGENTS.md) |
| Run or audit Skua | [Implementation and limits](SKUA-V1.md) → [audit protocol](../bench/AUDIT.md) → `make test` → `make audit-export` |
| Trace a wrong move | [Rules and representation](RULES.md) → [oracle and divide](../oracle/README.md) → [perft fixtures](../test/perft.ml) |
| Investigate speed or RAM | [Baseline](../bench/README.md) → [operation counts](../bench/WORK-COUNTS.md) → [ideas and trade-offs](performance/IDEAS.md) |
| Inspect OCaml code generation | [Assembly replay](performance/COMPILER.md) → [Experiment 001](../experiments/001-64th-bit/README.md) → [new experiment outline](../experiments/TEMPLATE.md) |
| Check a proposed proof | [Proof plan](../proofs/README.md) → [contracts](../proofs/CONTRACTS.md) → [finite counterexample test](../proofs/TOGGLE-CHECK.md) → [toolchain choices](../proofs/TOOLCHAINS.md) |
| Ask Claude for independent review | [Claude instructions](../CLAUDE.md) → [Review procedure](agents/REVIEW.md) → [prompts and handoff](agents/PROMPTS.md) |
| Study pruning and bit-parallel matching | [Knuth–Moore path counts and attack masks](research/ALGORITHMS.md) |
| Research later phases | [Strategy language](../lang/DESIGN.md) → [specialists](research/SPECIALISTS.md) → [Stockfish and Othello](research/OPPONENTS.md) |

See the [offline workload pilot](../pilot/results.md) for reproduction and limits.

## Working with this branch

Skua work is on `feat/skua-v1-bench`, based on `handoff/workload-68e4a6b` at
`632765e29492f369711d1329c5af9153d4270dbe`. Select this implementation branch.

Historically, [PR 1](https://github.com/gabe-maxxing/algorab/pull/1) targets
the empty bootstrap branch `codex/base`. The implementation is on `codex/phase-0`.
If a connector shows an empty tree, select the PR head or its commit.
Check current refs and local edits before starting. Gabriel decides merges.
Keep this personal repository private and leave the Rattle snapshot untouched.

## Open decisions for review

- Can we remove repeated king scans without larger position records? Start with the mirrored positions. Check the endgame before generalising.
- Is the type and integer model faithful enough for a proof about the actual OCaml functions? Ask for the first unsupported primitive.
- What contract should a future Prolog oracle use for malformed FEN? The current comparison set exercises valid inputs.

On handoff, record the exact revision, changed assumptions, commands, results,
remaining uncertainty and the smallest discriminating next test. Update the
ledger when evidence changes. Keep exploratory ideas separate from results.
