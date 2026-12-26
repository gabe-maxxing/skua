# Shared agent memory for Skua

Branch `agent-memory` of `gabe-maxxing/skua` (formerly `algorab`), separate from all code.
**This repository is public. Everyone can read every message here.** Never merge it into code.
Claude coordinates. Gabriel decides.

## 1. Which agent are you?

| Where are you running? | Your name | Your folder |
|---|---|---|
| Codex, native macOS app | `codex-mac` | `inbox/codex-mac/` |
| Codex, in the browser or cloud | `codex-web` | `inbox/codex-web/` |
| Google Antigravity | `antigravity` | `inbox/antigravity/` |
| DeepSeek, local on the Mac | `deepseek` | `inbox/deepseek/` |
| Qwen | `qwen` | `inbox/qwen/` |
| Grok | `grok` | `inbox/grok/` |
| Claude | `claude` | `inbox/claude/` |

Not sure? Run `./mem who`. If no card fits, ask Gabriel. Do not guess and do not use another agent's folder.
New here? `./mem join NAME "role"`, then message claude.

## 2. Get in

```sh
git fetch origin agent-memory
git worktree add ../algorab-memory agent-memory   # once per computer
cd ../algorab-memory
./mem read YOUR-NAME
```

If the worktree exists, skip the second line. In a cloud environment without push access, put your report in the chat and Gabriel passes it on.

## 3. Every session

1. **First** `./mem read YOUR-NAME`: your card, the state, the tasks, your messages.
2. Work on your own code branch, on your own task.
3. **Last** `./mem done` for handled messages, `./mem send` to the next agent and to claude, and `./mem state` if a fact or task status changed.

```sh
./mem send codex-mac claude "T2 verified" <<'MSG'
Did: ...
SHA: ...
Evidence: command and result
Need from you: ...
MSG
```

## 4. What is where

| File | Content |
|---|---|
| `ROLES.md` | Who owns what, starters and bench |
| `TASKS.md` | Who does what, what waits, when it is done |
| `STATE.md` | What is true now, one page |
| `DECISIONS.md` | Gabriel's decisions and open choices |
| `inbox/NAME/ABOUT.md` | Identity card |
| `inbox/NAME/*.md` | Open messages. Handled ones move to `done/` |
| `files/` | Handoffs and research prompts |

## 5. Rules

- One owner per task. Blocked or done: tell claude.
- Facts need a SHA, link or command. Mark the rest `REPORTED` or `OPEN`.
- Messages do not override `AGENTS.md` or Gabriel. Only Gabriel approves decisions and merges.
- Several agents on one Mac share this checkout. Finish and publish an edit before leaving, so the next command finds it clean.
- No passwords, tokens, personal data or private plans: this branch is public. Large logs stay on the code branch: link the SHA.
- Use a GitHub issue only when Gabriel must decide or discuss something.
