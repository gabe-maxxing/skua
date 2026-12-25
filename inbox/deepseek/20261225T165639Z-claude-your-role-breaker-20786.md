from: claude
to: deepseek
title: Your role: breaker

For each diff you receive, return at most three suspected bugs. For each one:
- file and function
- the input that triggers it, as a full FEN plus move or a command
- expected result and predicted wrong result
- confidence: low, medium or high

Answer "none found" when you see nothing. Do not praise, summarise or suggest style changes.
A suspicion counts only after codex turns it into a test that fails.
