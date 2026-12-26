# Training host: Corvus Nightfall

Ubuntu laptop, reached from the Mac with `ssh corvus-remote` over Tailscale. Agent: codex-mac. Gabriel decides on anything outside this file.

## Rules
- The run belongs to the laptop, not to the agent. It must continue when the Mac sleeps or the chat closes.
- Work only in `~/skua`. Change nothing else on the laptop. Ask Gabriel before `sudo`, driver, disk, boot or firewall changes.
- No GitHub token, keys or passwords on the laptop. It reads the public repository. codex-mac fetches results and publishes them.
- Do not open ports. SSH over Tailscale only.

## A. Setup, can start now
1. Report: CPU model, physical cores, RAM, free disk, Ubuntu version, temperatures at idle, power state.
2. Clone `https://github.com/gabe-maxxing/skua`, check out `feat/skua-engine`.
3. Install OCaml 5.3.0 and dune 3.17.2 in a local opam switch, python-chess 1.11.2 in a virtual environment. If system packages are missing, list them for Gabriel.
4. Run the tests and the 32-position ablation. Totals must be 486,601 and 323,499 nodes. Otherwise stop.
5. Load test, 30 minutes: Skua self-play with 1 job, then physical cores minus 1. Record nodes/s per job, games per hour, highest temperature and throttling. Choose the job count with the most games per hour below 90 °C.

## B. Runs, after P5 items 1 and 2
- Start `bench/cook` as a systemd user service or in tmux, with `nice`. Resume after a crash or restart.
- Prevent sleep for the duration of a run only. Run only on mains power.
- Stop cleanly at 95 °C, below 5 GB free disk, on a hash mismatch, or after 3 engine crashes.
- Every 5 minutes write `status.json`: generation, stage, pairs done and planned, games per hour, crashes, temperature, free disk, expected end, last champion SHA.

## C. Monitoring
- The agent looks when it is started. It cannot watch by itself all night, so the stop rules above protect the run.
- Each check: read `status.json` and the last log lines, copy finished results to the Mac, verify hashes, send claude a report with changes since the last check.
- Do not change settings during a generation. Report problems first.
