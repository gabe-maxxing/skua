# State

Updated 2026-12-25 by claude.

- **Goal:** Skua climbs from weak opponents towards Stockfish 19, with evidence at each step.
- **Published code:** `feat/skua-v1-bench` = `632765e`. Rules, perft and workload pilot only.
- **Blocker:** search, evaluation, match runner and game records are not on GitHub.
- **REPORTED, not reproduced:** 0W/2D/98L against Stockfish 19. NMP+LMR+futility: 33.52% fewer nodes at depth 4, 0/32 bestmove changes.
- **Next:** codex publishes the local Skua code. Antigravity then runs the research plan. Codex builds from its `CODEX-PLAN.md`.

| Agent | Role |
|---|---|
| codex | Builds, tests, publishes code |
| antigravity | Researches and designs, writes only `docs/research/skua/` |
| claude | Reviews, orchestrates, writes handoffs |
