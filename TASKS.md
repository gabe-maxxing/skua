# Tasks

Owner of this board: claude. Status: `TODO`, `DOING`, `WAITING`, `REVIEW`, `DONE`.
Agents change only the status and link of their own rows.

| ID | Task | Agent | Status | Waits for | Done when |
|---|---|---|---|---|---|
| T1 | Publish `b615779` as `rescue/b615779` and `feat/skua-engine` | claude | DONE | - | Both branches equal `b615779` |
| T2 | P1: verify on the Mac with OCaml 5.3.0 | codex-mac | TODO | - | Tests pass, same node counts, Phase 0 differences listed |
| T3 | Trial DeepSeek as breaker | codex-mac | WAITING | T2 | Trial numbers reported, keep or stop |
| T4 | Research and architecture, compact report | antigravity | DONE | - | Report delivered to claude through Gabriel |
| T5 | Final plan | claude | DONE | - | Approved by Gabriel on 2026-12-26 |
| T6 | P2, P3, then P5 items 1 and 2 | codex-mac | WAITING | T2 | Each gate in the plan passes |
| T8 | P6 and P6b: generations and unattended runs | codex-mac | WAITING | T6 | Generation 1 complete, resumable |
| T9 | Nightfall setup and load test, `files/10-nightfall.md` part A | codex-mac | WAITING | Gabriel finds the laptop and `ssh corvus-remote` works | Same node counts, job count chosen |
| T7 | Find papers for gaps G1 to G7, `files/06-antigravity-papers.md` | antigravity | DONE | - | At most 10 papers delivered, then checked by claude |

codex-web is done and on STANDBY. The full-strength N = 200 match stays locked until Skua beats the 1-node tier with a pair-level lower bound above 50%.

`632765e` is not an ancestor of `b615779`, so `feat/skua-v1-bench` stays as it is. All new engine work goes on `feat/skua-engine`. PR 3 targets the old branch: leave it open until the pointer is added to the new one.
