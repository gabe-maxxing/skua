# Why do mirrored positions do different work?

[Benchmark protocol](README.md) · [Experiments to try](../docs/performance/IDEAS.md)

**CHECKED** on the [Phase 0 source](https://github.com/gabe-maxxing/algorab/tree/741625d5c944f0bb7781694477d348ac1177844f/engine)
with OCaml 5.3.0 and Python 3.12.14. This diagnostic separates membership
tests in [piece lookup, short attacks and king location](../engine/chess.ml).
The calls include rejected candidates and exclude parsing. Use the original
build for timing because instrumentation can change compiler decisions.

## Replay

From the repository root, add counters to a disposable copy. The script
stops if it no longer recognises the call sites. Run on a 64-bit host.

```sh
set -eu
d=_build/reads
mkdir -p "$d"
python3 - <<'PY'
from pathlib import Path
src = Path("engine/chess.ml").read_text()
names = ["lookup", "nearby", "king_scan"]
for name, index in zip(names, ["p", "c + kind", "c + 5"]):
    site = f"B.has pos.boards.({index})"
    assert src.count(site) == 1
    src = src.replace(site, f"(incr {name}; B.has) pos.boards.({index})")
assert src.count("B.has") == 3
pre = "".join(f"let {name} = ref 0\n" for name in names)
Path("_build/reads/probe.ml").write_text(pre + src)
PY
cat >> "$d/probe.ml" <<'ML'

let () =
  let input = open_in "oracle/corpus.fen" in
  List.iteri (fun i expected ->
    let pos = Default.of_fen (input_line input) in
    List.iter (fun count -> count := 0) [lookup; nearby; king_scan];
    let leaves = Default.perft pos 3 in
    if leaves <> expected then failwith "unexpected depth-3 leaf count";
    Printf.printf "%d %d %d %d %d %d\n" (i+1) leaves
      !lookup !nearby !king_scan (!lookup + !nearby + !king_scan))
    [8902; 97862; 2812; 9467; 9467];
  close_in input
ML
ocamlopt -c -o "$d/bitboard.cmx" engine/bitboard.ml
ocamlopt -I "$d" "$d/bitboard.cmx" "$d/probe.ml" -o "$d/probe"
"$d/probe"
```

## Output

Columns follow the first five [corpus lines](../oracle/corpus.fen) at depth 3.
The last column counts calls to `B.has` on the boxed layout.

```text
line leaves lookup   nearby  king_scan total
1    8902   851190   103142  69970     1024302
2    97862  11688460 1175874 620675    13485009
3    2812   721430   34250   115326    871006
4    9467   1017098  102232  93936     1213266
5    9467   1300572  102248  668368    2071188
```

**CHECKED** — lines 4 and 5 reverse ranks, colours and turn. They have
equal leaves but differ by 857,922 membership tests. Of these, 574,432
come from `checked`, which scans for either king from a1, and 283,474
from `at`, which tries white masks first. The remaining 16 are short attacks.

**Hypothesis** — scanning ranks from the moving side’s home rank could
reduce the gap with no new position fields. Compare against caching the
king squares and a control with the original scan. Counts describe work.
Only an uninstrumented, paired timing run can establish a speed change.
