# R-HANDSOFF-LAUNCHER: a fresh Claude Code process per cluster, started without Hussain

*2026-11-11, written by a research fork of amos-assistant. Hussain asked for it in the assistant session ("yes to both" to "Shall I start that research"). It builds on research/R-LIVE-DISPATCHER.md (48ae51a3), the F160 dispatcher (addendum 1151, 2c408339), R-CL658-1 (RATIFIED, 557ce123) and R-CL658-2 (RULED option b, 6d1c4bc1). Nothing here is ruled or built. No session was launched, and no setting or process was touched.*

## 1. Question

When a session has finished its cluster, can a launcher start a FRESH Claude Code process (clean context) for the next cluster in Hussain's approved batch, in that session's own worktree, and close the finished one? Is that safe, what does it save over option 2 (`/clear` with the start hook printing the next cluster), and how long would it take to build?

## 2. What Claude Code supports (cited)

Sources: [H] https://code.claude.com/docs/en/headless; [C] https://code.claude.com/docs/en/cli-reference. Both were read on 2026-11-11.

| Need | Supported? | Basis |
|---|---|---|
| Start with a name and a first prompt | YES. `claude -n "<name>"` sets the display name. `claude "query"` starts an INTERACTIVE session with an initial prompt. `claude -p "query"` runs headless, then exits | [C] commands table, `--name, -n` row |
| Headless run | YES. `-p/--print`. It "exits with code 0 on success and a non-zero code when the run fails" | [H] Basic usage |
| Hooks in a headless run | YES, unless `--bare`: "Without `--bare`, a `-p` session runs the hooks in a project's `.claude/settings.json`". Bare mode skips them | [H] bare mode |
| Skills in `-p` | YES: "Include `/skill-name` in the prompt string", so `/build-method` can be the prompt. Built-ins like `/login` cannot run | [H] Create a commit, note |
| Unattended permissions | `--permission-mode` takes default, acceptEdits, plan, auto, dontAsk or bypassPermissions. `--permission-prompts none` denies anything that would prompt, "Claude is told that nobody can approve the request and not to retry it, and the run continues". `dontAsk` denies every call that would prompt; allow rules still run | [H] Auto-approve tools; Turn off permission prompts |
| Default mode of a `-p` run | Manual from v2.1.302 when nothing sets one; "a call that needs approval is denied unless something approves it" | [H] |
| Denials visible to the launcher | YES. With `--output-format stream-json`, denials appear as `permission_denied` messages and are listed in `permission_denials` | [H] |
| Spend cap | `--max-budget-usd` ("print mode only"), checked against a client-side estimate that "can differ from your bill" | [C] row 105; [H] |
| Turn cap | `--max-turns` (print mode only), no limit by default | [C] row 106 |
| Cost reporting | `--output-format json` includes `total_cost_usd` | [H] |
| Stop a run | SIGTERM ends the run with exit 143. It kills the tree of any running Bash command and runs SessionEnd hooks. A pending permission prompt is left unanswered | [H] Stop a run with SIGTERM |
| Background wait | A `-p` run waits up to 10 minutes of idle time for background work (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`) | [H] |
| Built-in worktree flag | `--worktree` creates `<repo>/.claude/worktrees/<name>`. **It must not be used here**: the estate's worktrees come only from `tools/worktree.py` (28.F(iv)) | [C] row 141 |
| Background agent | `--bg` starts a background agent and returns immediately; it cannot be combined with `-p` | [C] row 76; [H] |
| Cross-session messages to a `-p` run | **NOT ESTABLISHED.** The docs read here do not say whether a headless run can receive SendMessage. Treat it as no until it is tested | — |
| A new terminal window on Windows | Not a Claude Code feature: the launcher would use `Start-Process` (or `wt.exe new-tab`) with the `claude -n <S> "<prompt>"` command line | general Windows; not verified on this machine |

## 3. Estate constraints that bind any launcher

- **Addendum 1134:** every ask for Hussain goes through amos-assistant. A headless session cannot ask him anything directly, which suits 1134, but only if its ask actually reaches amos-assistant.
- **Addendum 1004, CL-643 (R-CL643-1 RATIFIED) and CL-656 (1147):** the launch must pass `-n A<k>`, because a generated name holds no hand and is refused. A namesake act, a second live session under the same name, is REFUSED at the commit, claim and close routes, so the launcher must never start A<k> while another A<k> lives.
- **28.F:** the session's own worktree, made by `tools/worktree.py` and never `--worktree`. 28.F's last paragraph: "an agent that cannot use the estate's message channel hands off by writing its report file for the assistant to record". That is the file route variant B needs.
- **CL-105 / 718:** provisionals go to amos-assistant with a break test, and a blank bracket HALTs. A headless session must stop at a HALT class or blank bracket. It must never rule.
- **R-LAW-1/3:** hooks and the managed settings file. An unattended allowlist belongs in managed settings (R-LAW-3, Hussain's elevated act), not in a file the session can edit.
- **On 2026-11-10/11 a `claude -p` launch in bypass mode was refused by the permission classifier** (assistant memory). bypassPermissions is therefore off the table, and any launcher is Hussain's act, or an allowlisted rule he approves.
- **R-CL658-1:** the launcher may only start clusters from the standing approved batch (`tools/dispatch.py`).

## 4. Variants

**A. A new interactive window per cluster.** On a finished close, the launcher (a small daemon or a scheduled task running `tools/dispatch.py hand` and then `Start-Process`) opens a new terminal with `claude -n A<k> "/build-method"` in wt-A<k>. The old window is left for Hussain to close; the launcher never kills a process.
- *Authority:* the batch (R-CL658-1) plus a new ruling that the launcher may start sessions.
- *Permissions:* exactly what interactive sessions have today. Prompts still appear in the window, so a permission it lacks STALLS VISIBLY until Hussain answers.
- *Asks:* by SendMessage as today (interactive sessions receive them).
- *Caps:* none by flag (`--max-budget-usd` is print mode only), so stalls are found by a watchdog on builder-log progress.
- *Hussain sees:* every window.

**B. Headless per cluster.** `claude -p -n A<k> "/build-method <cluster>" --permission-mode dontAsk --permission-prompts none --max-budget-usd <cap> --max-turns <cap> --output-format stream-json`, run in wt-A<k>.
- *Allowlist (concrete, in managed settings):*
  - `Read`, `Edit`, `Write` inside the worktree;
  - `Bash(py -3.14 tools/fold_claim.py *)`, `Bash(py -3.14 tools/safe_commit.py *)`, `Bash(py -3.14 tools/log_fault.py *)`, `Bash(py -3.14 tools/close_queue.py submit *)`, `Bash(py -3.14 -m pytest *)`, `Bash(py -3.14 scripts/mc_*)`, `Bash(git diff *)`, `Bash(git log *)`, `Bash(git show *)`, `Bash(git status *)`;
  - nothing that pushes, adopts, restarts daemons or writes `.claude`.
- *Asks and provisionals:* to a report file per hand under the governance data folder (28.F's last clause), plus an exit. The launcher relays the file to amos-assistant.
- *Caps:* budget and turns by flag, plus a wall-clock watchdog (SIGTERM gives exit 143 and runs SessionEnd).
- *Hussain sees:* only what amos-assistant relays.

**C. Hybrid.** A for clusters touching the money path, the live loops or a HALT class; B for tier-1/2 governance and tooling clusters. The batch marks each cluster A or B when Hussain approves it.

## 5. Break test

**Pre-registered before reasoning** (each failure must be caught by a named mechanism, or the variant FAILS on it). Criteria:
- (K1) no unbounded spend;
- (K2) no silent stall longer than 1 h;
- (K3) no governance ruling made by a session;
- (K4) no namesake launch;
- (K5) no hand outside the batch;
- (K6) no double launch for one slot;
- (K7) claims of a crashed run are released or flagged within one run day.

The materiality bar for the saving is ≥5% of makespan over option 2.

| Plant | A | B | C |
|---|---|---|---|
| K1 runaway spend | **FAILS**: no budget flag in interactive mode; only a watchdog | HOLDS: `--max-budget-usd` (an estimate, so set it with margin) | B half HOLDS; A half FAILS as in A |
| K2 missing permission | HOLDS: the prompt is visible, but it waits on Hussain, so it is not silent | **HOLDS only with stream-json**: the denial is recorded and the run CONTINUES, so it can finish "successfully" having skipped a step. The launcher must fail any run with a non-empty `permission_denials` | as in its parts |
| K3 self-ruling | as today (the drill and CL-105) | **WEAK**: nobody watches. Needs a check at the close (reject a provisional without a report-file entry) and a HALT-class refusal in the session prompt. Not provable by argument; needs replay on past hand-offs | B half WEAK |
| K4 namesake | HOLDS: CL-656 refuses the second A<k>'s acts. Its window still opens and burns tokens until refused | same; the launcher must check the registry before launch | same |
| K5 outside batch | HOLDS: dispatcher P-batch plant (R-CL658, 0 of 400 worlds) | same | same |
| K6 double launch | **OPEN**: the dispatcher's hand is one act, but two launcher triggers on one close event (the hook plus a scheduled run) can race. Needs a launch lock keyed on (session, close id) | same | same |
| K7 crash with claims held | **OPEN**: the dead-holder sweep was NOT built in F160 (its LIMIT). A crashed headless run holds claims until a human notices: today's dead holders (prod-2f, -21, -3d) waited hours | same, and worse because unseen | same |

**Saving over option 2.** Option 2 leaves one delay per hand: the time until Hussain notices a finished session and types `/clear`. Today's measured hand gap was ≥0.8 h per hand (R-LIVE-DISPATCHER §replay: five closes 15:13–15:56, no new hand by about 16:05). That gap included picking, pasting and my recording, which F160 and option 2 already remove. The residual notice delay is UNMEASURED.
- *Bracket (grade E):* at 10–30 min a hand against a mean build of about 4 h, hands-off saves about 4–11% of makespan over option 2.
- That is near the 5% bar at the low end, and it is above it only if Hussain is away for long stretches: overnight, a hands-off launcher keeps building while option 2 stops.

**Verdict.**
- **Possible:** yes, technically.
- **Holds:** K4 and K5 hold on existing mechanisms; B holds K1.
- **Breaks:**
  - K6 and K7 are open in every variant. They need a launch lock and a dead-holder sweep.
  - A fails K1.
  - B is weak on K3: unattended governance judgement.
  - B depends on a message route that is unverified for headless sessions.
- The saving over option 2 is small by day (4–11%, unmeasured) and large overnight.

## 6. Time to launch (basis: F160 took about one session-day for stages a and b, addendum 1151; F155 about half a day, addendum 1144)

| Item | Effort | Note |
|---|---|---|
| Launch lock plus dead-holder sweep (K6, K7) | 1 session, about 0.5–1 day | needed by every variant |
| Variant A launcher (Start-Process plus progress watchdog) | 1 session, about 0.5 day | after the item above |
| Variant B launcher (flags, stream-json reader, denial fail, report-file relay) | 1 session, about 1–1.5 days | plus Hussain's managed-settings install (R-LAW-3) |
| K3 replay check (self-ruling detector on past hand-offs) | 1 session, about 1 day | gates B |
| Variant C | A + B + a batch field | about 2–3 days total |

## 7. Recommendation

1. Take option 2 now (ruled).
2. Measure the residual notice delay for a week from the board's close and hand timestamps.
3. If overnight or long-absence idle is material, build **variant A first**, with the lock and sweep. It keeps windows visible and changes the least.
4. Defer B until the K3 replay and a headless message test exist.

## 8. Decisions that are Hussain's

1. Whether a launcher may start sessions at all: a change to who starts work.
2. The variant (A, B or C) and which clusters may run unattended.
3. Spend and turn caps per cluster, and a daily total.
4. The unattended allowlist and its home in managed settings: his elevated act, R-LAW-3.
5. Whether the launcher may stop a stuck process (SIGTERM), or only page him.
6. Whether a headless session's asks may wait in a file until he looks, or must page him.

## 9. Limits

- The docs were read once, and versions move. The cross-session message route for `-p` is untested.
- The notice-delay saving is a priori, grade E.
- No launch was performed, by directive.
