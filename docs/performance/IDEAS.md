# Where to look for wasted work

[Start here](../START-HERE.md) · [Counts](../../bench/WORK-COUNTS.md) · [Measurement](../../bench/README.md) · [Compiler](COMPILER.md)

These are hypotheses for future experiments. Start with one variation on one
hot path. Compare the same legal children, leaf counts and budgets.

## First decision · Can we locate the king with less work?

**CHECKED** — the [mirrored pair](../../bench/WORK-COUNTS.md) exposes the
cost of looking for both kings from a1. Use the existing scan as a control.

| Variant | Proposed change to [checked](../../engine/chess.ml#L177-L179) | Main risk |
|---|---|---|
| Home rank first | Scan a1–h1 upwards for White and a8–h8 downwards for Black. Preserve file order. | An advanced king could become more expensive. |
| Cached squares | Store each king’s square, initialise from FEN and update on king moves including castling. | Stale fields, larger child records and more work on every move. |
| Single set bit | Locate the one occupied bit of the king mask. Specify the nonempty precondition. | Extra abstraction overhead and an H8 special case in Split. |

Replay both mirrored positions, then a sparse endgame with an advanced king.
Compare full move lists and child positions, time, words/leaf and p99. Require
a gain over the workload mix, even if the mirror gap disappears.

## Next experiments, one at a time

| Suspected cost | Smallest comparison | Regression to catch |
|---|---|---|
| [at scans 12 masks](../../engine/chess.ml#L44-L49) | First test an occupied mask to reject empty squares. Separately test a 64-byte piece index. | Updating two representations on en passant or promotion. Count extra copies. |
| [make looks up the source again](../../engine/chess.ml#L181-L190) | Pass the already known piece from generate through emit to an internal make path. | External callers must still validate or resolve the source. |
| Empty origins | Iterate bits of friendly pieces. Compare with the fixed loop on dense and sparse boards. | Omitted sign bits on G8/H8. Reordering can affect future search even if perft agrees. |
| Rejected candidates | Precompute pinned rays and check-evasion masks. Keep en passant and king moves on the full legality path first. | [Discovered rook attack](../../oracle/README.md), double check, attacked castling transit. |
| Short attacks | Compare knight and king masks indexed by square with coordinate steps. | Edge wrap, table footprint and cold-cache latency. |
| Sliding rays | Compare a shared ray table with direct walks before trying CPU-specific instructions. | Cache misses, blocker inclusion and performance differences across CPUs. |
| [Child array copies](../../engine/chess.ml#L181-L219) | Compare a reusable board per search ply with a small undo log. Keep the saved-parent implementation as oracle. | Sibling aliasing, callback escape, early returns, rook rights and both clocks. |
| Formatting | Sort compact move keys and render UCI once at the CLI boundary. | Preserve lexicographic promotion order. Measure CLI latency separately from perft. |

## Guard against misleading wins

A depth-one shortcut could count legal moves without producing the final
children. Report that as a separate perft mode. Search still needs child states.
An allocation saving can increase runtime or RSS. Compare a larger mask table
against its cache and startup costs. Keep a portable implementation for macOS arm64.

For the representation idea see [Hyatt, Rotated Bitmaps, 1999](https://www.chessprogramming.org/Rotated_Bitboards)
and the [Othello comparisons](../research/OPPONENTS.md). Use them as design
references. Reimplement independently and measure on Algorab.
