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
| T6 | Round 2: swap guard, ladder, P5 items 1 and 2 with gates, `files/18-round-2.md` | codex-mac | TODO | - | Each gate decided, final match against `b615779` |
| T8 | P6 and P6b: generations and unattended runs | codex-mac | WAITING | T6 | Generation 1 complete, resumable |
| T9 | Night shift on the Mac with resource guard, `files/11-night-shift-mac.md` | codex-mac | TODO | Gabriel starts it | Morning report delivered |
| T7 | Find papers for gaps G1 to G7, `files/06-antigravity-papers.md` | antigravity | DONE | - | At most 10 papers delivered, then checked by claude |
| T10 | Opening generator and pool | codex-mac | DONE | - | Reviewed at `c19d3af`, `files/16-review-p2-p3.md` |
| T11 | Audit log and pair statistics | codex-mac | DONE | - | Reviewed at `c19d3af` |
| T12 | Breeding tool, game analyser, 20,000 openings, `files/18-round-2.md` | codex-web | TODO | Gabriel starts it | Reviewed pull requests |
| T14 | GenomeFile option in the engine, `files/19-genome-contract.md` | codex-mac | DONE | P5 1a gate | Same node counts with the default file |
| T15 | The 6-hour loop, `files/21-forever-loop.md` | codex-web | TODO | T12 | Two scheduled rounds completed without help |
| T13 | Scout king safety | antigravity | DONE | - | Design A accepted, `files/17-king-safety-spec.md` |

The full-strength N = 200 match stays locked until Skua beats the 1-node tier with a pair-level lower bound above 50%.

`632765e` is not an ancestor of `b615779`, so `feat/skua-v1-bench` stays as it is. All new engine work goes on `feat/skua-engine`. PR 3 targets the old branch: leave it open until the pointer is added to the new one.
