# Comparing legal moves

[Start here](../docs/START-HERE.md) · [Rules trace](../docs/RULES.md) · [Proof targets](../proofs/CONTRACTS.md)

## Reproduce a disagreement

Use the [pinned test environment](../README.md#independent-checks-and-measurement) from the repository root.

```sh
oracle/compare oracle/python-chess oracle/corpus.fen
fen="$(sed -n '9p' oracle/corpus.fen)"
oracle/legal "$fen"
oracle/python-chess "$fen"
dune exec engine/cli.exe -- divide 2 "$fen"
dune exec engine/cli.exe -- perft 2 "$fen"
```

**CHECKED** · [Line 9](corpus.fen#L9) · [Legal move filter](../engine/chess.ml#L221-L292) · [Independent oracle](python-chess)

The target f6 permits a candidate en passant capture. Playing `g5f6` would clear
both g5 and f5, exposing the king on h5 to the rook on a5. Both lists omit it.
See [FIDE articles 3.7.3 and 3.9.2](https://handbook.fide.com/chapter/E012023).
For a legal capture, repeat with [line 8](corpus.fen#L8) and look for `e5d6`.

**CHECKED** · [Perft and divide](../engine/chess.ml#L297-L310) · [Published count tests](../test/perft.ml)

For line 9, `divide 2` assigns 16 replies each to `g5g6` and `h5g6`, and 17 each
to `h5h4` and `h5h6`. These sum to the 66 leaves from `perft 2`. When totals
disagree, isolate the first differing branch, compare the child FEN including
rights and target, then repeat one ply shallower. Equal totals can hide different moves.

## Plug in another oracle

**CHECKED** · [Runner](compare) · [Engine wrapper](legal) · [Corpus results](../docs/CLAIMS.md)

- Run `oracle/compare PATH_TO_EXECUTABLE PATH_TO_CORPUS`. Each nonblank line except those starting with `#` supplies one complete FEN argument.
- Write one UCI move per stdout line, e.g. `e1g1` or `a7b8n`. Send diagnostics to stderr. Exit zero with empty stdout for mate or stalemate. Exit nonzero on errors.
- The runner sorts the oracle output and compares it with the engine's sorted list. Duplicates remain visible. Save the FEN and both lists at the first mismatch.
- The [CLI](../engine/cli.ml) uses `Default` (boxed). Run `dune runtest` for both layouts. Keep Python and any future Prolog oracle in tests only.
