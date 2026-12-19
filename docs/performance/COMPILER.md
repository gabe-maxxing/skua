# Inspect the native compiler output

[Experiment ideas](IDEAS.md) · [OCaml bitboards](../../engine/bitboard.ml) · [Bench protocol](../../bench/README.md)

**CHECKED** — on Linux x86-64, OCaml 5.3.0, dune 3.17.2 default profile,
GNU objdump 2.44, [source 741625d](https://github.com/gabe-maxxing/algorab/tree/741625d5c944f0bb7781694477d348ac1177844f/engine).

```sh
dune build engine/engine.cmxa
d=_build/default/engine/.engine.objs/native
objdump -dr "$d/engine__Bitboard.o" | awk '/^[0-9a-f]+ </ {p=/\.toggle_/} p && /sub.*%r15|toggle_.*>:/'
objdump -dr "$d/engine__Chess.o" | awk '/^[0-9a-f]+ </ {p=/\.find_/} p && /caml_apply2|find_.*>:/'
```

Both compiled `toggle` functions contain a 24-byte allocation step
(`sub $0x18,%r15`). The two Split branches have separate sites. Only one
branch executes per update. The inner `find` of `at` references `caml_apply2`.
Call sites and symbols can change with compiler, flags or architecture.

## Three questions

1. **Specialisation.** Compare `Chess.Make` with a statically specialised boxed variant under the same compiler. Inspect `find` for direct bit tests. Measure code size alongside timing. Duplicated code may pressure the instruction cache.
2. **Lifetime.** Inspect the closures around `at`, `iter` and `emit`. Move just one helper to a direct function with explicit parameters. Look for an allocation site disappearing and confirm with [words per leaf](../../experiments/001-64th-bit/results.md).
3. **Layout.** Investigate an isolated OxCaml `int64#` switch only after checking tool compatibility. An unboxed value may require a separate specialised module. Check whether each array, tuple or function boundary reboxes it. Compare stock boxed, OxCaml boxed and OxCaml unboxed separately to isolate compiler changes.

**MEASURED** — the [original experiment](../../experiments/001-64th-bit/README.md)
has boxed and split data only. The optional switch attempt encountered a
[missing autoconf dependency](https://github.com/gabe-maxxing/algorab/pull/1).
No OxCaml result is available. Machine instructions alone cannot establish
the fraction of total runtime or allocation attributable to any one operation.

Background · [Leroy, The effectiveness of type-based unboxing](https://xavierleroy.org/bibrefs/Leroy-unboxing.html) · [OxCaml layout documentation](https://oxcaml.org/documentation/unboxed-types/intro/)
