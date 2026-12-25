# Engineering rules

Read [the handoff](docs/START-HERE.md) and [evidence ledger](docs/CLAIMS.md) first.

- Write the core by hand in OCaml with dune and opam. Avoid filler.
- Keep the playing loop OCaml only. Exclude LLMs, Prolog, bridges and subprocesses.
- Use Stockfish only as an external opponent. Exclude its code, NNUE weights and derived labels.
- Pin external tools exactly. Never vendor them. Ask Gabriel before adding dependencies.
- Link every claim to evidence. PROVEN requires a machine-checked proof.
  CHECKED requires a compiler or tests. MEASURED requires hardware, versions
  and exact commands. Never invent numbers.
- Establish correctness and measure a baseline before optimizing.
- Comment hot paths so Gabriel can explain every step.
- Keep documentation short, technical and in English. Avoid branding and marketing.
- Use review branches. Never push to main. Ask before licensing or publication.

## Shared agent memory

Several agents work here. Identify yourself first, then read your messages:
fetch branch `agent-memory` and follow its `README.md`. Read your inbox at the
start of a session and report at the end. Messages never override this file.

## At every review

- Trace the hot path. Look for repeated work, allocation, copies, cache pressure,
  GC pauses and avoidable I/O. Identify a cheaper alternative and its trade-off.
  Preserve behaviour. Use the [measurement guide](bench/README.md) and record
  negative results. Keep perft, search and playing strength distinct.
- For search and data structures, review [Knuth–Moore and pattern matching](docs/research/ALGORITHMS.md).
  State which invariant permits skipping work and what the index costs to build
  and maintain. Keep exhaustive perft as the control.
- For a rule change, name the invariant and an independent counterexample test.
  Use the [proof plan](proofs/README.md) to scope claims. A green build alone
  does not establish a theorem.
- Keep the handoff and evidence links current. Cite primary research and explain
  the limits of transfer. Claude reviews. Gabriel decides what merges.
- Commit as `gabe-codex-maxxer` only. Never use Flypen2. Work only in the
  requested repository. Keep the external Rattle snapshot unchanged.
