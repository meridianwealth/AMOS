# AMOS: review snapshot

This repository is a point-in-time snapshot of the AMOS working repository, made for outside review.
It is not the development repository and does not carry its history.

- Source: the working repository at commit f1519d91 (2026-11-24), exported with `git archive`.
- Left out: `logs/` (runtime decision logs), `data/` and `BTC_DATA/` (stores and market data),
  `legend/` (archived code, declared dead), and any file over 50 MB.
- Redacted: a brokerage account number, replaced by `U-REDACTED`.
- Scanned before publishing for private keys and API tokens (AWS, GitHub, GitLab, Slack, Telegram,
  Anthropic, OpenAI, generic key=value secrets) and for personal email addresses; none of ours were found.

Start with `CLAUDE.md`, `README.md` and `adaptive_apex/`.
