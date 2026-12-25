# Choosing a proof target

[Plan A](README.md) · [Contracts](CONTRACTS.md) · [Finite check](TOGGLE-CHECK.md)

These are research options. The links pin documentation snapshots. Ask Gabriel
before adding dependencies and pin compatible tool versions separately.

## Rattle and AnTT · Model and executable research

Start with the [Rattle snapshot](https://github.com/gabe-maxxing/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
Specify square membership in AnTT. Give a standalone Rattle implementation
preconditions and postconditions, then discharge the generated obligations.
The [compiler example](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples/exprc/README.md#L11-L39)
illustrates how to use an interpreter to define the expected answer.

This [unmaintained research preview](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/README.md#L3-L10)
targets x86-64 Linux only. Trust its frontend to produce the intended intermediate
representation, plus AnTT and the build. Its executable theorem ends at a model
of x86/Linux. Review the [assumptions and known holes](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md#L19-L63).
A foreign call assumes the callee's contract and loses executable coverage.
A Rattle port therefore cannot certify the handwritten OCaml by itself.

## GOSPEL, Cameleer and Why3 · OCaml source feasibility

For the actual [bitboard functions](../engine/bitboard.ml), investigate
[GOSPEL contracts](https://github.com/ocaml-gospel/gospel/blob/8b3c8588749275a6d11eaa069adda9fbcf06f56b/README.md#L17-L23)
and [Cameleer's translation to Why3](https://github.com/ocaml-gospel/cameleer/blob/d9899b8e87680acc1611d91937c515b54ced1e0b/README.md#L36-L52).
See Pereira and Ravara, [Cameleer, CAV 2021](https://doi.org/10.1007/978-3-030-81688-9_31).

First inspect the generated goals. Do they preserve 63-bit native integers,
64-bit patterns, shifts and sign bits at G8 and H8? Does a deliberately broken
H8 toggle fail verification? If the translation substitutes mathematical integers
without a correspondence proof, restrict the result to that model. Before scaling
to positions, audit mutable arrays and aliasing. A source theorem still assumes
the translator, prover, OCaml compiler and runtime behave as specified.

For example, the [Bitv specification at this Cameleer revision](https://github.com/ocaml-gospel/cameleer/blob/d9899b8e87680acc1611d91937c515b54ced1e0b/src/ocamlstdlib.mlw#L409-L420)
uses BV256 and states an AND result for `bw_or`. Audit each primitive actually
used by the translation. A [Why3 BV64 model](https://why3.gitlabpages.inria.fr/why3/stdlib/bv.html#BV64_)
would still need a separate link to OCaml semantics.

## Replay before a PROVEN entry

- Link the theorem, specification, source commit, proof files and trusted assumptions.
- Run a dedicated clean CI job with pinned tools. Record the command and replay log.
  For Rattle, check a whole program with proofs enabled and inspect reported axioms.
- Fail on skipped or unresolved obligations and unreviewed assumptions. Rerun on
  source, spec or tool changes. Keep regression checks separate from proof replay.
