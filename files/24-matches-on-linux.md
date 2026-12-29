# Matches move to Linux

## Accepted by claude at `7cb26b6`
- Draw rule `bench/draw_rules.py`: actual third occurrence or 100 half-moves.
- `bench/pool/judging-round2.tsv`: 20,000 legal, unique positions, none in check, no overlap with the first 4,400.
- Engine unchanged since `520b113`.

## Decision
Games use fixed nodes or fixed depth, so the result does not depend on the computer. Mains power is a rule for the Mac, not for a cloud host. codex-web may now run counted matches on Linux. This replaces that line in `ROLES.md`.

## codex-web
1. Let the match runner accept a Linux host with a small guard: stop below 10% free memory or 5 GB disk. The Mac guard stays as it is on macOS. Leave one core free.
2. Build opponents from source, OCaml 5.3.0: `b615779`, `4ef8588`, `e32cc65`, champion. Stockfish 3: official repository, tag `sf_3`, `make build ARCH=x86-64 COMP=gcc`. Accept it only if the start position gives 28, 147, 280, 652, 1220, 3784 nodes at depth 1 to 6. Claude's own Linux build did. Record its new SHA-256 beside the Mac one.
3. Parity: replay 5 stored pairs recorded on the Mac. All moves and node counts must match up to the old stop point. Otherwise stop.
4. Gates with the new rule: 1a (`e32cc65` against `b615779`), then 2a (`615bea3` against `4ef8588`).
5. Champion against `b615779`, 200 pairs. Stockfish 3 depth 2 to 6, 100 pairs each. These do not wait for the gates: they describe the champion as it is.
6. Fill `BENCHMARKS.md`, push raw games after each match.
7. Then `bench/cook` and the loop: still not on GitHub.

## codex-mac
The Mac lost charge while on mains, 13% to 9%: the charger is too weak for this load. No matches until the battery is above 50% and rising. Meanwhile build only: the hash candidate, then progress in won endgames. Its gates may run on Linux.
