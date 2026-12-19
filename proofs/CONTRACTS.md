# Contracts to challenge

[Verification plan](README.md) · [Toolchains](TOOLCHAINS.md) · [Rules trace](../docs/RULES.md)

All statements below are **open goals**. A fixed test set cannot establish a
universal theorem. Review the assumptions and try to construct a wrong
implementation that would satisfy each statement.

## 1 · Board representation

Let S be a subset of {0,…,63}. Define its encoding independently of the
implementation. Bit 0 means a1, bit 62 means g8 and bit 63 means h8.
Boxed uses a 64-bit pattern. Split uses all 63 native bits of the first word,
including its sign bit, and a second integer constrained to 0 or 1 for h8.

For either [layout](../engine/bitboard.ml), require empty to encode the empty
set. For every b encoding S and every i,j in range, require

```text
has(b,j)           = (j ∈ S)
has(toggle(b,i),j) = (j ∈ S) XOR (i = j)
```

Also require that the result has a valid encoding of the new set. Returning
the input unchanged passes a double-toggle test. Consistently permuting
indices can fool a round trip through the same accessor. See the [finite check](TOGGLE-CHECK.md).

## 2 · Legal moves and state transitions

| Target for every related reachable pair | Witness to try |
|---|---|
| Exactly one king per side, disjoint piece masks and consistent turn, rights, target and bounded clocks | A castle clears both rights for the moving side. A capture on a rook corner can remove the other side’s right. |
| Attacks agree square by square with independent geometry and occupancy rules | A [pinned knight](../docs/RULES.md#a-pinned-piece-still-attacks) attacks a square it cannot legally visit. |
| Every emitted move is legal, every legal move appears once, including promotion identity | [Two en passant fixtures](../oracle/corpus.fen#L8-L9) require opposite answers. Count all four promotions. |
| Successors agree after all changes. The parent stays unchanged and undo restores it | Returning a saved parent can hide a forgotten capture. Inspect the [child FEN](../test/perft.ml) before undo. |

Treat [FIDE Article 3](https://handbook.fide.com/chapter/E012023) as the human
reference. An illustrative [Rocq lemma for attacks](https://github.com/emarzion/coqchess/blob/cb4e706b86737245dc977f4df934dd9a6ea2d0b1/theory/Chess/Chess.v#L3558-L3560)
has a [piece type without pawns](https://github.com/emarzion/coqchess/blob/cb4e706b86737245dc977f4df934dd9a6ea2d0b1/theory/Chess/Chess.v#L17-L23).
Review the scope of any reused argument.

## 3 · Future decision engine

- For the same finite tree, leaf evaluation and terminal scores, require full-window alpha-beta agreement with minimax. [Nipkow’s formalisation](https://www.isa-afp.org/entries/Alpha_Beta_Pruning.html) gives a precedent. Selective pruning needs its own argument.
- Require a legal move on success, explicit handling of no legal moves and exhausted budgets, and debits for all nested [strategy calls](../lang/DESIGN.md).
- Prove that generated OCaml preserves the specified strategy semantics separately. Playing strength and elapsed time require measurement.
