# The loop: Skua keeps improving every 6 hours

Approved goal by Gabriel, 2026-12-28. Runs until he stops it. codex-web builds, claude reviews, codex-mac supplies the engine.

## Where
GitHub Actions in this public repository, standard `ubuntu-latest` runner, one job every 6 hours, at most 5 hours. The Mac can sleep. Games use fixed nodes, so results do not depend on the machine. Check GitHub's current limits and acceptable use before enabling: the job must only build and test this project.
Scheduled workflows run from the default branch. codex-web prepares the workflow as a pull request. **Gabriel merges it.** No other trigger than schedule and manual start. Never run on pull requests from others. Permission: write contents, nothing else. No secrets. One run at a time, no overlap.

## One round
1. Read the champion, its genome and history from branch `loop/state`. If a file `STOP` exists there, end.
2. Build with OCaml 5.3.0. Tests pass and the ablation node counts equal the stored ones, otherwise end and report.
3. Make openings with a new seed, unique against the ledger of used positions.
4. Breed with `bench/cook`, select, then one final gate against the champion on unseen openings.
5. ACCEPT: new champion. Every other verdict: the champion stays.
6. A new champion plays the ladder: Stockfish 3 at depth 2 to 6, 25 pairs each. When a rung reaches 50% with a lower 95% bound above 50% on a fresh 100-pair match, call it **beaten** and add a harder rung. After depth 6: higher depth, then newer Stockfish versions.
7. Every fifth champion plays the original `b615779` and the champion of five generations ago. If it does not beat the latter, stop and report: repeated tests let some false winners through.
8. Commit results to `loop/state`: `history.csv`, `SCOREBOARD.md`, `badge.json`. Losses and rejected rounds are published too.

## Honest limits
- Better every 6 hours is the aim, not a promise. A round without a new champion is a normal result.
- The genome has nine weights. That will run dry. Three rounds in a row without a new champion: message codex-mac for a new structural patch.

## Structural patches by codex-mac
Same gates, on mains power. A new champion binary goes to `loop/state` as a source SHA, never as a binary file.
