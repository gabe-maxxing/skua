import unittest
from pairs import pair_rows, report
from draw_rules import CURRENT, LEGACY


class PairTests(unittest.TestCase):
    def game(self, n, colour):
        return dict(
            run="run",
            pair=n,
            opening=str(n),
            fen=str(n),
            colour=colour,
            score=1,
            final=str(n),
            half=int(colour == "black") + 1,
        )

    def test_incomplete(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            pair_rows([self.game(1, "white")])

    def test_drop_transposed_pair(self):
        games = [self.game(i, c) for i in [1, 2] for c in ("white", "black")]
        games[-1]["final"] = "1"
        rows, dropped = pair_rows(games)
        self.assertEqual((len(rows), dropped), (1, [2]))

    def test_current_rule_counts_all_pairs_despite_same_final_position(self):
        games = [dict(self.game(i, c), draw_rule=CURRENT)
                 for i in [1, 2] for c in ("white", "black")]
        games[-1]["final"] = "1"
        rows, dropped = pair_rows(games)
        self.assertEqual((len(rows), dropped), (2, []))

    def test_mixed_draw_rules_are_refused(self):
        games = [dict(self.game(1, c), draw_rule=CURRENT) for c in ("white", "black")]
        games[1]["draw_rule"] = LEGACY
        with self.assertRaisesRegex(ValueError, "mixed draw rules"):
            pair_rows(games)

    def test_sequential(self):
        for score, expected in [(2, "ACCEPT"), (0, "REJECT"), (1, "REJECT")]:
            self.assertEqual(report([dict(score=score)] * 400, True)["state"], expected)

    def test_cap_and_intervals(self):
        from pairs import sequential, critical

        self.assertEqual(sequential([0, 1] * 200)[:2], ("PARKED", 400))
        for df, value in [(1, 12.7062), (2, 4.30265), (49, 2.00958)]:
            self.assertAlmostEqual(critical(df), value, 4)

    def test_both_uci_clients_keep_history(self):
        import chess, chess.engine, asyncio

        async def check():
            board = chess.Board()
            clients = [chess.engine.UciProtocol() for _ in range(2)]
            seq = "g1f3 g8f6 f3g1 f6g8".split()
            for i in range(5):
                sent = []
                client = clients[i % 2]
                client.send_line = sent.append
                client._position(board)
                self.assertEqual(
                    sent[-1],
                    "position startpos" + (" moves " + " ".join(seq[:i]) if i else ""),
                )
                if i < 4:
                    board.push_uci(seq[i])

        asyncio.run(check())
