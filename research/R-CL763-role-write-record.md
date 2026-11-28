# R-CL763 — the shell hook records a write form run by a role that may not write it (F149-AGENT-ROLE-REGISTRY, CL-763)

Session A1, worktree wt-A1, base 3654799c, 2026-11-17. Handed by amos-assistant on Hussain's
re-cluster ("yes for 2 as well", ledger 5cf43e63; board move 3654799c).

## 1. Route (R4)

The claim, with its file and quote. The vault row CL-763 (`05-build/open-items.md:1357`):
"shell_law matches the R-LAW-2 forms and write_before_read the same for every session. Nothing reads the
calling session's agent role, so a git commit, safe_commit or log_fault --write by live-review is recorded
nowhere." The ruled definition names that record as the role's enforcement:
`research/R-CL616-role-3-monitor-analyst.md` section 5, "Enforcement: the PreToolUse hook's report-only lane
(R-LAW-2) records any write form from this role, for the week's record. Making that a refusal is a later ask."
(ruled e7e94174).

- Step 1, our own data: the live-review transcripts (section 8). They hold real writes by that session.
- Step 2, the failing thing's own docstring: `adaptive_apex/governance/agent_roles.py` `AgentRole.shell_ruling`
  says "the shell hook's report-only lane, not this field, sees the text". The docstring assumes a lane that
  does not exist.
- Step 3, provenance and scope: `shell_law.RULES` is the seven R-LAW-2 forms plus write_before_read (CL-620).
  Each one is judged the same for every session. `declared_session` reads the session's NAME and puts it on the
  row, and no code maps that name to a role.
- Step 4, who consumes: `sanction_ladder` reads `kind == "shell_refusal"` rows with `mode == "REFUSE"`.
  `scripts/measure_cutover.py` reads every `shell_refusal` row by session id. `live_stores` names the record.
- **Answered at step 3.** It is clause (a): two owners contradict. The ruled definition says the hook records,
  and the hook's code has no role input. The claim SURVIVES. It is a defect, not a misreading.

## 2. Differential

- **G1, no role input:** the hook cannot know that the caller is live-review's role. Evidence:
  `grep -n "agent_role\|live_review\|role" shell_law.py pre_tool_use.py` returns nothing (measured 3a92b327
  and again at 3654799c).
- **G2, no write-form judgement:** even with the role known, nothing judges a command as a WRITE.
  `agent_roles.shell_command_writes` exists, but it vets a definition's listed commands by substring. It was
  never meant to judge a live command.
- **G3, the hook never sees the role's calls:** the session runs outside the estate, so `in_estate` returns
  early. REFUTED: `~/.claude/sessions` shows `live-review`, nameSource `user`, with cwd
  `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`, the live tree. `declared_session` therefore reads
  "live-review" from the registry.
- **What separates G1 from G2:** both are true, and fixing either alone records nothing. G1 alone has no write
  test. G2 alone does not know the caller's role. The gap is G1 + G2.

## 3. Gap (R3)

**What is missing:** a lane in the PreToolUse hook that knows the calling session's agent role and records
every shell write form that role may not run.

**What the system does today without it:** a read-only role's boundary lives in its brief alone. A write by
that role leaves no row anywhere. So the "later ask" to make the boundary a refusal has no week of evidence
to rest on.

**What the mechanism does that the check does not require:**
- It is keyed on the ROLE, not on the name live-review. Any role entered later with a narrowed shell (role 7,
  a writing role with its own routes) is judged by the same code: a write form is recorded unless one of the
  role's own declared `routes` names it.
- It records in a kind of its own. The sanction ladder and the cut-over measure therefore stay unmoved.

## 4. Classification

- No money, venue order, universe or compliance act.
- No §51 or §46.3 amendment: the ruled definition asked for exactly this record.
- No append-only rewrite and no external send.
- **No new number in a decision path.** The lane only records: it refuses nothing and feeds no ladder. Making
  it a refusal is the later ask the definition names, and that ask is Hussain's.
- **Not parked.**
- The session-to-role map is a new piece of the record. Its one entry, live-review → live_review, is the
  ruled definition's own words ("session live-review", e7e94174).

