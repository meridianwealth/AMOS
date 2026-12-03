# R-CL1041: entries in the temp folder that no ordinary session can open or remove, and nothing names their maker (F267-PRIVILEGED-TEMP-ENTRY, CL-1041)

Session A4, worktree wt-A4, 2026-12-03. Owner module `tools/scratch_sweep.py`. Logged from A15's
2026-11-29 draft (F244 / CL-915, `research/R-CL915-pytest-shared-basetemp.md` section 4).

## 1. Route (R4, in order)

The claim: `research/cl915_residual_fault_draft.json`, "fault": *"A process holding a privilege
ordinary sessions lack left entries in the shared pytest folder `%TEMP%/pytest-of-info`
(`pytest-current` ... and the numbered folder `pytest-12625`) that this user can neither read nor
remove ... and which process made the entries is not identified"*.

1. Our own cached data: the temp folder itself, probed 2026-12-03 (section 8). The claim holds and is
   LARGER than drafted: four entries in pytest-of-info, not two, and 13,517 more at the top of %TEMP%.
2. The owner's docstring, `tools/scratch_sweep.py`: *"A folder this account cannot read (made by an
   elevated task) is counted as UNREADABLE and left."* It counts them only under `--apply`, names
   none, and never looks inside `pytest-of-<user>`. The docstring assumes an "elevated task"; no
   AMOS task is elevated (section 8), so the assumption is unchecked.
3. Provenance and scope: CL-664 (F161) made gate and suite scratch owned and self-removing; its scope
   is processes that remove their own scratch, not scratch another token made.
4. Consumers: every pytest run that keeps its base in pytest-of-info (`cleanup_dead_symlinks`
   WinError 5, CL-915), and `scratch_sweep --apply` (leaves them).
5. The store of what happened: `data/health/harness_ledger.jsonl` shows the nightly task "Running"
   from 2026-11-29T02:30 (limit PT3H), the window of the 04:26 entries.
6. Ledger: no disposition on CL-1041 beyond its logging (door 9836efdb).
7. External research only after: section 6.

Answered at step 1 and 5: the defect claim SURVIVES (clause (b)); nothing reports the entries.

## 2. Differential

- **(G1) An interactive elevated process** (a "Run as administrator" shell). Fits the symlink
  privilege; does not fit the scale or regularity: 13,521 folders across 2026-03-17 to 2026-12-02,
  daily, concentrated 02h-09h.
