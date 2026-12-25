# Can different search policies recover each other’s mistakes?

[Start here](../START-HERE.md) · [Opponent and comparison protocol](OPPONENTS.md)

Future hypothesis. After a single search works, test whether spending part of
its budget on a second search improves the final move on unseen positions.
A chess personality would be a deterministic OCaml policy. Keep research
assistants, prompts and external processes outside the playing loop.

## Change one decision at a time

| Policy | Proposed behaviour | Failure case |
|---|---|---|
| Tactician | Order checks and forcing captures early | A quiet winning move waits too long |
| Defender | Search the opponent’s strongest apparent replies to the leading move first | A quiet refutation escapes the probe |
| El Comodín | Revisit one low-ranked quiet move skipped by the first pass | Novelty displaces a sound continuation |
| Time manager | Reserve a final comparison budget and trigger a second probe only when the leading move changes between completed depths | A stable mistake never triggers a probe |

Compare candidates at a common completed depth with the same evaluator and
legality rules. Keep the last completed baseline move as a fallback.
Charge all probes, selection and cache memory to the same budget.

## Test the value of diversity

1. Compare one full-budget search, two shorter copies with different tie breaks,
   and two distinct policies. Include the strongest individual policy alone.
2. Compare a fixed split against the time manager. Freeze settings before
   testing and hold out entire opening families, including transpositions.
3. On independently checked forced mates, score whether any candidate wins
   and whether the selected move wins. The first is a ceiling visible after
   the test. Record unique rescues and previously solved positions lost.
4. Reject added complexity if coverage improves but final decisions do not.
   Require [equal-budget games](OPPONENTS.md) before discussing playing strength.

## What Claude should challenge

- [Haran, §7.2](https://doras.dcu.ie/17193/1/aidan_haran_20120704093656.pdf)
  compared teams over 24 openings with different search depths and reported a
  repetition issue. Would the result survive equal clocks and both colours?
- [Zahavy et al., pp. 15–16](https://arxiv.org/pdf/2308.09175#page=15)
  selected AlphaZero specialists using other seeds on the same opening.
  Can a cheap selector generalise to a new opening without those outcomes?

Treat both as prior art. A useful contribution would isolate which mistakes
a policy repairs, how the selector recognises them and the cost per repair.

Another candidate signal is the expected benefit of additional computation.
[Russek et al.](https://doi.org/10.1111/cogs.70119) studied human thinking time.
Test a trigger against random activation at the same frequency before assuming
the human observation transfers to an engine.
