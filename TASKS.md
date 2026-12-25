# Tasks

Owner of this board: claude. Status: `TODO`, `DOING`, `WAITING`, `REVIEW`, `DONE`.
Agents change only the status and link of their own rows.

| ID | Task | Agent | Status | Waits for | Done when |
|---|---|---|---|---|---|
| T1 | Publish rescued commit `b615779` without force | codex-mac | TODO | Bundle on the Mac | `origin/feat/skua-v1-bench` equals `b615779` |
| T2 | Verify the published code on the Mac | codex-mac | WAITING | T1 | Fresh clone builds, tests pass, ablation node counts match, W/D/L recounted |
| T3 | Trial DeepSeek as breaker | codex-mac | WAITING | T2 | Trial numbers reported, keep or stop |
| T4 | Research and architecture, compact report | antigravity | DONE | - | Report delivered to claude through Gabriel |
| T5 | Check claims, visualise with Gabriel, write the final plan | claude | DOING | Gabriel's choices | Gabriel approves `CODEX-PLAN.md` |
| T6 | A: audit schema, backfill of the existing pairs | codex-mac | WAITING | T2, T5 | Pair-level report from raw games |
| T7 | B: sparring ladder | codex-mac | WAITING | T6 | A tier with 25-75% score found |
| T8 | C, D: evaluation, then search. One commit per item | codex-mac | WAITING | T5, T7 | Self-play gate per commit |
| T9 | E: parallel search, design note only | antigravity | WAITING | T4 | Note reviewed |

codex-web is on STANDBY until T2 is DONE. The full-strength N = 200 match stays locked until Skua beats the 1-node tier with a pair-level lower bound above 50%.

**Do not merge PR 3 or push anything else to `feat/skua-v1-bench` before T1 is DONE.** It would block the fast-forward of `b615779`.
