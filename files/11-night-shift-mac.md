# Night shift on Gabriel's Mac

Replaces Nightfall (`files/10`) as host: the laptop was not found. Agent: codex-mac. Host: MacBook Pro M1 Pro, 16 GB, disk nearly full.
Gabriel sleeps. Work until he returns. Do not end the turn between tasks and do not wait for a review.

## Update 2026-12-26 08:45: this is now a day run
- Same rules and order. P1 has passed. Order: guard, P5 item 1 code while codex-web builds the opening generator and P2, then gates, P3, P5 item 2, P6. Roles: `ROLES.md`.
- Start at 3 parallel games, maximum 5. Gabriel may use the Mac: go down to 2 when he asks.
- Mains power is required. On battery: no matches, coding only.
- Stop time 10:00 is cancelled. Run until Gabriel says stop. Post a short interim report after each decided gate.

## Permission for this night
- Follow CODEX-PLAN.md in order: P1, P2, P3, P5 item 1 (a to d), P5 item 2 (a to c), then P6 generations.
- Accept or reject each patch on its own gate. Accepted work is `PROVISIONAL` until claude reviews it.
- Push to `night/2026-12-26`, created from `feat/skua-engine`. Do not move `feat/skua-engine`. No merge, no force-push, no main.
- A failed gate: revert, record it, take the next independent item. Never weaken a test or a gate to continue.
- Same item failed three times: park it.
- No sudo, no system settings, no deletion outside the Skua folder, no purchases, no new network services.
- P1 must pass first. If it fails, do not run matches: report and use the night only to find the cause.

## 1. Start with the guard, before any long run
Corvus Hub already reads CPU, RAM, disk and battery, but not temperature. Reuse its approach (`Status.swift`, `MenuSensors.swift`), do not change the Hub app.

Build a small separate `bench/guard` that samples every 10 seconds:

| Signal | Source without sudo | Normal | Slow down | Stop cleanly |
|---|---|---|---|---|
| Heat | `ProcessInfo.processInfo.thermalState` | nominal, fair | serious | critical |
| Battery temperature | `ioreg -rn AppleSmartBattery` | below 38 °C | 38 to 42 °C | above 42 °C |
| Memory | `memory_pressure`, `sysctl vm.swapusage` | 25%+ free | below 20% free, or swap grew 1 GB | below 10% free, or swap grew 3 GB |
| Disk | free space on the home volume | 10 GB+ | below 8 GB | below 5 GB |
| Power | `pmset -g batt` | mains | on battery | on battery below 40% |

Verify each source on this Mac. If a value cannot be read, say so and treat it as "slow down". These limits are proposals: keep them or make them stricter, not looser.

**Control:** start with 3 parallel games. Every 5 minutes in normal state add 1, up to 6. Slow down: remove 2 at once, minimum 1, and wait for 10 normal minutes before adding. Stop: finish or discard the current pair, save, pause. Resume with 2 games after 15 normal minutes. Low process priority (`nice`).
Test it with fake sensor values for every row, before the first long run.

**Disk:** first measure free space. Keep night output below 1 GB in total. Compress finished PGN and logs. If less than 8 GB is free at the start, use 1 to 3 games and do not install large packages. Never delete Gabriel's files to make room.

**Awake:** `caffeinate -is` for the duration of the run only. Do not use `stayawake on`: it needs sudo and stays on afterwards.

## 2. Keep it running
- Run matches as a detached process that saves after each pair and resumes. The run must survive a stopped chat.
- Speed measurements only when no games run. Match results use fixed nodes, so slowing down does not change them.
- **Never idle:** when coding or blocked, let the machine play. Queue: gate of the current patch, then belts (P3), then new self-play pairs for generation 0 lessons with Skua's own judgement (P6).
- P6 breeding starts only if P5 items 1 and 2 are decided. If the night is too short for that, this is fine.

## 3. Show it in Corvus Hub
Every 60 seconds write `~/.corvus/status/skua.json` through a temporary file and rename:
`{"agent":"Skua","task":"P5 1a exchange evaluation, pair 120 of 400, 5 games, heat fair","progress":30,"step":"gate","eta":"40 minutes"}`
Unknown values are left out, never estimated.

## 4. Log and morning report
- `night/log.md`: one line per decision with time, SHA and result. Commit it at least every hour with finished results.
- When Gabriel returns, or at 10:00: stop starting new work, finish the current pair, stop caffeinate, push, and post `night/REPORT.md` with `./mem send codex-mac claude "Night report"`:
  1. Is Skua stronger than b615779? Final paired match, counts and interval. If not measured, say so.
  2. Accepted, rejected and parked patches.
  3. Quiescence share and median depth at 20,000 nodes, before and after.
  4. Games played, lessons stored, generations.
  5. Highest temperature state, lowest free memory and disk, every slowdown and stop.
  6. Everything that failed or looks suspicious.
