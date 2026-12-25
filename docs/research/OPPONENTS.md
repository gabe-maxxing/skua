# Opponent and comparison protocol

[Start here](../START-HERE.md) · [Search specialists](SPECIALISTS.md)

Future proposal. Begin only after independent search, evaluation, clocks and UCI
play work. Ask Gabriel before adding any match tool or dependency.

## What would count as stronger and lighter?

- Start with paired self-play against a frozen Algorab build. Change one policy.
- For an external match, freeze the [latest stable Stockfish release](https://github.com/official-stockfish/Stockfish/releases)
  at registration. Record the exact tag, binary digest, options and CPU target.
  Keep Stockfish external. Exclude its code, weights, evaluations, analysis
  and derived training labels from Algorab. Use game results for evaluation.
- Record hardware, operating system, cores, time control, total process memory
  cap and enforcement method. Count tables, executable pages and network memory
  in each process's footprint. A hash setting alone cannot certify the cap.
- Freeze a hidden opening set, play both colours per opening and alternate
  execution order. Count time forfeits. Report a launch failure as infeasible.
- Register the game count, decision rule and uncertainty method before testing.
  Report wins, draws, losses, paired scores and a confidence interval clustered
  by opening. Include raw games, launch commands, peak RSS and timeouts.
- Require evidence of both a positive head-to-head score margin over 50% and
  lower peak RSS under the same constraints. Report inconclusive outcomes.
  Keep perft throughput separate from playing strength.

## What could Othello teach us?

| Primary reference | Proposed chess experiment | Failure to watch |
|---|---|---|
| [Edax](https://github.com/abulmo/edax-reversi) | Compare independent directional mask generation with a slow ray walk on each CPU | Chess pins and king safety need their own checks |
| [Buro, ProbCut](https://skatgame.net/mburo/ps/probcut.pdf) and [Multi-ProbCut](https://skatgame.net/mburo/ps/improve.pdf) | Estimate when shallow search predicts a deep cutoff | Rare sacrifices can reverse a shallow score |
| [Jiang & Buro, ProbCut in chess](https://www.cs.ubc.ca/~jiang/papers/mpc_main.pdf) | Compare one cutoff test with several probes at increasing depths | Earlier engine-specific results cannot predict our match score |

First log hypothetical cutoffs while completing the original search. On unseen
games, measure false cuts and missed mates by position type, plus probe cost.
Use Algorab’s deeper search as a fallible reference and check forced mates
independently. Only then consider a paired match with pruning enabled.
