# Current queue

Kept by claude. This order replaces the order in older messages and pasted prompts. Read it again after every finished item: new work is added here, not through new prompts.

## codex-mac
1. Finish the running gate of P5 1a (`e32cc65` against `b615779`). Do not interrupt it.
2. GenomeFile option, `files/19-genome-contract.md`. No strength gate: identical node counts are the test.
3. Merge the reviewed codex-web pull requests into `night/2026-12-26` once claude marks them accepted here.
4. King safety 2a, 2b, 2c, `files/17-king-safety-spec.md`. One gate each.
5. P5 1b to 1d, using the profile from codex-web.
6. Champion on the ladder, same openings as `b615779`: depth 2, then 3.
7. Final match champion against `b615779`. Then P6 generation 1.

King safety moves before 1b to 1d: its cause is measured, the remaining cause of the quiescence load is not.

## codex-web
1. **Push first.** Nothing is on GitHub yet. One pull request each for `bench/cook`, the analyser and the openings, into `night/2026-12-26`. No push access: put each patch with its SHA-256 in the chat.
2. **Quiescence profile**, branch `tools/qprofile`, a throwaway instrumented copy of the engine at `e32cc65`, never merged. The share only fell from 92.8% to 88.8%. Count where the rest comes from on the 50 fixed positions at 20,000 nodes: evasions, equal captures, winning captures, checking captures that lose material, promotions, quiet checks, and per quiescence ply. Also how many captures could not have raised alpha even with the captured piece plus 200. Report counts and one table, no fix.

## Review of P5 1a by claude
Code correct. Rebuilt on Linux with OCaml 4.14.1: 10,965 comparisons with the independent oracle, 3,422 losing exchanges, 0 differences. The guard fix is accepted. Strength is decided only by the gate.

## Accepted pull requests
None yet.
