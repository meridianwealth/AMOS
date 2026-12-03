# R-CL1049: what the S4U tasks make, no ordinary session can open or remove (F274-NIGHTLY-SCRATCH-UNREMOVABLE, CL-1049)

Session A4, worktree wt-A4, 2026-12-03. Owner module `adaptive_apex/token_owner.py` (new), wired at
`adaptive_apex/__init__.py`. Follows `research/R-CL1041-privileged-temp-entry.md` (sections 2, 6, 8, 11),
whose open E question this note answers by measurement.

## 1. Route (R4, in order)

The claim, vault `05-build/open-items.md` row CL-1049: *"13,517 harness scratch folders at the top of `%TEMP%`
... are denied to every ordinary session, listing and owner query alike, so neither the run that made them nor
`tools/scratch_sweep.py --apply` can remove them, and they grow daily"*.

1. Our own cached data: the live tree's `data/` (section 8). The newest 3,000 files by create time: 2,979 owned by
   `BUILTIN\Administrators` (S-1-5-32-544), 21 by `ADAPTIVE_APEX\info` (the interactive sessions' notice files).
   The S4U loops write `data/`; so the S4U token's default owner is Administrators. Answered here.
2. The owner's docstring, `adaptive_apex/governance/scratch.py`: *"What it does not do: delete anything it did not
   make."* and `sweep`: *"A root with no readable owner record ... is kept and listed"*. A root made by an S4U
   process has an unreadable owner record for every interactive session, so it is kept forever by them.
3. Provenance and scope: CL-664 made scratch owned and self-removing within ONE token; CL-1041 named the refused
   entries and carried the maker as E.
4. Consumers: `scratch.sweep` (every suite and gate run), `tools/scratch_sweep.py`, pytest's `cleanup_dead_symlinks`.
5. Store: the temp folder (CL-1041 section 8); `Get-CimInstance Win32_Process`: 29 python processes in session 0
   (the S4U tasks' children), each refusing `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` from this session
   with error 5, while every session-1 python process answers.
6. Ledger: CL-1049 logged at b974d1fa, no disposition.

The claim SURVIVES and its mechanism is named at step 1.

## 2. Differential

- **(G-a) The S4U token's default owner is Administrators.** The `mkdtemp` DACL (SYSTEM, Administrators,
  OWNER RIGHTS) then grants only tokens with Administrators ENABLED; the interactive token holds it deny-only
  (`whoami /groups`: "Group used for deny only"). Fits the 2,979/3,000 data files, the 02h-09h profile (the
  nightly suite and its gates), and the one-in-ten share of each prefix.
- **(G-b) The S4U processes are a different user** (another SID). Ruled out: `pytest-of-info` and the paths are
  this user's, and the readable siblings answer `info`.
- **(G-c) The S4U processes leak and an interactive run would too, if it were the maker.** True but not the gap: an
  interactive leak is removable by the next interactive sweep (CL-664); the 13,521 are exactly the ones nobody can.

Separating evidence: owner SIDs of files the S4U loops wrote (D). G-a.

## 3. Gap (R3)

Missing: any agreement between the estate's two logon types on who OWNS what they make. Today an S4U process
owns everything as Administrators; anything it leaks where the DACL rests on the owner (every `mkdtemp`, since
CPython 3.13) is removable only by a token with Administrators enabled, which no session has, and the CL-664 sweep
in an interactive run reads its owner record as unknown and keeps it.

What the mechanism does that the check does not require: it changes ownership for EVERY object an S4U process and
its children make (data files, caches, git worktrees, pytest bases), not only temp folders; it covers an entry point
written tomorrow (it runs at `import adaptive_apex`); it records what it did (`adaptive_apex.TOKEN_OWNER`); and a
test on the real token runs inside the nightly's own S4U suite every night, so the claim is re-proved where it
matters, not only here where it is trivially true.

## 4. Classification

Not money, a venue order, the universe or compliance; no §51/§46.3 amendment; no append-only rewrite; no external
send; no new number in a decision path. It changes the default owner of objects the live loops make, from
Administrators to the same human user; nothing in the code grants or checks access by owner (grep for `icacls`,
`SetNamedSecurityInfo`, `takeown`, `OWNER RIGHTS`: only `low_integrity.py`'s integrity label). Engineering row, no
ruling. Removing the 13,521 already made is the operator's elevated act (CL-664: `--apply` waits on his word).

## 5. Pre-mortem: it failed in a month, why?

- The set is refused under S4U (e.g. ERROR_INVALID_OWNER 1307). Recorded as `refused`, never raised; and
  `test_real_token_reads_and_this_process_owns_what_it_makes_as_its_user` runs in the nightly's S4U suite and reds.
- A task's top process makes scratch before it imports `adaptive_apex`. The five `.cmd` entries run a script that
  imports the package first; a leak from before the import is the residual. The Bridge task runs another repository
  and is out of scope (LEFTOVER).
- The child does not inherit. Measured that a changed default token field does (section 8), and the child test runs
  nightly under S4U.
- Something relied on Administrators ownership. Searched; nothing does (section 4).

## 6. Sources, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| D | `data/` owner SIDs, 2026-12-03 (section 8) | S4U-made files owned by Administrators | this machine, these tasks |
| D | parent sets `TokenPrimaryGroup` to S-1-5-32-545, child and python->cmd->python grandchild read it back | a changed default token field reaches children | primary group, not owner: same token-default copy |
| A | learn.microsoft.com, "Owner of a New Object": *"The owner of a new object is the default owner security identifier (SID) from the primary or impersonation token of the creating process."* | setting the token's default owner sets the owner of what the process makes | creating process only |
| A | learn.microsoft.com, CreateProcessW: *"The new process runs in the security context of the calling process."*; "Access Tokens": *"Every process executed on behalf of this user has a copy of this access token."* | the child's token is a copy | does not name DefaultOwner (the D row measures it) |
| A | docs.python.org What's New 3.13 and cpython gh-118486 (CVE-2024-4030); CPython `Lib/test/test_os.py` SDDL `D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;OW)` | the mkdtemp DACL rests on the owner | Windows, 3.13+ and backports |
| A | learn.microsoft.com archived Vista note on OwnerRights: the access check uses those ACEs *"to determine the owner's rights"* | an Administrators-owned folder grants a token matching Administrators | does not treat deny-only |
| A, arguing the other way | Microsoft KB 947721 (archived): *"UAC will ensure the user account is being used as owner for all objects created locally"*; Task Scheduler: Limited runs a *"least privileges (UAC) token"* | the S4U token should own as the user | contradicted by the D row on this machine; written for Vista-2008 R2, silent on S4U |
| B | Cymulate blog, 2026-03-17 (sells breach-and-attack simulation): Task Scheduler grants a batch-logon task the maximum rights | batch logons can come out unrestricted | password batch logon, not S4U; MSRC did not accept it |

Decided on the D rows and the A rows they match. The disagreement with KB 947721 is carried (section 9).

## 7. Reconciliation

Code: CL-664's sweep assumes the next run can read a dead run's owner record. Vault: CL-1049 says only the maker's
token can remove. Research: Microsoft says a Limited task's token is filtered and owns as the user. The code is right
for one token and wrong across two; the vault row is right; the research is contradicted by our own store on this
machine (an assumption the platform does not hold for S4U, or documentation stale since Vista). The fix does not
depend on which: it sets the owner explicitly, so it holds whether the S4U token is filtered or not.

## 8. Measured on our stores (derived from data, 2026-12-03 ~10:10-10:40Z)

- Owners of the newest 3,000 files under `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data` by create time:
  2,979 `S-1-5-32-544 BUILTIN\Administrators` (newest `data/cache/CRL_US_1h.provenance.json`, 12-03 10:14Z),
  21 `S-1-5-21-...-1002 ADAPTIVE_APEX\info` (`data/governance/notice_waiters/*.pid`).
- This session's token (`whoami /groups`): BUILTIN\Administrators and S-1-5-114 "Group used for deny only";
  owner = user; integrity Medium; no group other than the user may be owner.
- Processes: 29 python in session 0 refuse a limited query from this session (error 5); session-1 python answer.
- Inheritance: `TokenPrimaryGroup` set to S-1-5-32-545 in a parent is read back as S-1-5-32-545 by a child
  (`python -I`) and by a python->cmd->python grandchild.
- After the build: `import adaptive_apex` in this session reads `{'state': 'unchanged'}` (owner already the user),
  import time 34 ms total, of which the module and ctypes about 3 ms.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1049_token_owner.py

No figure, threshold or policy moves; no MC is owed (drill step 13). The plant is an Administrators-owned token
reading (RED on HEAD: 7 of 7 failed, ImportError), the twin a user-owned one; two tests run on the real token and
on a child that never imports the package, and they are the live experiment where they matter: the 02:30 nightly
runs the suite as S4U.

## 10. Break-test before adopting

- Reused holdout, hindsight labels, small N, uncounted trials, cost differences: no statistic adopted.
- A settled ruling it re-opens: CL-664's "`--apply` waits on the operator's word" stands; nothing already made is
  removed. CL-616's sandbox rests on integrity labels, which this does not touch.
- An existing module it duplicates: `adaptive_apex/governance/low_integrity.py` duplicates a token to LOWER its
  integrity for a child it launches; it does not set a default owner. Inventory checked for "token owner",
  "default owner", "S4U", "TokenOwner", "SetTokenInformation": none.
- Import-time side effect: placed in a top-level module importing only `os` and (lazily) `ctypes`, so
  `import adaptive_apex` does not load the governance package; a planted reading never overwrites the real record.
- **Disagreement carried:** KB 947721 and Task Scheduler's "Limited" say the owner should already be the user;
  our store says otherwise. The mechanism is honest under either reading.

**Agreement:** the store (2,979 of 3,000 Administrators-owned), the CPython DACL and the OWNER RIGHTS rule agree on
why the folders are closed and that setting the default owner closes the gap; the inheritance leg is measured on a
sibling field, and the owner field itself is proved only where the token differs, by the nightly's S4U run.

## 11. What is left (for the LEFTOVERS block)

- The 13,521 folders already made: the operator's elevated `tools/scratch_sweep.py --apply` (external act).
- The first S4U run after the release carries this code: read the nightly's result for the two real-token tests.
- The Bridge task (another repository) does not import `adaptive_apex`.
- A health consumer for `adaptive_apex.TOKEN_OWNER` in the S4U loops (a `refused` there would otherwise be read
  only by the nightly suite).

### Break test F274-NIGHTLY-SCRATCH-UNREMOVABLE#1
- attack the check's own claim :: `tests/test_cl1049_token_owner.py` (an Administrators-owned token planted, a refused set, an unreadable token; a planted call must not overwrite the real record)
- include files I did not write :: `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\cache\CRL_US_1h.provenance.json` (owner scan of the newest 3,000 files the S4U loops wrote, section 8)
- vary the world size :: NOT PERFORMED
- try the obvious fix and show it is wrong :: `C:\Users\info\AppData\Local\Programs\Python\Python313\Lib\test\test_os.py` (the SDDL `D:P(...)` is PROTECTED, so a user ACE on a scratch root does not reach a nested mkdtemp folder; granting the root is the obvious fix and does not hold)
- run it where I did not write the tests :: `py -3.14 tools/suite_time.py focused --paths adaptive_apex/__init__.py adaptive_apex/token_owner.py tests/test_cl1049_token_owner.py --run` (226 collected, 226 passed)
- reproduce on the unchanged code first :: b974d1fa (7 of 7 failed, ImportError)
- walk it on the AST, not on a string :: NOT PERFORMED
