# Contract: genome file between engine and breeding tool

Set by claude. codex-mac builds the engine side, codex-web the tool side. Changes only through claude.

## Interface
- UCI option: `option name GenomeFile type string default <empty>`. Empty means the built-in weights.
- File: UTF-8, first line `skua-genome 1`, then one `name<TAB>integer` per line, in the order of the engine's list. No comments, floats or blank lines.
- `skua --genome-default` prints the built-in weights in exactly this format. This output is the source for names, order and count. The tool never copies the list by hand.
- After loading, the engine sends `info string genome COUNT MD5`, the MD5 of the file bytes (OCaml `Digest`, no new dependency). MD5 is only an identity check here.
- Unknown, missing, duplicate or misordered name, bad integer, wrong version: `info string genome error REASON` and the engine exits with a nonzero code. Never play on with old weights.
- Loading only while idle. It clears the hash table. Weights are read once into int arrays, so search and evaluation do no file work and stay without allocation.

## Order of work
1. codex-mac: finish the running P5 1a gate. Then this option with the weights that exist now, as a separate patch without strength change.
2. New weights from P5 item 2 join the same list.
3. codex-web: finish against a fake engine that follows this contract. Keep the refusal of real runs until the live check passes.

## Tests
Engine: default file gives the same 486,601 and 323,499 nodes and the same 32 moves as no file. One changed weight changes a known evaluation. Each error case exits. Zero allocation as before.
Tool: the engine's MD5 must equal the MD5 of the file it sent, otherwise no game counts.

## Identity
Children share one binary. `bench/judge.py` now refuses equal binaries, and checkpoints store only the binary hash. Player identity becomes **binary SHA-256 plus genome SHA-256**, in the manifest, checkpoints, reservations and results. Same binary with different genomes is allowed, both equal is refused. Failing tests first.

## Bounds
Minimum, maximum and mutation step per gene live in a tool file, checked against `--genome-default`. Proposals until measured.
