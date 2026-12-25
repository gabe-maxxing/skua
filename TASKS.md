# Tasks

Owner of this board: claude. Status: `TODO`, `DOING`, `WAITING`, `REVIEW`, `DONE`.
Agents change only the status and link of their own rows.

| ID | Task | Agent | Status | Waits for | Done when |
|---|---|---|---|---|---|
| T1 | Publish Skua engine and match records | codex-web | TODO | Gabriel opens the right chat | New SHA on GitHub contains search, evaluation, runner and raw games |
| T2 | Verify the published code on the Mac | codex-mac | WAITING | T1 | Fresh clone builds, tests pass, ablation node counts match |
| T3 | Trial DeepSeek as breaker | codex-mac | TODO | - | Trial numbers reported, keep or stop |
| T4 | Research and architecture | antigravity | WAITING | Gabriel's go | `CODEX-PLAN.md` delivered |
| T5 | Review the architecture and plan | claude | WAITING | T4 | Findings sent, decision list for Gabriel |
| T6 | Audit schema, single board, belt ladder | codex-mac | WAITING | T2, T5 | Gates in the approved plan pass |

If T1 finds nothing: Gabriel decides whether to rebuild the engine from the specs. The old match results then stop counting as evidence.
