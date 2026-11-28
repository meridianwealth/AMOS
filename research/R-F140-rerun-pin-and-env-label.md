# R-F140 — re-runs on a frozen pin (CL-673), a false ENV label (CL-674), a stale submit pin (CL-675)

Session A10, worktree wt-A10, 2026-11-12. Handed by Hussain via amos-assistant, F140-CLOSE-COST (tier 1): *"yes
let's log but fix it asap as well so when closes run tonight they run healthy"*. Kept throughout: **a cause never
changes a verdict** (R-F91-7), and the one re-run cap (CL-611).

## Route and measurement (live close record, read 2026-11-12)

* **CL-674, the root.** `adaptive_apex/governance/red_cause.py` `locate_test_red` probes state n FIRST, and
  `find_turn` reads green there as *"ENV: green on a clean probe at the same commits"*. But state n is
  `state_at(before, events, n)`, the newest commit that SELECTS the test (`red_cause_probe.close_causes`: `mine = [e
  for e in code_ev if f in select_tests(...)]`). It is not the pinned head. A test that reads files by glob and not
  by import (`tests/test_git_env_census.py` scans `scripts/`) is never selected by the commit that breaks it, so the
  probe ran BEFORE the breakage and the "same commits" claim was false.
  - Evidence: F22 -67 (pin c1991be5) and F155 -69 (pin c1991be5) each record one probe, `73:green` and `75:green`,
    on `test_git_env_census`, a red real at their pin.
* **CL-673.** `tools/close_queue.py` `cleared_head` queues the re-run at the tip AS OF THE CHECK, and the re-run
  then waits in the two-slot queue.
  - Evidence: F133 -68 was queued 2026-11-11 21:09 at c1991be5 and was still RUNNING at c1991be5 on 2026-11-12.
    F155 -69 ran at c1991be5 and went red on A2's census red, fixed at 40717a76 hours before it ran.
  - The re-runs were made eligible by CL-674's false ENV labels.
* **CL-675.** `tools/close_queue.py` `submit` pins `HC.head_commit()`, the submitting TREE's HEAD. A worktree behind
  the working line pins old code. Evidence: F158 -74 was pinned at 447d72eb.

## Pre-registration (written before any code)

* **E1 (CL-674): the head state is always probed at the pinned commit.** When the window's last code state is not
  the pinned head, the head is appended as the final event. So `find_turn`'s first probe is the pinned head and the
  vault head, and ENV is said only when the node is green THERE. A red at the head is then located in the window;
  the appended head event refines over every first-parent commit (`refine_code_turn`, CL-609), including commits
  the selector does not map. *Plant:* a world where the breaking commit selects nothing reads ENV under the old
  window. *Twin:* the fixed window reads the breaking commit's label (PEER or OWN).
* **E2 (CL-673): a re-run runs at the tip as of its START.** When the runner starts a job that is a ruled re-run
  (`rerun_of`), and the working-line tip has moved since its pin, it appends one `repinned` row (old pin, new tip)
  and runs at the tip. Nothing else moves: the cap, eligibility and the verdict all stay as they are. *Plant:* a
  re-run started after a later commit runs at the queue-time pin. *Twin:* it runs at the tip, and the record shows
  the repin.
* **E3 (CL-675): submit pins the working-line tip.**
  - The working-line tip is the main tree's HEAD, through `live_root`.
  - When the submitting tree's HEAD is an ancestor of the tip, the close pins the TIP and says so.
  - When the tree holds commits the tip lacks, the submit is REFUSED, naming `tools/worktree.py sync`. Nothing is
    written.
  - An explicit `--at` is honoured as before.
  *Plant:* a worktree behind the tip pins its own HEAD. *Twin:* it pins the tip.
* **Kept:** labels never change a verdict, the re-run cap of one, eligibility (CL-611), and the gate-red path,
  which is not touched.

## Built, and what the build found

- **E1:** `red_cause_probe.ending_at_head`, called in `close_causes`.
- **E2:** `tools/close_queue.py` `repin_rerun` and `working_tip`, used by the runner's `start`.
- **E3:** `submit_pin` in `cmd_submit`.

**One regression, found by the closure set and fixed before the commit.** `start` first asked git for the tip on
EVERY job. `test_cl599_close_results.py` patches `Popen` on the shared `subprocess` module, and the extra git call
broke it. The tip is now asked only for a re-run, which is also the only job that needs it.

**Not built, stated.** `adaptive_apex/governance/close_queue.py`, which A2 holds for F98, does not fold the new
`repinned` row. So `status` and `report` still print a re-run's queue-time pin. The row is on the record, and the
run uses the repinned commit.

## Break-test before adopting (addendum 411's seven)

1. **Reused holdout, hindsight labels, small N, uncounted trials, cost:** not applicable; nothing is estimated.
2. **A settled ruling it re-opens:**
   - R-F91-7 (a cause never changes a verdict): untouched.
   - CL-611's re-run cap of one and its eligibility: untouched.
   - CL-608's runner takeover onto committed code: untouched.
3. **A module it duplicates:** none. E1 reuses `refine_code_turn` (CL-609), and the head commit is `code_ev`'s own
   last event.
4. **Cost of E1:** one more probe per red, and a bisection over first-parent commits only when the head is red and
   nothing selected it. That is the case the false ENV hid.
