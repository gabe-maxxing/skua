# Claude review guide

Read [AGENTS.md](AGENTS.md) for all engineering rules and [Start here](docs/START-HERE.md)
for the current scope and branch. Gabriel decides merges. Review independently
and identify the revision you inspected.

## Non-negotiables

- Handwritten OCaml, dune and opam. Keep only OCaml in play. Keep LLMs,
  Prolog, the Kaoly bridge and other processes outside the loop.
- Keep Stockfish exclusively as an external opponent. Exclude its code,
  NNUE weights and derived training labels. Pin tools and ask before adding dependencies.
- Require evidence for each [claim](docs/CLAIMS.md). PROVEN needs machine replay,
  CHECKED needs compilation or tests, MEASURED needs host, versions and commands.
- Require a baseline before optimisation. Inspect hot-path comments, speed,
  allocations, peak memory and tail latency. Suggest one cheaper design and
  the regression it could cause. Use concise technical English in the repo.
- Use review branches. Keep the repository private. No merge or push to main.

## First review

Choose one [review role](docs/agents/REVIEW.md) and [prompt](docs/agents/PROMPTS.md).
For the mirrored perft case read [the counters](bench/WORK-COUNTS.md).
For a proposed theorem challenge its [contract](proofs/CONTRACTS.md) before the proof.
Report the smallest reproducer, strongest competing explanation and missing
evidence. Mark suggested changes as proposals until Gabriel selects the work.
