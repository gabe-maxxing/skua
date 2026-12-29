# GenomeFile before tapering

Apply after-see.patch to a clean e32cc65 checkout using git apply, then run make test with OCaml 5.3.0. The source patch is separate from the current engine, which already includes two additional taper weights. Use the default file printed by the binary under test.

Each row below compares the unmodified engine with its option-enabled version both without a file and with its own --genome-default output. Each set has 32 positions at depth 4 in fresh processes, with the three cuts disabled and enabled. All 64 moves, scores and node counts matched within each row.

| Engine | Cuts off | Cuts on |
|---|---:|---:|
| b615779 | 486601 | 323499 |
| e32cc65 | 336282 | 205769 |
| 615bea3 | 340140 | 198876 |

The engine interface has no strength verdict. Match decisions require the corrected draw rule.
