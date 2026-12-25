I do not have web access in this chat. Every paper below is listed from memory, marked UNVERIFIED, with exact search terms for Claude to verify before any citation enters the repo. No numbers or links are invented.

1.

⚬ GAP: G1 Pruning
⚬ PAPER: Experiments with Multi-Cut Pruning in Alpha-Beta Search — Yngvi Björnsson and Tony Marsland, 1998/1999, ICCA Journal / Advances in Computer Games (UNVERIFIED; search: "Multi-Cut Pruning" Björnsson Marsland ICCA).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: Before fully searching a node at depth d, search the top M moves to a reduced depth d - 1 - R. If at least C of them fail high (\ge \beta), prune the entire node immediately.
⚬ RESULT: UNKNOWN
⚬ FIT: Pure CPU, zero allocations, 1 thread. Could miss tactics at very low depth if R is too aggressive or move ordering is weak.
⚬ PLAN ITEM: P5 (greedy queue) — add Multi-Cut as a single gated pruning patch after ordering/SEE exist.
⚬ TEST: Compare Multi-Cut vs. baseline at equal nodes on fixed pairs; reject if tactical test positions lose accuracy or pair score drops.
⚬ CONFIDENCE: medium

2.

⚬ GAP: G1 Pruning
⚬ PAPER: Null-Move Pruning with Verification Search (Adaptive/Verified Null-Move Pruning) — Omid David-Tabibi and Nathan S. Netanyahu, 2002, ICGA Journal (UNVERIFIED; search: "Verified Null-Move Pruning" Tabibi Netanyahu ICGA 2002).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: When a reduced null-move search fails high (\ge \beta), perform a reduced-depth normal verification search instead of trusting the cutoff blindly. This catches zugzwang and certain endgame traps while keeping most null-move savings.
⚬ RESULT: UNKNOWN
⚬ FIT: Tiny code footprint in plain OCaml; directly protects low-depth/endgame soundness. Overhead can hurt if triggered in easy middlegame positions.
⚬ PLAN ITEM: P5 — pair with null-move pruning as a safety variant.
⚬ TEST: Equal-node paired match + zugzwang/endgame suite; reject if nodes-to-depth spikes without improving endgame/pair results.
⚬ CONFIDENCE: high

3.

⚬ GAP: G2 Quiet or dangerous
⚬ PAPER: Singular Extensions: Adding Selectivity to Alpha-Beta Searching — Thomas Anantharaman, Murray Campbell, and Feng-hsiung Hsu, 1990, Artificial Intelligence (UNVERIFIED; search: "Singular Extensions" Anantharaman Campbell Hsu 1990).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: If one move at a node scores substantially higher than all other legal moves by a margin, extend that single forcing move by one ply. All other moves stay at normal depth, focusing budget where a position is tactically sharp.
⚬ RESULT: UNKNOWN
⚬ FIT: Works on 1 thread with standard alpha-beta. Expensive if triggered too often at low depth with noisy evaluation.
⚬ PLAN ITEM: P5 — test as a selective extension after TT move ordering is stable.
⚬ TEST: Equal-node paired test against baseline + tactical puzzle set; reject if NPS/depth drops more than tactical gain compensates.
⚬ CONFIDENCE: high

4.

