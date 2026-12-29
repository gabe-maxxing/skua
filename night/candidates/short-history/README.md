At debe59f on 50 fixed openings with all cuts, 20k nodes, 16 MiB, 11,813 depth- and bound-qualified non-PV hits were blocked at clocks 0–4 by context, versus zero blocked by PV alone.

bins.json lists mutually exclusive counts per opening in this order. A fresh process per position reproduced the champion move, score, node and qnode counts.

1. Miss 77329
2. Insufficient depth 15992
3. Bound unusable 1044
4. Cut 4474
5. PV only 0
6. PV plus context 0
7. Null subtree 1
8. Other context rejection, halfmove clock 0–4 inclusive 11813
9. Same at 5–10 inclusive 2115
10. Same above 10 19

These counts are upper bounds on opportunities. They do not establish that the histories agree.

## Short history candidate 70cdba1

The parent remains debe59f. Each score is qualified by the current board and an exact encoding of the last zero to four reversible moves since the counter reset. Null branches, incomplete history, changed castling rights and longer histories are excluded. PV restrictions remain unchanged.

On the same 50 openings with three deterministic probes per candidate position, moves matched the parent. TT cuts rose from 4,474 to 9,093 in one pass. Quiescence share fell from 88.7213% to 88.4845%, median completed depth stayed at 4. E01–E05 growth declined from 2.37885 to 2.36381. Both builds solved all 40 mate fixtures. Median UCI nodes/s over ten openings repeated three times were 172,294 and 174,762 on battery. These measurements do not decide strength. A fresh paired gate is pending.

Apply engine.patch to a clean checkout of 7cb26b6 and run make test. The reference 70cdba1 is a local identifier. The previous trial used the old draw rule and has no verdict. Wait for corrected patch decisions before a fresh gate.
