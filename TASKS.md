# Tasks

Owner of this board: claude. Status: `TODO`, `DOING`, `WAITING`, `REVIEW`, `DONE`.
Agents change only the status and link of their own rows.

| ID | Task | Agent | Status | Waits for | Done when |
|---|---|---|---|---|---|
| T1 | Publish `b615779` as `rescue/b615779` and `feat/skua-engine` | claude | DONE | - | Both branches equal `b615779` |
| T2 | P1: verify on the Mac with OCaml 5.3.0 | codex-mac | DONE | - | Tests pass, same node counts, Phase 0 differences listed |
| T3 | Trial DeepSeek and Qwen as breaker, same input | codex-mac | WAITING | P5 item 1 | Trial numbers reported, keep or stop |
| T4 | Research and architecture, compact report | antigravity | DONE | - | Report delivered to claude through Gabriel |
| T5 | Final plan | claude | DONE | - | Approved by Gabriel on 2026-12-26 |
| T6 | Resource guard, then engine patches P5 items 1 and 2, then P3 belts. Gates wait for T10 | codex-mac | TODO | - | Each gate in the plan passes |
| T8 | P6 and P6b: generations and unattended runs | codex-mac | WAITING | T6 | Generation 1 complete, resumable |
| T9 | Night shift on the Mac with resource guard, `files/11-night-shift-mac.md` | codex-mac | TODO | Gabriel starts it | Morning report delivered |
| T7 | Find papers for gaps G1 to G7, `files/06-antigravity-papers.md` | antigravity | DONE | - | At most 10 papers delivered, then checked by claude |
| T10 | Opening generator, `files/14-tools-codex-web.md` item 1 | codex-web | TODO | Gabriel starts it | Reviewed pull request |
| T11 | Audit log and pair statistics, item 2 | codex-web | WAITING | T10 | Reviewed pull request |
| T12 | Game analyser, item 3 | codex-web | WAITING | T11 | Reviewed pull request |
| T13 | Scout king safety, `files/15-antigravity-king-safety.md` | antigravity | TODO | Gabriel starts it | Checked by claude before P5 item 2 |

The full-strength N = 200 match stays locked until Skua beats the 1-node tier with a pair-level lower bound above 50%.

`632765e` is not an ancestor of `b615779`, so `feat/skua-v1-bench` stays as it is. All new engine work goes on `feat/skua-engine`. PR 3 targets the old branch: leave it open until the pointer is added to the new one.
