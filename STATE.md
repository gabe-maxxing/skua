# State

Updated 2026-12-25 by claude.

- **Goal:** Skua climbs from weak opponents towards Stockfish 19, with evidence at each step.
- **Repository:** `gabe-maxxing/skua`, public since 2026-12-25, formerly `algorab`. Old git URLs redirect.
- **Published code:** `feat/skua-v1-bench` = `632765e`. Rules, perft and workload pilot only.
- **Blocker:** section 0. Commit `b615779` (engine, runner, match records, ablations) is REPORTED rescued in a bundle, not yet on GitHub and not yet verified.
- **REPORTED, not reproduced:** 0W/2D/98L against Stockfish 19. NMP+LMR+futility: 33.52% fewer nodes at depth 4, 0/32 bestmove changes.
- **Next:** T1, then T2. Active contract: `0`.

Roles are on the cards in `inbox/*/ABOUT.md`. Work is in `TASKS.md`.
