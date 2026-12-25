# Preserved Skua source and measured artifacts

## Recovery on 2026-12-25

The temporary cloud checkout was absent at the start of this recovery. The
previously saved, self-contained Git bundle was recovered from the owner's
Library. Its 156,266 bytes match SHA-256
`009aecf7463e314753eccd89ac19b8ecba8f82dff976d7a4c46813cd61f38f72`.

The original saved commits remain unchanged:

- `4be9ce22246fc6386f47e65358714a13e1467537`: verified source recovery snapshot.
- `e6f61363de0981accbd2967977359d101e81e8d6`: paired opponent audit, cut matrix,
  fixed schema and evidence verifier. This is the measured source commit.
- Measured source tree: `d0bddb1094c2663597adbae57b345997d742fb67`.

This additional commit preserves the previously generated artifacts and this
handoff. It does not alter any of the 74 existing tracked source files. No
engine rebuild, new game, new benchmark or new engine feature was performed
during this recovery.

## Files and integrity

`bench/out/` contains the exact 35 files recovered from the saved round-2 audit
ZIP, including its original 34-entry checksum manifest. The complete matrix is
also mirrored byte-for-byte to its original `bench/matrix/` path. The copy under
`bench/out/matrix/` keeps the published package and its checksum paths intact.

Recovered evidence includes 100 complete games, 50 opposite-color opening pairs,
W/D/L 0/2/98, raw PGN, per-move CSV, actual UCI-option logs, 32-position depth-4
ablation, and a 480-search / 384-comparison matrix. These are preserved historical
measurements, not a new execution or a proof of playing strength.

The source bundle passed `git bundle verify` and `git fsck --full --strict`.
All 34 archived artifact checksums and sizes match. Pair IDs, colors, FENs and
W/D/L were recounted from the preserved CSV. The previously recorded legal-PGN
and schema checks remain in `bench/out/verification.json`; they were not rerun
as a new benchmark. Older wording in `docs/CLAIMS.md` about missing Stockfish
describes the pre-round-2 export; the preserved round-2 summary is authoritative
for this measured run.

## Historical commands

The earlier turn executed the following commands in the original environment.
The toolchain directory and installed opponent are not part of this source
bundle. The JSON metadata records all effective budgets, options and pins.

```sh
source ../.toolchain/env.sh
make audit-export AUDIT_ARGS='--output bench/out --stockfish ../.opponents/stockfish-19/stockfish --stockfish-sha256 0f83d24cc46d2c66c60f16001af5444873bc112b7d028594513426894c12da19 --match-budget nodes --match-nodes 20000 --run-label round2 --prior-exports-unavailable --recovery-note "Recovered exact source tree b507642dde86942f5eef87b55608bfe252e32c34 from GitHub object d1d830b9f0a6a11815afe9e424ff779e8efe4310 into a new root snapshot. Original export bytes and original local Git ancestry were unavailable. All measurements here are new executions."'
python bench/run_matrix.py --output bench/matrix
```

`make audit-export` performed the invariant gate, 32-position baseline/all-cuts
ablation at default depth 4, and 50 openings with both colors against the pinned
Stockfish 19 binary at 20,000 requested nodes per move. The separate matrix used
depth 4, depth 5 and 20,000 nodes, five configurations, Hash 16 MB, Threads 1 and
seed 20261225. Actual opponent node overshoot is retained in the raw move CSV.

## GitHub handoff boundary

At recovery inspection, GitHub `feat/skua-v1-bench` and
`handoff/workload-68e4a6b` both pointed to
`632765e29492f369711d1329c5af9153d4270dbe`. Its exact 54-file base tree was fetched
through the authorized connector and verified as
`cc63e7463b869a8fd4a5c18aead5266ced6d9829` for the full-patch comparison.

The saved source has a separate recovery root. Publishing it without rewriting
history requires preserving that root and joining the remote base with a merge;
an ordinary direct push of the unrelated branch is not a fast-forward. Do not
force-push, squash the saved commits, or replace a remote head that has advanced.

The terminal in this recovery environment has no GitHub credentials. A source
commit or report commit stored only in this bundle is not claimed to be on
GitHub. The delivery contains a full bundle, a complete binary patch against the
verified remote base tree, an exact file list, and a guarded publishing helper
for an authenticated checkout. No merge into the default branch is authorized
by this handoff.
