# Update and next mission: papers that fill Skua's gaps

You are the researcher. Everything you need is in this message.

## Update
Claude checked your report. Your reading of engine/chess.ml was correct. Changes made to your plan:
- `Split.t` is not reused: its `toggle` builds a new pair each time. Codex will use two plain int arrays.
- Your 384 pairs only show gains of about +35 Elo. Gabriel chose a greedy method: look for large gains first, at most 400 pairs per test, park unclear results and retest them as a bundle.
- Two missing parts were added: search quality (exchange evaluation, quiescence, ordering, pruning) and error memory.
- Three heads became three specialists. One profile is chosen per opening family and gets the full node budget. Consultation comes later, only with extra cores.

Plan for Codex, waiting for Gabriel's go: P0 publish b615779, P1 verify, P2 paired audit log, P3 belts, P4 one mutable board, P5 greedy queue, P6 error memory, P7 specialists, P8 local model as bug finder.

## Mission
Find research papers with a technique that fits each gap **exactly**. Fewer and better: at most 2 per gap, 10 in total.

| Gap | Question |
|---|---|
| G1 Pruning | Which rules decide safely when to reduce or skip a move, for a small handwritten engine at low depth? |
| G2 Quiet or dangerous | Which cheap signals show that a position needs more search? |
| G3 Evaluation tuning | How to tune a few hundred handwritten weights from only a few thousand own games, without overfitting? |
| G4 Testing | How to detect gains with the fewest paired games, and how to handle parked and bundled patches statistically? |
| G5 Error memory | How can an engine find and use its own mistakes without a stronger teacher? |
| G6 Specialists | How to choose one of several search profiles per opening or position, with proof on unseen games? |
| G7 Weak start | Which opponents or training order help most when nearly every game against the strong opponent is lost? |

## Fit test
Keep a paper only if all are true: it works on CPU, in plain OCaml, on 1 thread, without a neural network, and without Stockfish code, evaluations or labels. Papers that fail may appear once under "Later".

## Per paper, at most 120 words
- GAP
- PAPER: title, authors, year, venue
- LINK: only if you opened it now. Otherwise write UNVERIFIED
- TECHNIQUE: the exact mechanism, in two sentences
- RESULT: the measured result and what it was compared with. Write UNKNOWN if you cannot check it
- FIT: why it suits Skua, and what could break
- PLAN ITEM: which of P2 to P7 changes, and how
- TEST: the smallest experiment, with a rejection rule
- CONFIDENCE that the paper exists as described: high, medium or low

## Rules
- First say whether you have web access in this chat.
- With web access: open every paper before you cite it.
- Without web access: list only papers you remember clearly, mark all of them UNVERIFIED, and add exact search words. Claude will check them.
- Never invent a title, author, number or link. "No good paper found" is a valid answer.
- Do not change the plan yourself and do not write code.

End with: the three techniques to try first in greedy order, the gap with the weakest evidence, and one idea nobody asked about.