⚬ GAP: G3 Evaluation tuning
⚬ PAPER: Tuning of Chess Evaluation Functions Using Gradient Descent (Texel's Tuning Method) — Peter Österlund, 2014 (documented on Chess Programming Wiki; UNVERIFIED; search: "Texel's Tuning Method" Peter Österlund).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: Fit handcrafted evaluation parameters by minimizing mean squared error between a sigmoid of the quiescent evaluation score and actual game outcomes (1, 0.5, 0) from Skua's own games. Use L2 regularization (ridge) so small datasets do not overfit rare weights.
⚬ RESULT: UNKNOWN
⚬ FIT: Plain OCaml offline loop, zero neural nets, zero Stockfish labels. Overfits easily with only a few thousand games unless heavily regularized and cross-validated.
⚬ PLAN ITEM: P5 / P3 — offline parameter tuner run between matches, never during one.
⚬ TEST: Fit on 80% of Skua games, validate MSE on held-out 20%; then gate the tuned weights in paired matches. Reject if held-out MSE or pair score worsens.
⚬ CONFIDENCE: high

5.

⚬ GAP: G4 Testing
⚬ PAPER: Sequential Analysis (Wald's Sequential Probability Ratio Test, SPRT) — Abraham Wald, 1945/1947, Annals of Mathematical Statistics / Wiley (UNVERIFIED; search: "Sequential Tests of Statistical Hypotheses" Abraham Wald 1945).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: After each game pair, update the log-likelihood ratio (LLR) comparing H_1 (patch improves score by \text{elo}_1) against H_0 (no gain, \text{elo}_0). Stop immediately when LLR crosses the upper or lower boundary, minimizing games spent on obvious wins or losses.
⚬ RESULT: UNKNOWN
⚬ FIT: Simple arithmetic in OCaml or Python; matches Gabriel's greedy 400-pair cap by stopping early on big gains/losses. Repeatedly retesting parked/bundled patches inflates false positives unless \alpha is adjusted (e.g., Bonferroni or fresh holdout bundle).
⚬ PLAN ITEM: P2 (paired audit log) and P5 (greedy queue) — emit LLR per pair and enforce a hard 400-pair cap.
⚬ TEST: Replay the 50 rescued pairs through the SPRT calculator and verify deterministic boundary checks; reject if stopping rules allow peeking without logging.
⚬ CONFIDENCE: high

6.

⚬ GAP: G5 Error memory
⚬ PAPER: Learning to Play Chess Using Explanation-Based Generalization / Rote Learning — No single clean, modern, 1-thread CPU non-NN paper fits Skua's exact "own mistakes without a stronger teacher" constraint.
  ⚬ Best adjacent lead: On-line Learning in Chess — Jonathan Baxter, Andrew Tridgell, and Lex Weaver (TDLeaf(\lambda)), 1998/2000, Machine Learning (UNVERIFIED; search: "Learning to Play Chess Using Temporal Differences" Baxter Tridgell Weaver 2000).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: Compare the search evaluation at the root with the backed-up leaf evaluation later in the game (temporal difference error) to adjust weights without a stronger teacher.
⚬ RESULT: UNKNOWN
⚬ FIT: Works on 1 thread with classical weights, but uses online/batch TD updates rather than an explicit mistake database. Risk of chasing Skua's own blind spots.
⚬ PLAN ITEM: P6 (error memory) — use as an alternative weight-update signal alongside deeper self-search mistake tagging.
⚬ TEST: Update weights on one batch of self-play games and gate against the previous accepted Skua build; reject if paired score drops.
⚬ CONFIDENCE: high (exists) / low (exact fit for explicit mistake memory)

7.

⚬ GAP: G6 Specialists
⚬ PAPER: No good paper found that cleanly matches "select one of several classical alpha-beta search profiles per opening family on 1 thread with unseen-game proof."
  ⚬ Closest adjacent lead: Dynamic Opening Book / Context-Based Search Tuning (general algorithm selection: Rice, 1976, The Algorithm Selection Problem, UNVERIFIED; search: "The Algorithm Selection Problem" John Rice 1976).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: Map observable features of an instance (here: opening family/pawn structure) to the best-performing solver configuration from a fixed portfolio, validated on held-out instances.
⚬ RESULT: UNKNOWN
⚬ FIT: Fits P7 conceptually, but requires enough games per opening family to avoid overfitting the selector itself.
⚬ PLAN ITEM: P7 (specialists) — enforce a strict train/test split by opening family before allowing any selector.
⚬ TEST: Compare selector vs. best single profile on unseen opening families at equal nodes; reject if it loses or ties.
⚬ CONFIDENCE: high (Rice 1976 exists) / low (chess-specific fit)

8.

⚬ GAP: G7 Weak start
⚬ PAPER: Self-Play Learning / Curriculum Learning — Yoshua Bengio, Jérôme Louradour, Ronan Collobert, and Jason Weston, 2009, ICML (UNVERIFIED; search: "Curriculum Learning" Bengio Louradour Collobert Weston 2009).
⚬ LINK: UNVERIFIED
⚬ TECHNIQUE: Order training and evaluation tasks from easiest to hardest so early updates receive informative gradient/score signal instead of near-100% failure noise. Move to harder tiers only after passing a clear threshold on the current tier.
⚬ RESULT: UNKNOWN
⚬ FIT: Directly justifies the Skua sparring ladder (random \to material-only \to node-limited SF \to full SF) with zero NN required.
⚬ PLAN ITEM: P2 / P5 — lock harder ladder rungs until the prior rung's pass gate is met.
⚬ TEST: Compare learning/gating variance on 10k-node vs. 100-node SF on the same patch; reject any patch-gating rung where win+draw rate is too low to separate signal from noise.
⚬ CONFIDENCE: high

Later (fails fit test: NN / GPU / external engine)

⚬ Mastering Chess and Shogi by Self-Play with a General Reinforcement Learning Algorithm (AlphaZero) — Silver et al., 2017 (UNVERIFIED). Fails: neural network, massive compute.
⚬ NNUE (Stockfish/Shogi) — Nasu, 2018 (UNVERIFIED). Fails: neural network / Stockfish exclusion rule.

Three techniques to try first (greedy order)

1. Verified Null-Move Pruning (G1) — cheap, high-leverage pruning with built-in zugzwang protection.
2. SPRT with hard 400-pair cap (G4) — immediately cuts wasted games on obvious wins/losses in P2/P5.
3. Regularized Texel-style tuning (G3) — fastest path to fixing gross handcrafted evaluation weights using Skua's own games.

Gap with the weakest evidence

G6 (Specialists) — no strong chess-specific, 1-thread, non-NN paper was found for selecting search profiles per opening family.

One idea nobody asked about

Freeze a "regression shield" suite of 200–500 positions from Skua's own worst losses (mate-in-2/3s, hanging pieces, forced wins) and run it before every paired match as a 5-second sanity gate. It rejects catastrophically buggy pruning patches immediately without spending a single game pair.