5. **Risk of E2:** the tip can carry a new, unrelated red, and the re-run is still spent. Accepted: it reads the code
   as it is when it runs, which is what was asked.
6. **Risk of E3:** a tree with unlanded commits is refused, not silently pinned behind. The refusal names the
   sync. An explicit `--at` still stands.

## Suite

Closure set (test-select-4, 10 files):
- before, run on HEAD's bytes of the two code files: 309 collected, 309 passed;
- after: 328 collected, 328 passed.

The +19 are `tests/test_cl673_rerun_pin_and_env.py`'s plants, twins and cases.

**Agreement:** the code, the record and the request agree that a probe's "same commits" must mean the pinned
commit, and that a re-run must read code from the moment it runs. They disagreed in one place, and the closure set
settled it: the start path had to stay free of git for first closes.

## CL-677 — the close does not run the tests that scan a new file's folder (pre-registered before the code)

**Route.** `adaptive_apex/governance/test_select.py` selects a test when its import closure, or a file name
written in its strings, meets a changed file. A census reads a folder BY GLOB, so a new `scripts/mc_*.py` meets no
closure, and the close that adds it never runs the census.
- A2's `mc_f22_sixth_fold.py` turned `test_git_env_census` red for every later close.
- **Measured live today:** the same census is red on the working line from A1's new `scripts/mc_cl616_robust_szz.py:73`
  (SCRATCH_UNSCRUBBED), reported to amos-assistant.

**Measured candidate rules (wt-A10, 2026-11-12, a read-only prototype over the live tree):**
- **any module in the closure that globs:** 92 files hold a resolvable scan. `git_env` and `citation_check` are
  imported for other reasons, so this selects most of the suite. Rejected.
- **one hop (the test or a module it imports directly):** 96 tests for a new `scripts/mc_*.py`. Rejected for the
  same reason.
- **FUNCTION-level:** a test's own code scans, or the test USES BY NAME a function of a module it imports
  directly, and that function scans, itself or through a same-module call. This gives 28 test files for a new
  `scripts/mc_*.py` (448 tests, about 165 s at `-n 12`), 34 for a new `adaptive_apex/` module and 16 for a new
  `tools/` file. It includes `test_git_env_census`: `census` calls `tracked_sources`, whose fallback is
  `rglob("*.py")` over `CENSUS_ROOTS`, resolved through the module constant.

### Pre-registration E4

* A scan is a `.glob(PAT)` or `.rglob(PAT)` call with a literal pattern. Its folders are the repository's top-level
  folders named by any string in the same statement, or by a module-level constant that statement reads. A
  function scans if it holds a scan or calls, by bare name, a same-module function that does.
* A changed path under a scanned folder whose name matches the pattern selects the scanning test. `glob` matches one
  level, `rglob` any depth.
* The close adds these tests to the closure's selection (`handoff_check.select_tests`, the `closure=True` branch
  only). `SCANNER_RULE` reverts the addition in one word. The selector and its VERSION are untouched, so no gate
  record is invalidated.
* An error reading the scanners prints one line, and the closure's selection stands.
* *Plant:* in a scratch repository, a census module scanning `scripts/` and a test calling it; a NEW
  `scripts/mc_x.py` selects nothing by the closure. *Twin:* the shipped rule selects the test.
* *Also asserted:*
  - a test importing the module without using the scanning function is NOT selected (the cost bound);
  - a test that scans in its own code is selected;
  - a file outside the scanned folder, or not matching the pattern, selects nothing.
* *On the real tree:* a new `scripts/mc_*.py` selects `tests/test_git_env_census.py`.

## CL-678 — a fault row's class lands before its vault row (pre-registered at 14:57Z, before the code)

**Route.** `tests/test_health_benchmark.py` `test_every_logged_fault_has_a_class_and_no_class_is_invented` reads the
vault's rows AT THE RATCHET PIN for "every row has a class". It reads the pin's rows and the vault it is given for
"no class is invented". The vault and the code are two repositories, so the door's two halves can never land in one
commit.
- If the VAULT row lands first, the row is not at the pin and owes no class yet: green.
- If the CODE class lands first, a close reading the committed vault sees a class for a row not in the log: red.
  F155 -49 read exactly that (A3's CL-663 slip).

**So the order is the whole defect, and it is decidable at the commit:** a code commit that adds a `FAULT_CLASS`
key whose vault row is not COMMITTED in the vault is the only red-making act.

### Pre-registration E5

* `tools/safe_commit.py`, on an estate (code) commit only, adds the refusals of
  `adaptive_apex/governance/fault_order.py` `class_order_reasons`.
* For every key `"CL-n"` that the commit's `adaptive_apex/health/benchmark.py` adds to `FAULT_CLASS` against HEAD's,
  the vault's HEAD must hold the row `| **CL-n** |`. Otherwise the commit is REFUSED, naming the rows and the act:
  commit the vault row first.
* A vault that cannot be read refuses nothing, and says so in one line (fail open). This is a commit-time order
  check, and the census stays the backstop.
* *Plant:* a class added for a row the vault has not committed passes the route today. *Twin:* refused, and passed
  once the vault row is committed.
* *Also asserted:* a commit not touching `benchmark.py` is never refused; a class removed or unchanged is never
  refused; a vault commit (`--repo`) is never refused by this.
