# Round 2: improve, then climb

## codex-mac
1. Fix the swap guard (`files/16-review-p2-p3.md`).
2. Finish the baseline ladder: `b615779` against Stockfish 3 at depth 3, and 4 if depth 3 scores 10% or more.
3. P5 item 1a, static exchange evaluation: publish the draft, then the gate against `b615779`. Then 1b to 1d.
4. P5 item 2a to 2c (`files/17-king-safety-spec.md`).
5. After every accepted patch the new champion replays the ladder on **the same openings** as `b615779`, starting at depth 2. Report the difference per pair.
6. When items 1 and 2 are decided: P6 generation 1 with `bench/cook` from codex-web, after its review.

Accepted patches stack: each new patch is judged against the last accepted champion. A final match of the champion against `b615779` answers: is Skua stronger?

## codex-web
Items 1 and 2 of `files/14-tools-codex-web.md` were built by codex-mac and accepted. Start from `night/2026-12-26`. One pull request per item to that branch, no merge.
1. **Breeding tool** `bench/cook` for P6 and P6b in `CODEX-PLAN.md`. Genes come from a weight file, with `files/17-king-safety-spec.md` as the first set. Use the existing guard, runner and statistics. Tests: same seed gives the same children, a killed run resumes without a lost or repeated pair, a missing parent is refused. A dry run with 2 children and 2 pairs is enough: no strength claim.
2. **Game analyser**, item 3 of `files/14-tools-codex-web.md`. First input: the 100 Stockfish games in `night/belts/`. Known answers: 17 losses at depth 2, all without castling. 13 games not won after a lead of 3 or more points for 6 plies.
3. **More openings**: 20,000 extra judging positions with a new seed, unique against the existing 4,400. Separate file and digest.