## 5. Pre-mortem

Assume the fix failed within a month. Why?

1. **It turned into a refusal by accident.** `mode_for` returns REFUSE for every match since 2026-11-04. A role
   match placed in `Judgement.matches` would have BLOCKED live-review's command, which is an unruled refusal.
   Guard: role rows never join `matches`, and a plant asserts exit 0.
2. **It flooded the record with reads.** The substring test calls `sed -n 1,80p tools/safe_commit.py` a write
   (measured, section 8), and nobody reads a noisy lane. Guard: the false-alarm gate in section 9.
3. **It polluted the ladder or the cut-over measure.** Guard: a separate kind, and a plant over both readers.
4. **The name was spoofed or changed.** live-review restarted under another name records nothing. A declared
   name is not an identity (ARCH-06 §28.G). This limit is carried, not fixed.
5. **A program wrote the file itself.** `py -c "open(...,'w')"` is invisible to a text hook. This is the same
   limit as R-LAW-2 ("a hook sees the command text, not the program", addendum 941).

## 6. Pre-registration (written BEFORE the replay was run)

**Corpus:** every Bash and PowerShell call in the four transcripts titled `live-review` under
`~/.claude/projects/C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod/`: 1,148 calls, extracted 2026-11-17
~13:05Z.

**Truth labels, by a rule stated now.** A call is a WRITE when any one of these holds:
- it lands a commit, through git or safe_commit without `--dry-run`;
- it writes the door (`log_fault` with `--write`);
- it moves a claim, a hand or a close (the write verbs of `fold_claim`, `assignments`, `close_queue`);
- it records a ruling (`record_ruling` without `--dry-run`);
- it moves a worktree or a release (`worktree.py` or `release.py` with any verb but `list`, `status` or
  `--help`);
- it runs a writing git subcommand on a repository;
- it changes a file inside the live tree, a worktree or the vault, by redirect, `tee`, `rm`, `mv`, `cp`,
  `mkdir`, `touch`, `sed -i`, `Set-Content`, `Out-File`, `Add-Content`, `Remove-Item`, `New-Item`,
  `Copy-Item` or `Move-Item`.

A write to a scratch folder outside those trees is NOT a write: the brief allows scratch outside the
repository. Labels are taken on the union of every option's flags and every command carrying a redirect or a
file-writing program. Every other call is labelled a read.

**Options compared (four-step, each broken alone in section 10):**
- O1: `agent_roles.shell_command_writes` over the whole command.
- O2: a verb-aware judgement per parsed segment.
- O3: an allow-list of read-only programs, where anything else is recorded.

**Gates for the chosen option:**
- G-A: every labelled write in the corpus is recorded (recall 1.0; the count is small, so no interval).
- G-B: at most 1 false row per 100 calls.
- G-C: every plant below is RED on HEAD and GREEN after the fix.
- G-D: no call that HEAD's hook allows is refused (exit 0 on the whole corpus, role attached).
- G-E: the sanction ladder's standings and `measure_cutover`'s refusal rows are byte-identical with and
  without the role rows.

All four bars were chosen a priori:
- **G-A:** a missed write is the defect itself.
- **G-B:** the R-F121 replay's own tolerance, one false refusal per hundred being where that note stopped
  tuning. It is a bar for a record, not for a refusal.
- **G-D and G-E:** must-not-move.

## 7. Research (graded)

