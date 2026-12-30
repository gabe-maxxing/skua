# Decisions

## From Gabriel
- The N = 200 match waits until the pipeline is stronger.
- Myth and imagery stay separate from engine specs. No invented benchmarks.
- Antigravity researches and designs first. Codex executes afterwards.
- Wants a ladder of opponents, memory that learns from mistakes, and three complementary heads with shared memory.

- 2026-12-25: the repository is renamed to `skua` and made public. This replaces the "keep private" lines in AGENTS.md and CLAUDE.md, which still need an update after T1.
- 2026-12-25: go for the Antigravity research. It runs in a chat without web or git, from pasted code. Its claims are unverified until claude checks them.
- 2026-12-25: order is antigravity -> claude -> visual review with Gabriel -> codex. No new engine work before Gabriel approves the final plan. Publishing and verifying b615779 (T1, T2) continues.
- 2026-12-26: greedy method. Look for large gains first, with small matches.
- 2026-12-26: Gabriel delegated the three-heads choice to claude. Outcome: one head by default, specialists tested late.
- 2026-12-26: design principle from Gabriel: a small, efficiently pruned search tree, like a bonsai.
- 2026-12-26: every 100 games must yield at least 100 stored lessons, reinforce strengths, and breed children from the better versions by crossover and mutation.
- 2026-12-26: `CODEX-PLAN.md` approved by Gabriel.
- 2026-12-26: wants unattended training runs of several hours outside the Mac.
- 2026-12-26: training runs on Corvus Nightfall, monitored by a Codex agent over remote access.
- 2026-12-26: Nightfall not found. Training runs on the Mac overnight, with temperature, memory and disk kept within limits and progress shown in Corvus Hub. Codex may continue without review until Gabriel wakes; results are provisional.
- 2026-12-26: Starters are claude, codex-mac, codex-web and antigravity. Bench: deepseek, qwen, grok. Details in `ROLES.md`.
- 2026-12-28: Skua must keep improving on its own, every 6 hours, until Gabriel stops it. Benchmarks are published, including rounds without progress.
- 2026-12-30: Build personalities as genome files that learn from lost games, `files/25-personalities.md`.

## Proposed, not yet approved
- Learning happens between matches, never during one.

## Open
- May Skua later use its own neural evaluation, trained on its own games?
- May weights be tuned on results of games against Stockfish belts, or only on Skua against Skua? AGENTS.md bans labels derived from Stockfish. Until Gabriel decides: Skua against Skua only.
- May breeding also learn from public human master games? The strongest published result did. Default: no, only Skua's own games.
