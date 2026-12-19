# Component boundaries

| Component | Job | When |
|---|---|---|
| engine/ (OCaml) | Bitboards, move generation, later search and UCI | Runtime |
| lang/ Kaoly 2 | English strategies, contracts and budgets compiled to OCaml. Design only | Build |
| proofs/ Rattle | Compare fast move generation with a slow spec. Plan only | Research |
| oracle/ | Independent legal moves via python-chess, later Gabriel’s Prolog bot | Test |
| bench/ | Throughput, allocation, GC and memory. Later Elo vs Stockfish | Measurement |
| Kaoly 1 bridge (external, [pinned](https://github.com/gabe-maxxing/kaoly/tree/7bfd9c83070eb46a82b192a8b9a52b21aa0de6c5)) | Registry, typed pipelines and agent handoff | Build |

CHECKED — [tests](../test/perft.ml) exercise [FEN → piece masks → candidate moves → king safety → legal children](../engine/chess.ml).
Each child keeps a separate board array. Undo returns the saved parent.
Perft counts paths of a given length. Divide groups them by first move.
Input assumes a reachable chess position. Parsing checks syntax and selected
invariants without reconstructing game history.