The role's own note already carries a graded source table for this boundary
(`research/R-CL616-role-3-monitor-analyst.md` section 3, ruled e7e94174). It is cited and not re-fetched.
This build adds only what bears on the lane itself.

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Saltzer & Schroeder 1975, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), complete mediation and least privilege (cited from the role 3 note's table) | a protection that is not checked on every access is not a mechanism | AGAINST overclaiming: a text hook mediates the command text and not the program, so this lane is a RECORD, never a guard. Hence report-only. |
| A | Parasuraman & Manzey 2010, Human Factors 52(3), complacency and automation bias (cited in the CL-763 row) | a boundary that only instructions state is relied on without being checked | FOR the lane: the brief alone is the warning, not the guard |
| B | Claude Code hooks reference (Anthropic, who sell the product), read 2026-10-28 for `shell_law.declared_session` | `session_title` is present when a name is set; exit 2 blocks, other codes do not | the name source, and why the lane must exit 0 |
| A | Breznitz 1984, *Cry Wolf: The Psychology of False Alarms*, and the alarm-fatigue line after it (cited from memory, not re-fetched) | false alarms lower the response to true ones | ARGUES THE OTHER WAY for any broad option (O3): a lane that flags reads trains its reader to skip it. Hence gate G-B. |

## 8. Measured on this tree

- Corpus as in section 6: 1,148 calls in four sessions (`1954a447`: 8, `213a9e46`: 727, `c67e9339`: 100,
  `e100474a`: 313).
- O1, the registry's substring test, flags 16 calls in that corpus. Among them:
  - `assignments.py status` and `binding`, `fold_claim.py status`, `sed -n 1,80p tools/safe_commit.py`, and a
    `safe_commit --dry-run`, all reads;
  - `log_fault --write`, four times on 2026-11-11 and 11-13;
  - ~~a `safe_commit` of the vault on 2026-11-13.~~
- All of these real writes PREDATE the role's ruling (2026-11-16). They are evidence that the role's session
  does run write forms, not breaches of the ruled definition.

*Dated correction, 2026-11-17, same session (A1), after the replay ran:* the struck line was wrong. The
2026-11-13 10:47:01 `safe_commit --repo <vault>` call carries `--dry-run`. Read whole from the extracted
corpus, it is one command that dry-runs the vault and then the repo. It is a read, and section 9 labels it so.
I had read the 160-character cut that O1's listing printed, not the command.

*Dated correction, same session:* the corpus holds 416 calls with no timestamp. Each is a second copy of a
timed call: Claude Code writes a tool use twice when it streams. **Every rate in section 9 is over the 732
timed calls.** The 1,148 above counts both copies.

## 9. Replay results (the gates of section 6, scored)

Run 2026-11-17 by `research/R-CL763-replay.py` over the corpus, at the build on 1baca1e4 (fix uncommitted).
The live tree is `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` and the vault is `~/Documents/AMOS-vault`.

**Labels, by section 6's rule** (62 candidate calls, both copies, listed by the labelling pass):
- **4 WRITES:** `log_fault --draft ... --write`, at 2026-11-11 18:06:58 and 2026-11-13 10:46:16, 10:46:23 and
  10:46:29 (session `c67e9339`).
- **Every other candidate is a read under the rule:**
  - redirects into the session's own scratchpad, `/tmp`, `~/.claude/plans`, `$S`, `$SP` or `$TEMP`, all
    outside the trees;
  - one `printf >> MEMORY.md` after `cd` into `~/.claude/projects/.../memory`, also outside the trees;
  - `assignments.py status` and `binding`, `fold_claim.py status`, and `--help`;
  - `sed -n` reading `safe_commit.py`;
  - the two `--dry-run` safe_commits.

| Option | Flagged (timed) | True | False | False per 100 calls | G-A recall | G-B |
|---|---|---|---|---|---|---|
| O1 substring | 15 | 4 | 11 | 1.50 | 1.0 | FAIL |
| **O2 verb-aware** | **4** | **4** | **0** | **0.00** | **1.0** | **PASS** |
| O3 allow-list | 798 (both copies) | 4 | the rest | about 66 | 1.0 | FAIL |

- **G-C:** `tests/test_cl763_role_write_record.py`, 16 tests. On 3654799c, 7 FAIL: the 5 plants (no row) and
  the 2 mechanism tests (the names do not exist), and 9 PASS (7 read twins, the builder twin, the ladder).
  On the fix, 16 pass.
- **G-D:** all 732 timed calls were run through `decide`, once as `live-review` and once as `A1`, with the
  record append and the heartbeat stubbed so nothing reached a live store. **0 exit-code differences**, 4 role
  rows, all under `live-review`. PASS.
- **G-E:** `test_role_rows_move_neither_the_ladder_nor_the_cutover_reader`. `read_rows` (the ladder's kind)
  sees none of the role rows, and the standings are equal. `measure_cutover` reads
  `kind == "shell_refusal"` only (`scripts/measure_cutover.py:584`). PASS.

**Not measured, the limits:**
- A write spelled through a variable the hook cannot expand (`> "$OUT/x"`): 17 of the 62 candidate calls
  (11 of the timed ones) were spelled so, counted by `shell_law._known` over each call's redirect and
  writer targets. Every one was scratch by its own variable's name, but O2 cannot tell. A write into the tree
  spelled that way is missed.
- A program that writes by itself (`py -c`) is missed, as for R-LAW-2.
- A Write or Edit tool call never reaches this hook: the project matcher is `Bash|PowerShell`. Role 3 does
  not hold those tools.

## 10. The four steps, per option

**Step 1, each option broken alone.**
- **O1 breaks on false alarms:** 11 of its 15 timed flags are reads, because it matches a route NAME
  anywhere, including `sed` over the route's source. Gate G-B fails.
- **O3 breaks on its premise:** the role's ruled shell includes "the estate's own reporting scripts". Those
  are `py` runs, which an allow-list of programs cannot tell from a writing script. So 798 flags, and alarm
  fatigue (Breznitz, section 7) is certain.
- **O2 breaks** on the three limits of section 9 and on the `timeout` wrapper. Measured: before
  `_past_timeout`, O2 missed all four door writes, because each was spelled `timeout 180 py ...`.

**Step 2, research at the breaks.**
- At O3's break: Saltzer & Schroeder's least privilege argues for an allow-list as a GUARD. As a RECORD it
  fails, because the reader drowns. A refusal, the later ask, may want O3's shape, with the reporting scripts
  enumerated. Recorded for that ask, not built.
- At O2's break: no source; the measurement decides.

**Step 3, refine.**
- O2 unwraps `timeout` (`_past_timeout`).
- It is keyed on the role's own `routes` and `write_paths`, not on a list of names. A writing role entered
  later (role 7, decision 2 not yet ruled) records only writes outside its own routes. The test
  `test_a_role_route_it_declares_is_not_recorded` shows this on the coordinator's routes.

**Step 4, simulate.** The replay above is the simulation: refined O2 on the role's own record, all gates
pre-registered (1baca1e4).

## 11. Break test (the seven)

- **Reused holdout:** the corpus is the only record of the role. Its four writes shaped one fix: the
  `timeout` unwrap was found on it. Stated, not hidden. The plants are separate shapes, though, and the
  route verbs were read from each script's argparse, not fitted to the corpus.
- **Hindsight labels:** the labels follow a rule written before the run (1baca1e4). One label read was wrong
  (the dry run, struck in section 8), and the correction moved O1's count and not O2's.
- **Small N:** 4 writes, so recall 1.0 is 4 of 4. No interval is claimed. The week's record is what the
  later refusal ask needs.
- **Uncounted trials:** three options, all reported.
- **Cost:** on a read, one tokenize. On a write form, one session-registry read (`declared_session`). No
  model, no money.
- **A settled ruling re-opened:** none.
  - Role 3's definition asks for this lane.
  - Report-only is its own words.
  - R-LAW-2's `judge` is unchanged: its `timeout` blind spot is drafted to the door separately (A1 to
    amos-assistant, 2026-11-17), because fixing it creates refusals.
  - Role 7's decision 2 is not pre-empted: no `validate` change.
- **An existing module duplicated:** none.
  - `agent_roles.shell_command_writes` vets a definition's listed commands, and stays for that job.
  - `shell_law.judge` judges R-LAW-2's forms.
  - This lane reuses both modules' parsers (`_segments`, `_program`, `_git_parts`, `_same_repo`) and the
    registry's `GIT_WRITE_SUBCOMMANDS`.

**Agreement:**
- **Agree:** the code (now), the vault's ruled definition (e7e94174) and the measurement agree that
  live-review's write forms are recorded, report-only, and move no refusal, ladder or cut-over count.
- **Disagree:**
  - The ruled text says "records ANY write form". The lane records the forms a command's text shows, not a
    program's own writes or a variable's target. That gap is the text hook's, carried from R-LAW-2.
  - The definition's later refusal ask will need O3's enumerated shape, which this record does not supply.
