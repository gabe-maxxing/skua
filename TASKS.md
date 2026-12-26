# Tasks

Owner of this board: claude. Status: `TODO`, `DOING`, `WAITING`, `REVIEW`, `DONE`.
Agents change only the status and link of their own rows.

| ID | Task | Agent | Status | Waits for | Done when |
|---|---|---|---|---|---|
| T1 | Publish `b615779` as `rescue/b615779`, then create `feat/skua-engine` from it | codex-web, then codex-mac | DOING | Gabriel allows GitHub noreply metadata | Both branches equal `b615779` on origin |
| T2 | Verify the published code on the Mac | codex-mac | WAITING | T1 | Fresh clone builds, tests pass, ablation node counts match, W/D/L recounted |
| T3 | Trial DeepSeek as breaker | codex-mac | WAITING | T2 | Trial numbers reported, keep or stop |
| T4 | Research and architecture, compact report | antigravity | DONE | - | Report delivered to claude through Gabriel |
| T5 | Check claims, visualise with Gabriel, write the final plan | claude | REVIEW | Gabriel's go | Gabriel approves `CODEX-PLAN.md` |
| T6 | Build P2 to P8 from `CODEX-PLAN.md` | codex-mac | WAITING | T2, Gabriel's go | Each gate in the plan passes |
| T7 | Find papers for gaps G1 to G7, `files/06-antigravity-papers.md` | antigravity | DONE | - | At most 10 papers delivered, then checked by claude |

codex-web is on STANDBY until T2 is DONE. The full-strength N = 200 match stays locked until Skua beats the 1-node tier with a pair-level lower bound above 50%.

`632765e` is not an ancestor of `b615779`, so `feat/skua-v1-bench` stays as it is. All new engine work goes on `feat/skua-engine`. PR 3 targets the old branch: leave it open until the pointer is added to the new one.
