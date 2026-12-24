# R-CL1100 — the hermetic lane fails four tests on a record temporary and an account read

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1100, 2026-12-24. Built on
31d034ffb. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-1100: *"Five sealed-suite
tests fail in the promotion's hermetic lane with no row carrying them: two read the account name
from an environment the lane does not set ('OSError: No username set in the environment'), two
read a size-verdict gate's print as '(output unreadable)', and one finds a tool without the UTF-8
console setup"*.

- Step 1, our own data: the newest promotion record (`data/governance/promotion_acts.jsonl`, last
  row, commit ce734ba0), `sealed.lanes.hermetic.failing`, still lists four of the five:
  - `test_cl1041_privileged_temp_entry.py`, two nodes: *"OSError: No username set in the
    environment"*;
  - `test_cl467_size_verdict_arm2.py::test_the_gate_reads_red_on_arm3_alone_and_never_on_arm2`:
    *"AssertionError: [] assert (0 == 1)"*;
  - `test_cl474_accepted_reds.py::test_size_verdict_reader_reads_the_gates_own_print_red_on_arm3_alone`:
    *"assert ['(output unreadable)'] == ['arm3 n=200 within-one-step']"*.
  The fifth, cl853's `queue_ab_readout.py`, no longer fails: closed by CL-1064's tool fix, not here.
- Step 2, the docstrings:
  - `gate_report.write_record` says *"it exists with the same text (line endings aside): nothing
    is written"*.
  - `sealed_suite.environment` says *"An ALLOW-LIST environment: nothing of the caller's but
    `KEEP_ENV`"*. `KEEP_ENV` holds no USERNAME.
- Step 5, the store that records what happened: reproduced in the lane's own environment and
  guard (`research/cl1100/hermetic_env_repro.txt`). Under pytest in the hermetic export the gate
  died with *"LiveStoreWrite: open on a live store refused during a test:
  '...\artifacts\.mc_size_verdict_rcl467.json.32736-0.partial'"*.

**Answered at step 5, and step 2 shows a contradiction (clause a).** `write_record` promises
nothing is written for an existing record. `_publish` writes a temporary beside it first, and
only the link then refuses. The contradiction IS the finding.

## 2. Differential

- (a) **The tests are wrong to run a record-writing gate in the lane.** Ruled out as the gap:
  `write_record`'s contract says a re-run of an existing record writes nothing. A test that
  re-runs the gate is reading that contract.
- (b) **`_publish` writes before it looks.** Confirmed: plants P1 and P2 are RED on HEAD, and the
  lane run named the `.partial`.
- (c) **The lane should keep USERNAME.** Possible, but not the gap. Production code already
  tolerates its absence (`scratch_sweep.pytest_root` falls back to "unknown", as pytest does).
  The account an ACL acts on is the token's whatever the environment says, so a test asserting
  the owner must read the token. Widening the allow-list would hide the next test that leans on
  the caller's environment.
- (d) **The test reads the account from the environment.** Confirmed: plant P3 (no USERNAME)
  resolves the account only through the token read.

## 3. Gap (R3)

**Missing:**
- a look before `_publish` writes;
- a token read of this account in the cl1041 tests.

**What the system does today:** every test that runs a gate whose record exists fails in the
hermetic lane with no output, and reads as that gate's fault. The two ACL tests raise before they
test anything.

**What the mechanism does that the check does not require:**
- The look makes `write_record`'s "nothing is written" TRUE for EVERY gate and record, in or out of
  the lane: no `.partial` in `artifacts/` on any re-run, including the scratch path (P2), not only
  for the two tests the row names.
- The link's refusal still guards the race the look cannot see (twin T2).

## 4. Classification

Engineering. No money, venue order, universe or compliance. No §51/§46.3 amendment: no test's
criterion changed, and cl467 and cl474 are untouched. No new number. The cl1041 tests are edited
by function identity: 7 collected before and after
(`research/cl1100/cl1041_collected_before.txt`, `_after.txt`).

