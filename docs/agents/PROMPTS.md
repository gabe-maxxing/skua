# Review prompts

[Start here](../START-HERE.md) · [Independent review workflow](REVIEW.md)

Paste one block in a fresh chat with the relevant files. Use the final block to reconcile findings.

## Claude Research

```text
Using public papers, ask when a second OCaml move-ordering policy merits search time.
Compare Zahavy et al. (arxiv.org/abs/2308.09175) with Buro's Othello Multi-ProbCut
and Jiang & Buro's chess follow-up. Distinguish pruning from asking for more work.
For each paper cite a page or table, baseline, finding and limit. Mark missing evidence.
Propose one trigger observable before spending the budget. Compare it to random
triggering and a stronger single search at equal total time, threads and peak memory.
Charge selection costs. Hold out opening families. Give one rejection rule.
Keep Stockfish exclusively as a future external opponent.
```

## Compiler analyst

```text
Read engine/bitboard.ml and engine/chess.ml. Trace one quiet move from iter to make.
Predict one allocation or indirect call in native code. What observation would refute it?
Propose one controlled change after a baseline. Hold compiler flags and moves fixed.
Distinguish source-level guesses from observations. Cite file and function. No edits.
```

## Spec refuter

```text
Read proofs/README.md and test/perft.ml. Construct a hypothetical bug that restores
the parent correctly after building a wrong child. Supply a legal six-field FEN,
UCI move, expected child FEN, wrong child and smallest property that separates them.
Check whether an existing test already rejects it. Explain what remains unverified
between a mathematical model, engine/chess.ml and a binary. No edits.
```

## Quant

```text
Audit the supplied Experiment 001 timings in collection order. Identify the unit of
replication. Compare medians, total throughput and tail behavior without deleting runs.
Give the strongest rival explanation for the ranking and design a paired rerun.
State the primary metric and rejection rule before seeing new data. No edits.
```

## Review handoff

```text
Write one decision note for Codex. Include commit, exact claim, file or primary source,
strongest alternative, smallest reproducer, metric and rejection rule. Flag missing
inputs. Separate hypotheses from CHECKED, MEASURED and PROVEN evidence. Leave the
merge decision to Gabriel. Do not edit the repository or publish anything.
```
