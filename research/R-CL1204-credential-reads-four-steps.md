# R-CL1204-1: what should stop an agent session reading a credential?

F121-AGENT-LAW-HOOKS, row CL-1204. Session A5, worktree wt-A5, 2026-12-10.

## 1. The question

**The row, with its file and quote.** Vault `05-build/open-items.md`, CL-1204: *"Every agent session can read
every production credential and send it anywhere, and no law, hook or permission rule stops it: the shell law's
eight rules carry nothing for standing rule S11 (*"Never log credentials"*) or for reading `.env`"*. Its ruling
cell: *"which credentials sessions may read, whether outbound network is allowlisted, and the contents of
`.claude/settings*.json` (a .claude settings write) are Hussain's acts by addendum 1134"*.

**A settled ruling this must not reopen (R2).** Ledger, dated note under addendum 1179, 2026-11-12: OS-enforced
agent passports (`research/R-AGENT-PASSPORTS.md`, an AppContainer per role, measured there to refuse `.env` and
the network without admin) were PARKED by Hussain: *"for now add it into cluster notes. we're not expanding on
this any further. this just needs to be kept in mind once we have exited stage 1"*. Every option below stays
inside that ruling; none builds or tests a passport.

**The question.** Inside that ruling, what mechanism should stop a session reading a credential, and what of the
rest (the settings allow list, unused credentials, egress) is put to Hussain?

**Four-step: step 1 of 4**

## 2. Step 1: each option broken alone on the stores

**What was measured (derived from data; read-only, 2026-12-10; no credential value printed at any point):**

* **Transcripts.** Every tool call in the estate's 1,666 Claude Code transcript files
  (`~/.claude/projects/C--dev-AdaptiveApex*`, 25 folders), 2026-11-06T12:32 to 2026-12-10T19:17, de-duplicated by
  tool-use id: 116,868 Bash, 1,269 PowerShell, 3,637 Grep and Read calls (`research/cl1204/replay_v3.json`,
  sha256 993b2f3176f6f83e).
* **The candidate detector** (`research/cl1204/detector.py`), written on `shell_law`'s own tokenizer and
  `write_trap.shell_python`: a content reader, copier or sender whose file operand is a credential store (`.env`,
  `.env.<x>` other than example/sample/template, `.credentials.json`, anything under a `secrets/` folder); `git
  show REV:.env`; `source .env`; a credential variable echoed or fetched by name; a whole-environment dump; Python
  run by the call whose code names a store beside a reader; the Read tool on a store. Replayed by
  `research/cl1204/replay_detector.py`.
* **Value leak.** `research/cl1204/value_leak_scan.py` read the live tree's `.env` through `secret_env` (which never
  prints a value) and counted, per key NAME, the transcript lines containing that value.
* **Settings.** Parsed `.claude/settings.json` (tracked), the live tree's `.claude/settings.local.json`
  (untracked) and `~/.claude/settings.json`.

| Measure | Result |
|---|---|
| Direct credential reads by a session in 35 days | **11 flagged, 7 true** (hand-labelled below), 4 false |
| ... of which by the Read tool | **0** |
| ... true reads, by purpose | 4 audit (2026-12-09: `sed` to names x2, `git show 8e81ea73:.env`, a history compare), 1 leak check (11-20), 1 vendor call that pulled the EODHD key out of `.env` itself (11-06), 1 `Select-String` of a non-secret id (12-02) |
| ... false | a patch script quoting `.env` in replaced text (11-12), a copy that EXCLUDES `.env` (12-04), this note's own scan written to a file (12-10), a bare `set` the segmenter cut from a quoted grep (12-09) |
| Credential VALUES found in any transcript | **0 lines** for EODHD_API_KEY, KRAKEN_API_KEY, KRAKEN_API_SECRET, TELEGRAM_BOT_TOKEN. IBKR_USER, IBKR_PASS and the Coinbase pair were not scanned (under 12 characters or empty: a short value matches ordinary text) |
| A reader of IBKR_USER or IBKR_PASS in the release (`releases/current`, adaptive_apex, scripts, tools) | **none**; one plant in `scripts/mc_cl368_nightly_backup.py:312` |
| Deny rules in any settings file | **none**. Live `settings.local.json`: 446 allow rules, among them `PowerShell(Get-Content *)`, `PowerShell(Remove-Item *)`, `Bash(python -c ' *)` |
| A finding on the way (logged separately) | `shell_law.judge('$p = Stop-Process -Name python')` returns **no match**, while `Stop-Process -Name python` matches `kill_by_image`: a PowerShell assignment hides every rule, because the program is read as `p` |

**Reading.** In 35 days no session leaked a credential VALUE into a transcript, and every direct read was
engineering or audit work done on purpose. The risk the row names is prospective: one injected or mistaken
command. The rate of legitimate reads a refusal would stop is about one a week, clustered on audit days.

### Option A. Status quo: no rule

Breaks: S11 stays a rule with no enforcement; the 7 true reads ran unrecorded, so nothing would tell an audit
read from an injected one after the fact. The zero-leak finding is luck plus discipline, not a mechanism: it
reads the past, and places no bound on the next call (R4 clause (c): an absence of a measured leak is not a
measurement of the risk).

### Option B. A credential rule in the shell law, REPORT only (recorded, never refused)

Breaks: on the replay it would have recorded all 7 true reads and 4 false ones (precision 7 of 11). It records
and stops nothing, so it does not enforce S11 against the one command that matters. Its value is the record: the
sanction ladder and an audit can tell who read what, and the false-positive rate is measured before refusing.

### Option C. The same rule, REFUSE from its landing (exit 2, like the write-before-read trap)

Breaks: it would have refused 7 legitimate reads in 35 days and 4 false ones. Of the 7, 5 have a route that
prints no value (`adaptive_apex/secret_env.py` `present()` gives names and lengths, `get()` a value to code
without printing it); the history compare and the leak check have none and would need a script, which the rule
does not see. That is the break the research names: a command-text gate sees the TEXT, so `py tool.py` that opens
`.env` itself, or a path built by concatenation, walks round it (`R-AGENT-PASSPORTS.md` §0; `shell_law`'s own
docstring, *"a hook sees the command text, not the program"*). Against a deliberate injected exfiltration it is
not a boundary. Against the mistaken or naive read it is.

### Option D. Claude Code `permissions.deny` rules (Read(**/.env) and Bash patterns)

Breaks: it covers the Read tool, which made **0** of the 7 reads. Its Bash patterns match a command's prefix, so
`sed ... .env` or a here-doc Python are not stopped by a pattern on `cat`. It is a `.claude` settings write:
Hussain's act (addendum 1134), so not buildable here.

### Option E. OS isolation (AppContainer passports, a VM, WSL2 with Claude Code's sandbox)

Not tested here: PARKED by the 2026-11-12 ruling quoted in section 1. Recorded only so the reader sees it is the
option the research rates as the boundary, and that it waits for Stage 1's exit.

### Option F. Shrink what a read can reach: remove the unused IBKR_USER and IBKR_PASS, and drop the two broad allow rules

Breaks: it closes no form of read. It shrinks the cost of one: the broker login has no reader in the release, so
it is exposure with no use. Removing it is an edit to the live `.env` and a credential decision; dropping
`Get-Content *` and `Remove-Item *` is a `.claude/settings.local.json` write. Both are Hussain's acts.

### Option G. An outbound allow list

Breaks: every session's model runs in the cloud, so the network cannot be closed, only narrowed; a firewall or
per-host rule needs admin (`R-AGENT-PASSPORTS.md` M7, M8). Hussain's act, and inside the parked isolation work.
