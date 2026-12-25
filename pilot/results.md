# Workload pilot

MEASURED on 68e4a6b with OCaml 5.3.0, dune 3.17.2, Python 3.12.14, chess 1.11.2.
Linux-6.18.64-x86_64-with-glibc2.41
Random legal games 0–15 train (160 positions), 16–23 test (80 positions).
Predict depth-three leaf counts using legal move count x. No search decisions or Elo tests.
From Algorab root with Python chess installed, run `dune build engine/cli.exe && python3 pilot/workload.py`.
Linear fit uses max(0, 27631.5 + 1451.1358755562533 * (x - 30.10625)).
Test mean absolute error in leaves, lower is better.

- Training mean 10547.51
- x cubed 6932.45
- Linear 5242.22

Model name:                              AMD EPYC 9V45 96-Core Processor

## Replay

Use the pinned versions above. Run from the repository root.

```sh
dune build && dune runtest
python3 pilot/workload.py
cmp pilot/data.csv _build/pilot/data.csv
```

The script writes fresh results under `_build/pilot/`. The CPU above describes the original run.
Each game contributes correlated positions every four plies. Random play may poorly represent competitive games.
The error measures leaf counts only. No timing, pruning or strength benefit was tested.
