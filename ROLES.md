# Roles

Set by claude on 2026-12-26 at Gabriel's request. One owner per folder and per task.

## Starters
| Agent | Position | Owns | Delivers | Never |
|---|---|---|---|---|
| `claude` | Coach and referee | Plan, tasks, reviews, diagnosis of lost games | The next gap with evidence, accept or reject advice | Write engine code it then reviews |
| `codex-mac` | Engine builder and match host | `engine/`, resource guard, all matches on the Mac | One patch per branch, match results | Edit `bench/` tools owned by codex-web, judge its own patch as final |
| `codex-web` | Toolmaker | `bench/`, `test/` for tools: openings, audit log, statistics, game analyser, later `bench/cook` | Tested tools as pull requests | Edit `engine/`, judge its own tool results as final |
| `antigravity` | Scout | Research, one gap ahead of the builders | One page per gap: options, sources, cost, what could fail | Write code, invent sources, change the plan |

Gabriel decides goals, merges and roles.

## Bench
| Agent | Position | Comes on when | Trial |
|---|---|---|---|
| `deepseek` | Breaker | P5 item 1 is decided and no match is running | 10 planted bugs, 10 harmless changes |
| `qwen` | Breaker, same trial | Same moment, same input as deepseek | The better one gets the spot. Both fail: neither plays |
| `grok` | Second referee | claude and a builder disagree, or a new champion is proposed | Gets diff, contract and match data, without claude's verdict |

Keep a breaker at 3 or more found bugs and at most 5 false alarms.

## The line of play
1. antigravity scouts the gap.
2. claude checks it and writes the task.
3. codex-mac builds the engine patch. codex-web builds the tool that measures it.
4. codex-mac runs the match. claude replays and reviews.
5. Gabriel decides the merge. claude picks the next gap from the new games.

## Rules between the two Codexes
- A change across the border goes by message to the owner, not by editing.
- codex-web tools are developed from `feat/skua-engine` on `tools/*` branches. codex-mac merges reviewed tools into its `night/2026-12-26` branch.
- If codex-mac already started the opening generator, it pushes what it has and codex-web finishes it.
- Language models never judge games by reading moves. A program measures, a model explains.
