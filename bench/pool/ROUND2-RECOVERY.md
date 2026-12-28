# Restored Round-2 judging pool

The four `judging-round2.*` data/provenance files were recovered byte-for-byte
from the saved Round-2 handoff, not generated again in this draw-rule update.

- Archive SHA-256: `754663f99b7571d7b18b7b56c24b628b25f52240d9006fffddb69ee8d4bd0c67`.
- TSV SHA-256: `1d49c2106bfcb276b63b1fc94d859113282d0d13e60d6131711f9c47729cb5ca`.
- 20,000 rows and unique IDs; 10,000 White-to-move and 10,000 Black-to-move.
- All positions valid; zero canonical legal-EP position overlaps and zero ID
  overlaps with `positions.tsv`; combined pool 24,400 positions.
- Original pool SHA-256: `ce5997fa59e2fe270cb777c01d6aba860e83ee8f6ad1f65dbdab65b50c25fe8c`.

The original manifest and verification file preserve generation provenance,
seeds, Skua-only score filtering and historical full-prefix checks. This recovery
rechecked file identity, position validity and uniqueness. It did not rerun every
prefix, mate-in-one filter or engine evaluation. No Stockfish scores enter this pool.
The historical generator source commits named in the manifest belong to the
separate Round-2 handoff; this import does not claim a new generator execution.

Pass both pools to `judge.py` or `public_matches.py`. Reservations check IDs and
canonical positions, including prior reservations; a new label does not make an
exposed position unseen. Later games may still reach the same final position.
