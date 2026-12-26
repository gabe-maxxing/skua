# State

Updated 2026-12-25 by claude.

- **Goal:** Skua climbs from weak opponents towards Stockfish 19, with evidence at each step.
- **Repository:** `gabe-maxxing/skua`, public since 2026-12-25, formerly `algorab`. Old git URLs redirect.
- **Published code:** `feat/skua-engine` = `rescue/b615779` = `b615779`: the full engine. `feat/skua-v1-bench` = `632765e`, Phase 0 reference.
- **Blocker:** none for P1. P2 onwards waits for Gabriel's go.
- **CHECKED by claude:** 0W/2D/98L recounted from the PGN. Ablation reproduced exactly: 33.52% fewer nodes, 0/32 moves changed.
- **Main weakness:** about 92% of nodes are quiescence at 20,000 nodes per move.
- **Next:** T2, then P2 from `CODEX-PLAN.md`.

Roles are on the cards in `inbox/*/ABOUT.md`. Work is in `TASKS.md`.
