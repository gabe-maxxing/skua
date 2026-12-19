# Experiment record

Copy this outline into a new numbered directory after the experiment is approved.
Keep the [baseline](001-64th-bit/README.md) and its raw samples intact.

## Before collecting data

- **Question** — which cost changes, on which path? Name one rival explanation.
- **Variants** — baseline and candidate commits, exact diff and expected trade-off.
- **Prediction** — direction, primary metric, minimum useful effect, rejection rule.
- **Workload** — FENs, depth, expected leaves, repetitions, order, seed and warmup.
- **Safety** — invariant at risk, edge-case witness, oracle and regression commands.

## Reproduction

Record the hardware, OS, limits, exact tools, compiler flags, GC settings,
timing source, instrumentation and process boundaries. Include shell commands
from a clean checkout, stdout, failed runs, raw CSV and a summary command.
Keep secrets, hostnames and personal paths out of the report.

## Decision

Link CHECKED results to commands, MEASURED rows to raw samples and host details,
and any PROVEN item to a [named theorem replay](../proofs/TOOLCHAINS.md).
Distinguish uncertainty from a rejection. Record costs displaced elsewhere.
State which observation would reverse the decision. Update [the ledger](../docs/CLAIMS.md)
and [the handoff](../docs/START-HERE.md) together if the evidence changes.
