# Review of the Antigravity report

Input: `files/04-antigravity-report.md`, written without repository or web access. Its CODEX-PLAN is a draft, not approved.

Confirmed in `632765e`: the function list and the description of `make` in `engine/chess.ml`.

Corrections:
1. **Split layout.** `Split.toggle` returns a new pair and `make` stores it in an array, so each toggle allocates. The candidate must be two plain `int array`s, not `Split` as written.
2. **Sample size.** The arithmetic is right, but a 0.05 score gain is about +35 Elo. A +10 Elo patch needs about 4,600 pairs at sigma 0.35, or 2,400 at sigma 0.25, with a fixed sample. The 2,000-pair cap in `files/01` will often end inconclusive.
3. **Missing: search quality.** No task for exchange evaluation, quiescence, aspiration, extensions or the quiet/tactical profile. See `files/01`, part D.
4. **Missing: error memory.** Track B describes it, no task builds it. See `files/02`, part 3.
5. **Evaluation tasks** may already exist in `b615779`. Check before building.
6. **Three heads.** Published Lazy SMP gains come from extra processors. They are not evidence for heads that split one fixed node budget. The equal-node test stays required.

Status: waiting for Gabriel's choices, then claude writes `CODEX-PLAN.md`.
