# Algorab
Phase 0 of an OCaml chess rules engine. Research goal — higher Elo than
stable Stockfish under fixed time and memory budgets with a smaller footprint.
Search, playing strength and formal verification remain future work.

[Start here](docs/START-HERE.md) · [Claims and evidence](docs/CLAIMS.md) · [Architecture](docs/ARCHITECTURE.md)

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

Use Python 3.12.14 for the test tools. Run the benchmark on Linux.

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