## 5. Pre-mortem: "it failed in a month — why?"

- A record is made between the look and the link. **The link still refuses it** (T2).
- Another writer into `artifacts/` makes a temporary before looking. **Answered:**
  `write_record_set` already looks first (*"the folder is absent: ..."*). No other writer was
  found in `gate_report`.
- GetUserNameW fails. It raises with its error code, never silently. Off Windows the test keeps
  `getpass`.

## 6. Sources

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| A | 1 | Python documentation, `getpass.getuser` (the function's own docstring, read in the traceback, Python 3.14) | "Get the username from the environment or password database. First try various environment variables, then the password database. This works on Windows as long as USERNAME is set." | On Windows the name is the ENVIRONMENT's, so an allow-list environment loses it. |
| A | 2 | Microsoft Win32 API, `GetUserNameW` (advapi32), as called and measured here | (measured, not quoted: it returned the token's account with USERNAME, USER, LOGNAME and LNAME all removed, P3) | The account an ACL and the owner query act on. |
| A | 3 | Pillai et al., OSDI 2014, as `_publish`'s own docstring cites it: "rename() and link() are seemingly atomic on all file systems that use techniques like journaling or copy-on-write" | as quoted there | **Argues against a look-then-act:** a look is not atomic, which is why the link stays as the guard. The look only saves a write that the link would refuse anyway. |

## 7. Reconciliation

- **The code:** `_publish` writes, then links.
- **The record:** `write_record`'s docstring says nothing is written for an existing record, and
  CL-378's store guard refuses any test write into `artifacts/`.
- **The research:** the link is the atomic guard, and the look is only an economy.

The code disagreed with its own contract. That is a stale assumption: the docstring predates
CL-232's temp-and-link `_publish`. The fix brings the code back to the contract.

## 8. Measured

Measured on this tree and in a hermetic export of 94c036f1 (`$CLAUDE_JOB_DIR/tmp/seal1100`), in
`sealed_suite.environment(...)` with `guard_source(...)` as the lane builds them:

| Run | Result | Record |
|---|---|---|
| The gate under the lane env and guard, run directly | prints `- arm3 n=200 ...`, rc 1 (the accepted RED) | `research/cl1100/hermetic_env_repro.txt` |
| cl467 node under pytest in the export, HEAD | FAILED, `[]`; the probe's stderr: `LiveStoreWrite ... .mc_size_verdict_rcl467.json.32736-0.partial` | same |
| cl1041 under the lane env, HEAD | 2 failed, 5 passed, `OSError: No username set in the environment` | same |
| The same four nodes + cl1041 whole, fixed files copied into the export | **9 passed**, rc 0, USERNAME absent | `research/cl1100/lane_after_fix.txt` |

Plants on 31d034ffb (`research/cl1100/plants_on_head.txt`): P1, P2 and P3 FAILED on their own
causes (P1 and P2 *"PermissionError: refused: a temporary in the record's folder"*; P3
*"has no attribute '_this_account'"*). T1 and T2 passed. After the fix:
`tests/test_cl1100_hermetic_lane.py`, `tests/test_cl1041_privileged_temp_entry.py` and
`tests/test_artifact_records.py`: 35 collected, 35 passed.

**Simulation leg (planted run):** tests/test_cl1100_hermetic_lane.py

## 9. Break-test

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none
  apply. There is no figure.
- A settled ruling it re-opens: none. CL-378's guard stands unchanged, and this makes code obey it.
- An existing module it duplicates: none. `capability_inventory --check "account name"` matched
  nothing, and the token read lives in the one test that needs it.

**Agreement:** the code, the record and the measurement agree. The lane refused exactly the
write that the docstring says does not happen. With the look in place the lane passes all nine
nodes, and the twins show neither the first publish nor the race guard moved.
**Disagreement:** the row's fifth test (cl853) is already green. That was CL-1064's fix, and this
build does not claim it.
