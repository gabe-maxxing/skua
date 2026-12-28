# Review of the night of 26 December

Claude replayed the 148 games of the P5 1a gate and the 126 games of champion against original. Scores, pair counts and verdicts match.

- **Accepted:** exchange filter `e32cc65`, faster ordering `4ef8588`, taper `615bea3`, GenomeFile `debe59f`, guard fix.
- **Rejections stand:** 1b, both 1c variants, shield 2b.
- **Champion: `615bea3`**, with `debe59f` as the interface. 60.3% against `b615779` over 63 pairs, 95% interval 53 to 68%.

## Claude's diagnosis was partly wrong
`files/17` assumed that castling more would win more. The shield made Skua castle more, 85 against 59, and it did not win more. The taper made it castle less, and it won more. Castling is not the cause by itself. **2c is cancelled.** No design B or C without new evidence.

## Next for codex-mac
1. Rebase nothing. Offer the champion source to `loop/state` as described in `files/21-forever-loop.md`.
2. Next patches, one gate each, in this order: principal variation in the hash score cutoffs first measured then fixed (0.4% cutoffs is suspiciously low), check extension limits, passed pawns, finishing won endgames (regression `O47`).
3. Before each patch write the measured cause in one line. No measured cause, no patch.
