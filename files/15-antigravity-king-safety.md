# antigravity: scout report on king safety

This prompt is complete. You need no repository access.

Skua is a small handwritten OCaml chess engine without neural network: alpha-beta search, quiescence, tapered evaluation. Evidence: in 340 of 602 different games against Stockfish 3 it never castled. In 100 games against Stockfish 19, 27 losses had a big mistake with the king still in the centre. In 82 of 98 decisive positions it saw no problem even with 25 times more search. So the evaluation is blind there.

Question: what is the smallest king safety evaluation that fixes this?

Compare exactly three designs, from cheapest to richest:
A. Pawn shield, open files near the king and loss of castling rights.
B. A plus attackers counted in the king zone.
C. B plus safe checks and a non-linear danger curve.

For each: terms, needed board information, estimated cost per evaluation (many bit operations or few), interaction with middlegame and endgame weights, and the most likely way it makes the engine worse, for example refusing good attacks or castling into an attack.

Then: ten test ideas, each a type of position with the expected direction of the score. Describe them in words. Do not write FEN strings from memory.

Rules: describe ideas, do not copy code or weights from Stockfish or any other engine. Name author, title, year and link per source. Mark a source you did not open as NOT VERIFIED. Unknown is a valid answer. Invent no numbers.
At most two pages. End with one recommendation and what would prove it wrong.
