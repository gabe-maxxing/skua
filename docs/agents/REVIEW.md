# Independent review with Claude

[Start here](../START-HERE.md) · [Copyable prompts](PROMPTS.md) · [Evidence ledger](../CLAIMS.md)

Use one reviewer for one decision. Gabriel chooses what to merge.
Claude reviews evidence. Codex reproduces findings and prepares changes for review.
Keep all agents outside the playing loop.

## Pick a question

| Decision | Reviewer | Minimum material |
|---|---|---|
| Is a second search worth investigating? | Claude Research | Public research question only |
| Should we specialize a functor? | Compiler analyst | [Layouts](../../engine/bitboard.ml), [caller](../../engine/chess.ml), compiler version |
| Would a proposed theorem catch a wrong child position? | Spec refuter | [Plan](../../proofs/README.md), [transitions](../../test/perft.ml) |
| Can we rank the layouts? | Quant | [Samples](../../experiments/001-64th-bit/raw.csv), [protocol](../../experiments/001-64th-bit/README.md) |

## First pass

1. Record the commit with `git rev-parse HEAD`. Give the reviewer the question and relevant inputs.
2. Use a fresh chat without earlier verdicts. For a blind timing review, replace layout names
   with A and B in a disposable copy. Preserve order and disclose the process boundaries.
   Withhold the identity key and summary. Describe the timing protocol separately.
3. Keep web queries public. For literature searches, request the exact page, comparator
   and limitation. Open the source before adopting the result.
4. Save the prediction before revealing the other review or running a new experiment.

## Resolve disagreements

Ask for one observation that would distinguish the two explanations.
For example, if one reviewer blames boxing and another blames run order,
repeat the comparison in fresh processes with randomized order within pairs.
Record the order and seed. Report paired differences and uncertainty across pairs.
Check for regressions with [the same fixtures](../../test/perft.ml) before interpreting speed.

Send Codex the [handoff prompt](PROMPTS.md#review-handoff) with the strongest unresolved issue.
Use the [engineering rules](../../AGENTS.md) to scope claims. Keep untested ideas as hypotheses.
Stop once the decision follows from a reproducible check or clearly state what is missing.

## Evaluate the reviewers

Compare specialist prompts with a plain review using the same inputs, model and answer budget.
Count unique findings reproduced per session, false alarms and verification time.
Keep a second reviewer only when the extra findings justify the cost.

These papers motivate controls. Their tasks differ from reviewing this engine.

- [Zheng et al.](https://arxiv.org/abs/2311.10054) found no consistent factual accuracy gain from role labels.
- [Du et al.](https://proceedings.mlr.press/v235/du24e.html) observed gains from debate on selected reasoning tasks.
- [Choi et al.](https://arxiv.org/abs/2508.17536) attributed most gains on seven language benchmarks to voting alone.
