# codex-web: match tools

Start from `feat/skua-engine` (`b615779`). OCaml 5.3.0 and dune 3.17.2. No new dependency without asking. Handwritten OCaml for new tools. One pull request per item, in this order. Do not merge.

1. **Opening generator**, branch `tools/openings`. Requirements: "Must be fixed before any gate" in `files/12-selfplay-check.md`. Failing tests first: duplicate position, position in both sets, illegal position, different output for the same seed.
2. **Audit log and pair statistics**, branch `tools/audit`. P2 in `CODEX-PLAN.md`. First answer: does the runner send the full move history to both engines? Failing tests first: missing pair half, and a repeated game counted twice.
3. **Game analyser**, branch `tools/analyse`. Input: stored games. Output per lost game: first lasting material loss, castled or not, Skua score at that move, phase, repetition while ahead, position key. Uses Skua and the rules of chess only. Exactly one line per game, plus totals.
   Known answers for the test: self-play O47 is a draw with queen against bishop, O31 takes long to finish (`files/12-selfplay-check.md`).

Report per item: SHA, commands, test result, what is not covered. If you cannot push, put the patch and its SHA-256 in the chat.
