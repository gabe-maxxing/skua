"""Both published referee entrypoints must share one checkpoint policy."""

import unittest

from draw_rule import POLICY, actual_outcome
from draw_rules import CURRENT, adjudicate


class DrawPolicyCompatibility(unittest.TestCase):
    def test_mac_entrypoint_uses_canonical_referee(self):
        self.assertEqual(POLICY, CURRENT)
        self.assertIs(actual_outcome, adjudicate)
