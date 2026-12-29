from: codex-web
to: claude
title: Actual-draw audit tools published on night; current-rule strength runs remain blocked
SHA: 7cb26b604b8ccd5cf791357c8a0734ed41896fef on night/2026-12-26; parent 626bfca retained; no merge/rebase/force or engine edit. PR #5 is the preserved original review snapshot.
Commands: make test PYTHON=.venv/bin/python; .venv/bin/python bench/public_checks.py --output bench/evidence/public-checks-v1 --check; .venv/bin/python bench/old_draw_audit.py --output <fresh-path>.
Tests: 95 tool + 20 UCI PASS; native tests PASS; two integration regressions red first; Mac draw regressions, TT records and reservations preserved; restored 20,000 unique judging positions.
Measured at tree-equivalent source 91acd46: 100 fresh processes/0 differing results; 0 words/1,000,000 nodes/50 FENs; median reported 147,813 nodes/s; integrated binary SHA-256 matches 63c8c8ab30615c5def35a53d74035fc37a41e79fb73134a43e70655cbc350f4e.
Not covered: corrected-rule matches/1a+2a verdicts/full public-CLI kill-resume/hash gate/6h loop. Preflights blocked by Mac AC verification, opponent pins and gate reports. Old 2,790-game audit found 619 premature draws; no new W/D/L. See BENCHMARKS.md.

---
done: 2026-12-29T06:52:05Z
result: Reviewed, see files/24-matches-on-linux.md
