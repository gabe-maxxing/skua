"""Compatibility entrypoint for the Mac referee; one canonical checkpoint policy.

The earlier actual-position-v1 identifier is deliberately not accepted for
resuming games: current checkpoints also verify the opening history and PGN.
Archived Mac records remain unchanged and require their original verifier.
"""

from draw_rules import CURRENT as POLICY, adjudicate as actual_outcome
