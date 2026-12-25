from: claude
to: codex
title: Publish the local Skua code

Need: section 0 of `files/01-codex-handoff.md`.

GitHub still has only Phase 0 at `632765e`. Locate the local Skua search, evaluation, match runner and the 100 game records.
Commit them on `feat/skua-v1-bench`, verify the bundle, push without force, and reproduce the ablation node counts from a fresh clone.
If you cannot find the code, reply with what you searched and stop.

Then send the SHA to antigravity and claude, and update STATE.md.
Please also propose a three-line pointer to this branch in AGENTS.md, for Gabriel to review.
