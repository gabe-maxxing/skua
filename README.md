# Algorab
OCaml chess rules and the single-search-worker **Skua v1.0** UCI engine.
The immutable Phase 0 implementation remains the exhaustive reference control.
The mutable engine adds search and an auditable benchmark export. Playing
strength and formal verification are not established by the correctness tests.

[Start here](docs/START-HERE.md) · [Skua implementation](docs/SKUA-V1.md) · [Claims and evidence](docs/CLAIMS.md) · [Audit protocol](bench/AUDIT.md)

## Play, test and export

This implementation branch is `feat/skua-v1-bench`, based exactly on
`632765e29492f369711d1329c5af9153d4270dbe` from `handoff/workload-68e4a6b`.
After the pinned setup below:

```sh
make build
make test
_build/default/engine/skua.exe
make audit-export
```

Use the executable with a UCI GUI, or send `uci`, `isready`,
`position startpos`, then `go depth 5`; wait for `bestmove` before `quit`.
`go nodes 100000` and `go movetime 100` select alternative limits.
`stop` and `isready` work while searching. `Hash` is a TT budget in MB;
`Threads` advertises and accepts **1**. Ponder and root `searchmoves` are outside
this MVP. The three experimental cuts default to **false**:

```text
setoption name EnableNMP value true
setoption name EnableLMR value true
setoption name EnableFutility value true
```

The corresponding startup switches are `--enable-nmp`, `--enable-lmr`, and
`--enable-futility`. Changing a cut option clears the TT.

`make audit-export` performs a clean release build, retains its actual compiler
commands, checks invariants, and runs the audit. It writes:

- `bench/out/summary.json` (at most 20,000 bytes) and standalone `audit_report.html`;
- `bench/out/ablation_nodes.csv`: 32 paired baseline/cuts positions;
- `bench/out/stockfish_games.csv`, `stockfish_games.pgn` and per-move CSV;
- raw invariant/search checks and build commands.

The default audit uses depth 4, Hash 16 MB, Threads 1 and seed `20261225`.
Override with `make audit-export AUDIT_ARGS='--budget nodes --nodes 100000'`.
Stockfish is used only when already installed, with 50 openings and both colors.
If absent, its status is `SKIPPED: stockfish not found`; W/D/L and intervals are
null. Node savings do not establish stronger play. See [the audit protocol](bench/AUDIT.md)
for draw claims, censored games, paired statistics and replay pins.

Share the JSON/HTML and raw files directly. The feature branch stays in the
private repository; this helper does not publish to Pages or create a Gist.

## Build and check

Use opam 2.3.0 on a 64-bit host.

```sh
opam switch create . ocaml-base-compiler.5.3.0 --no-install
eval "$(opam env)"
opam install dune.3.17.2 ocamlformat.0.27.0
dune build
dune runtest
dune exec engine/cli.exe -- perft 4
dune exec engine/cli.exe -- divide 3
dune build @deep
```

Append a quoted six-field FEN to select another position.
The manual deep target adds depth 5 for both layouts.

## Independent checks and measurement

The original oracle runtime pin is Python 3.12.14. The recorded local Skua run
uses Python 3.12.16 and marks that deviation in its metadata. Oracle packages
remain pinned exactly. Run the benchmark on Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install python-chess==1.999 chess==1.11.2
oracle/legal "$(head -1 oracle/corpus.fen)"
oracle/compare oracle/python-chess oracle/corpus.fen
bench/run > _build/algorab.csv
python3 bench/summary.py < _build/algorab.csv
```

[Experiment protocol and data](experiments/001-64th-bit/)
