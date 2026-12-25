SKUA ROUND 2 — 2026-12-25

Fresh measurements after the earlier temporary exports became unavailable.
Code commit: e6f61363de0981accbd2967977359d101e81e8d6
Run status: CHECKED_AND_MEASURED
Stockfish paired-game W/D/L: 0/2/98
Complete pairs: 50; counted games: 100
Censored: 0; timeouts: 0; errors: 0

summary.json is the v2 audit summary. audit_report.html embeds that summary.
stockfish_games.csv and .pgn contain actual measured games. stockfish_moves.csv
retains actual per-move node counts and score bounds; stockfish_options.jsonl
records actual transmitted option commands. Opponent nodes may overshoot the
requested node limit; the raw counts are retained.

matrix/ contains the separate 480-search, 384-comparison ablation over 32 FENs,
five configurations, depths 4 and 5, and a 20,000-node cap. Matrix and matches
were executed sequentially. Host timings are single observations, not a
controlled hardware comparison. Fewer nodes do not establish stronger play.

verification.json and matrix_verification.json check finite consistency of the
provided data, hashes and legal moves. They are not execution attestations or
formal proofs. The independent-pairs assumption of the pair Hoeffding interval
is not established by this fixed, related opening corpus. Bootstrap intervals
may degenerate at a boundary; Wilson is a marginal binomial reference.

Allocation checks are native OCaml finite measurements: warmed make/unmake
(10,000 iterations), perft depth 3, and warmed negamax with a fresh TT at depth 3
with cuts off and depth 5 with all cuts. Setup, clocks, protocol and reporting
are excluded from the recorded search-kernel scope. Exact recorded counters
are in invariants.json and search_checks.json. No universal zero-allocation
proof is asserted.

stockfish_installation_provenance.json records the earlier installation check;
its 'no tournament run yet' statement belongs to that installation moment.
The completed match is described by summary.json and the raw match artifacts.

The bundle import check concerns the separately retained private source bundle.
This public package contains audit artifacts and corpus data only.

For byte-exact checksums, extract skua-audit-round2.zip. Web hosting may redirect
HTML URLs and inject hosting JavaScript into served HTML; the ZIP preserves
the original standalone HTML. JSON, CSV and ZIP are direct public downloads.
The older /replay/ URLs remain available and refer to a separate fresh replay.