- **(G2) The estate's own S4U scheduled tasks** (AMOS Health Checker Nightly 02:30, Nightly Backup
  05:30, Loop Manager; all `user=info logon=S4U runlevel=Limited`). Fits the hours (02h:622 03h:824
  04h:534 05h:493 06h:1634 07h:4443 08h:3316 09h:865, against 13h-23h near zero), fits `as-` (the
  suite's own scratch root, CL-664) appearing PRIVILEGED only at 02:42-02:45 on nightly days, and fits
  each harness prefix being PRIVILEGED in about one in ten (mc-hc- 4,530 of 45,602; mc-s28f-wt-
  2,700 of 28,946), the share of suite runs the nightly makes.
- **(G3) Another principal entirely** (SYSTEM, another user). Ruled out: pytest names its folder
  `pytest-of-<getuser()>` and these sit in `pytest-of-info` inside this user's %TEMP%.

Separating evidence: hour-of-day and the `as-` root favour G2. What G2 does NOT yet explain is why an
S4U token with RunLevel Limited owns its folders as someone this session's token is not. That leg is
E (section 6), and the build does not depend on it: the report names entries and their window, which
holds under G1 or G2.

## 3. Gap (R3)

Missing: any report that an entry in the temp folder, or in pytest's per-user folder, is DENIED to
this account, when it was made, and whether this account can even ask who owns it. Today: the sweep
counts unreadable folders only during `--apply`, as a bare number; pytest-of-<user> is never looked
at; and the estate had 13,521 such folders without knowing (the draft said two).

What the mechanism does that the check does not require: it separates LOCKED (owner answers; this
account, as owner, can repair the DACL) from PRIVILEGED (owner query refused; only the maker's
privilege can remove it), groups by prefix with each group's made window and an hour-of-day profile
so the maker can be found, excludes busy files (sharing violations are not foreign owners), and
removes nothing.

## 4. Classification

Not money, venue order, universe, compliance, a §51/§46.3 amendment, an append-only rewrite or an
external send. No new number in a decision path (`each=20` is a display cut-off, chosen a priori so a
report stays one screen). Removing the PRIVILEGED entries is an act at the maker's privilege: the
operator's, from an elevated shell. That is an external act, not a ruling.

## 5. Pre-mortem: it failed in a month, why?

- The report is read by nobody: it prints in a tool run by hand. Mitigation recorded as a LEFTOVER:
  a health component reading `foreign_entries` (counts only) is the natural consumer; not built here
  (health files are not in this claim).
- The count keeps growing because the maker keeps leaking: the report names it but does not stop it.
  That is the second LEFTOVER (section 11).
- Slow on a large %TEMP%: one owner query per refused entry; measured about 2 minutes for 13,521 on
  this machine. Acceptable for a hand-run tool; a health consumer should sample.

## 6. Sources, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| D (own measurement) | `icacls` on a `tempfile.mkdtemp` folder made by this session, CPython 3.14.3, 2026-12-03 | DACL is exactly `NT AUTHORITY\SYSTEM:(OI)(CI)(F)`, `BUILTIN\Administrators:(OI)(CI)(F)`, `OWNER RIGHTS:(OI)(CI)(F)`: no ACE for the user. Access turns on who OWNS the folder | this interpreter; `Lib/tempfile.py` line 385 `_os.mkdir(file, 0o700)` |
| A | CPython 3.13 change gh-118486 (CVE-2024-4030): on Windows `os.mkdir` with mode 0o700 applies an access-control list restricting the folder to the current user and administrators (recalled, not re-fetched this session; the D row above is its measurement here) | explains why mkdtemp folders are owner-only since 3.13 | Windows, Python >= 3.13 |
| A | Microsoft, well-known SID OWNER RIGHTS (S-1-3-4): an ACE for it replaces the owner's implicit READ_CONTROL and WRITE_DAC (recalled, not re-fetched) | a non-owner cannot read the owner either: the WinError 5 on the owner query | NTFS |
| A, arguing the other way | Microsoft, Task Scheduler: RunLevel "Limited" runs with a filtered (non-elevated) token (recalled) | if so, the S4U nightly would own its folders as `info` like this session, and G2 would not explain the lock-out | contradicts G2's mechanism, not its timing |
| E | Pre-register: a one-off S4U task, RunLevel Limited, as info, that runs `whoami /groups` and makes one mkdtemp folder, read from an interactive session | settles G2's mechanism | creating a scheduled task is the operator's act |

Decided on: the D measurement and the A source that matches it. G2's token question is E and is not
leaned on.

## 7. Reconciliation

Code: the sweep's docstring says "made by an elevated task". Vault/record: no AMOS task is elevated
(`Get-ScheduledTask`, RunLevel Limited on all five). Research: Limited means filtered. The three
disagree on the maker. WHY: the docstring's "elevated" was an unchecked assumption (stale document);
the timing evidence points at the S4U tasks anyway; the token detail is unmeasured. The report is
written so it is true whichever maker it is: it says "a process this account cannot name", gives the
window, and does not assert elevation.

## 8. Measured on our stores (derived from data, 2026-12-03 ~00:40Z)

- `%TEMP%\pytest-of-info`: `pytest-12625` (04:26:28), `pytest-12626` (04:26:49), `pytest-12627`
  (04:27:11), `pytest-current` (link, reparse tag 0xa000000c, 04:26:57): listing, readlink and
  `GetNamedSecurityInfoW` owner query all refused with error 5. Its readable siblings (12675, 12683,
  12684, 12685) answer owner `ADAPTIVE_APEX\info`.
- `%TEMP%` top level: 13,517 folders refused the same way, made 2026-03-17 05:22 to 2026-12-02 16:11,
  hour profile in section 2. Readable folders of the same prefixes number about nine for every one
  refused.
- This session: not elevated (`WindowsPrincipal.IsInRole(Administrator)` False).
- AMOS tasks: Bridge, Health Checker Nightly, Health Watcher, Loop Manager, Nightly Backup, each
  `user=info logon=S4U runlevel=Limited`. No non-Microsoft task runs Highest as info.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1041_privileged_temp_entry.py

No figure, threshold or policy moves: the report changes no decision and removes nothing. No MC is
owed (drill step 13 applies "where a figure, threshold or policy moves").

## 10. Break-test before adopting

- Reused holdout, hindsight labels, small N, uncounted trials, cost differences: not applicable, no
  statistic is adopted.
- A settled ruling it re-opens: none. CL-664's rule that `--apply` is the operator's act stands; the
  report removes nothing.
- An existing module it duplicates: `adaptive_apex/governance/low_integrity.py` launches low-integrity
  processes and has no owner query; `scratch.py` has owner RECORDS, not owner SIDs. Inventory checked
  for "unreadable", "acl", "elevated", "owner sid".
- On the live store the first version BROKE twice: (1) busy `.tmp` files were reported LOCKED, a
  sharing violation read as a foreign owner; fixed by judging only folders and links and counting
  only access-denied; (2) 13,521 one-line entries; fixed by grouping past 20. Both are pinned.

**Agreement:** the D measurement (owner-only DACL), the timing (02h-09h, `as-` at 02:42) and the
A source on OWNER RIGHTS agree that the entries are folders owned by a token other than this
session's; they DISAGREE on which token (Task Scheduler's Limited says the nightly should be filtered
like us), and that disagreement is carried as E, not resolved.

## 11. What is left (for the LEFTOVERS block)

- The removal of the 13,521 PRIVILEGED entries: the operator's act from an elevated shell (an
  external act, no ruling).
- The maker keeps leaking: if G2 holds, the nightly makes scratch it does not remove, and only the
  nightly's own token can remove it. A nightly-side sweep is the fix; nightly files are held by A6
  (F120) and are not in this claim.
- A health consumer for `foreign_entries` (counts by class), so the number is watched, not hand-run.
- The E probe in section 6.
