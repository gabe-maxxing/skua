# Paper check, 2026-12-26

Input: `files/07-antigravity-papers-report.md`, written from memory. Checked through abstracts, preprints and secondary pages, not full reads.

| Lead | Exists | Verdict | Reason |
|---|---|---|---|
| [Verified null-move](https://arxiv.org/abs/0808.1125), David-Tabibi and Netanyahu 2002 | Yes | **Use** in P5.4 | Authors report a smaller tree and better tactics than standard null-move with R=2, and most zugzwangs detected |
| [Texel tuning](https://www.chessprogramming.org/Texel%27s_Tuning_Method), Österlund 2014 | Yes, a forum method, not a paper | **Later**, small scale | Described with 64,000 games. A few thousand games support only a few weights |
| [TDLeaf / KnightCap](https://arxiv.org/abs/cs/9901002), Baxter, Tridgell, Weaver | Yes. Correct title: "Learning to Play Chess Using Temporal Differences" | **Use the lesson** in P6 | 1650 to 2150 in 308 online games. Authors credit varied online opponents rather than self-play |
| [Multi-cut](https://webdocs.cs.ualberta.ca/~tony/RecentPapers/tcs99.pdf), Björnsson and Marsland | Yes. Correct title: "Multi-Cut αβ-Pruning in Game-Tree Search" | **Park** | Needs good move ordering first |
| Singular extensions, Anantharaman, Campbell, Hsu 1990 | Yes | **Park** | Costly verification searches |
| SPRT, Wald 1945 | Known, not rechecked | Already in the plan | |
| Algorithm selection, Rice 1976 | Yes | Framing only | Not evidence for chess profiles |
| Curriculum learning, Bengio et al. 2009 | Yes | Not evidence for belts | About training learners, not about measuring engine patches |

Corrections: a selector keyed on opening family cannot be tested on families it never saw. Split by game within each family instead. L2 regularisation is an addition by the report, not part of the original Texel description as checked here.

Accepted new idea: a regression shield of Skua's own worst mistakes.

## Added by claude: when to doubt a cut
[First Experimental Results of ProbCut Applied to Chess](https://www.cs.ubc.ca/~jiang/papers/mpc_main.pdf), Jiang and Buro 2003. Abstract and secondary summary checked. Used for the doubt rule in P5.4.
No further broad paper round before P1. The next research question comes from measured failures.
