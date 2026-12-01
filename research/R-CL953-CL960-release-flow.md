# R-CL953-CL960 — a killed promotion attempt reads as "no attempt", and an unadopted release's inventory writes the live stores (F119 / CL-953, CL-960)

Session A14, worktree wt-A14, 2026-12-01. Both rows were handed by the dispatcher from batch
B-2026-11-30 (Hussain, 2026-11-30: "approved"). Neither needs a ruling: each row's own cells read
`eng`, `no`.

## 1. Route (R4)

**CL-953. The claim, with its file and quote.** `adaptive_apex/governance/promotion.py`
`attempt_lock.__enter__`, in its stale branch: `os.remove(str(self.p))  # stale: its pid is dead`,
and nothing else. `adaptive_apex/health/release_promotion.py` `audit` reads THE DAY from the chain
only: `attempts = [r for r in rows if r.get("kind") in (P.PROMOTE, P.FAIL, P.REFUSED)]`, then
`day = (f"RED DAY: no promotion attempt in the {ATTEMPT_WINDOW_DAYS} run days ...`.

- Step 1, our own data: the chain `data/governance/promotion_acts.jsonl` (live tree) has rows for
  2026-11-18 (seq 14) and 2026-11-21 (seq 15). It has none for 11-19 or 11-20. Both nights have a
  log in `data/governance/promotion_runs/`. `2026-11-19.log` was last written at 10:11, and its
  last line is a GREEN gate: *"gate scripts/mc_f91_session_accountability.py: GREEN rc 0 in
  1103.3 s"*. `2026-11-20.log` was last written at 04:14.
- Step 2, the docstring: the marker is *"A control file, like a daemon's pid file ... a file whose
  pid is dead is STALE and is replaced, never trusted."* Replacing a stale marker was designed in.
  Recording what the staleness means was not.
- Step 5, the store: `attempt_lock.__exit__` removes the marker on every ending a process sees
  (a pass, a failure, an exception). So a marker that outlives its pid was left by an ending the
  process never saw: a kill or a restart. The marker IS the evidence of a lost attempt. The lock
  deletes it, and the receipt never reads it.
- **Answered at step 5 by clause (b):** the routing finds no owner that records the loss. The defect
  claim survives.

**CL-960. The claim, with its file and quote.** `tools/release.py` `_inventory`, at HEAD 2b448ebc:
`rel = _resolve(a.release)`, `live = Path(st["live_root"])`, then
`PI.run_loop_inventory(n, argv[0], one, release_root=str(rel), live_root=str(live), ...)`.
Nothing reads the release state. `cmd_build` passes a freshly built release straight in:
`cmd_inventory(argparse.Namespace(release=str(dest), hermetic=None, ...))`.

- Step 2, the docstring: `inventory` is *"each loop started from the release under the audit
  hook"*. It says nothing about which releases may reach the live root.
- Step 3, the provenance and its scope: ARCH-06 §28.A(iii) and F109 say only the adopted current
  release runs against the live stores. The tool's default path does not ask.
- Step 5, the store: the live `data/loop_state/bg_events.jsonl` has 1 row naming r20261119-784e31a,
  and `data/tester/probe_runs.jsonl` has 1. That release was never adopted (`releases.json`
  history, read on this tree).
- **Answered at step 3 by clause (a):** the architecture and the tool's default path contradict.

## 2. Check what exists (S3, S4)

- `tools/capability_inventory.py --check`:
  - "lost attempt", "stale marker" and "hermetic inventory": no module.
  - "attempt_lock": `governance/promotion.py` only, which is the seam extended here.
  - "adopted release": `health/store_liveness.py`, which is unrelated (snapshot freshness).
- The hermetic path already exists: `_hermetic_release(commit, on)`, F137 / CL-537. It makes an
  estate copy, exports the commit beside it, and is removed by `EC.collected()`. CL-960 routes to
  it and builds no second copier.
- `LR.release_state(live)["current"]` is the one owner of "adopted" (the adopt and rollback acts
  write it). It is read, not re-derived.

## 3. Differential (step 4)

**CL-953:**
- **(G1, chosen)** The loss is unrecorded: the evidence exists (the marker and the log) and is
  destroyed or ignored.
- (G2) The attempt is too long, about 8 hours, so it straddles restarts. That is true, and it is the
  cost CL-526 and CL-958 work on. Shortening it lowers the odds of a loss but does not make a loss
  visible.
- (G3) The nightly should re-start an attempt killed by a reboot. Separating evidence: each of the
  two losses was killed by a restart the attempt could not survive, and the next night's nightly
  did start an attempt (11-21). What was missing is the record and the reading, not the next
  attempt.

**CL-960:**
- **(G1, chosen)** The live root is reachable by any release.
- (G2) Only the CONDITION line hides `"hermetic": false`. That is true but secondary: surfacing the
  flag would still let unadopted code write live ledgers.
- (G3) The loops should refuse to write when they are not the current release. Separating evidence:
  that is a runtime guard in every loop, a much larger surface. The tool is the one door through
  which a non-current release is started against the live root by hand.

## 4. Gap (R3)

- **CL-953.** Missing: a record of an attempt killed before its verdict, and a reading of it. Today
  the lock deletes the marker silently. The chain shows nothing for the night. The receipt says
  *"no promotion attempt"*, a reading it cannot tell apart from a disabled nightly.
- **CL-960.** Missing: a refusal of the live root to any release that is not the adopted current
  one. Today the default `inventory` and `build --inventory` hand any release the live root, and its
  loops append to live ledgers.

## 5. Measured on our stores

Measured on this tree (2b448ebc), reading the live tree's stores:
- Promotion chain: 24 rows. Seq 11 to 24 are all `promotion_fail` by `nightly`. Seq 14 is
  2026-11-18 and seq 15 is 2026-11-21.
- Run logs: 15 dated logs, 2026-11-12 to 2026-11-30. Two have no chain row: 2026-11-19 and
  2026-11-20. Both were restarts, per the row's System events (1074, 10:30Z; MoUsoCoreWorker
  04:14:13Z).
- So 2 of 15 logged attempts were LOST. Each attempt is about 8 hours of the machine. No marker is
  on disk today: the 11-21 attempt replaced and deleted the 11-20 marker.
- Inventory records under `artifacts/release_inventory/` with `"hermetic": false`: 3 of them
  (r20261111-b88fad4, 11-11; r20261118-9af1181, 11-19 02:08; r20261119-784e31a, 11-20).
  - 784e31a was never adopted.
  - 9af1181 was adopted on 11-19, after a run at 02:08 the same day. The adoption time is not on
    the record, so it is UNMEASURED whether 9af1181 was current at the run.
  - The default form is used as a PRE-adoption check. That is why the build routes to hermetic
    rather than refusing outright.

## 6. Classification (step 6)

None of the delegation interval applies:
- no money, venue order, universe or compliance;
- no §51 or §46.3 amendment;
- no append-only rewrite (a new row KIND is appended to the chain, and nothing is rewritten);
- no external send;
- no new number in a decision path. The two-day window is CL-427's, unchanged.

Engineering. No ruling (each row: `eng`, `no`).

## 7. Pre-mortem (step 7)

*Assume this failed in a month. Why?*

- **(a) A reused pid reads a dead attempt as running** (LWN 794707). This is the same limit
  `running_attempt` already has, and it is not widened. After a reboot a reused pid is possible but
  rare. Named as a LIMIT, not built.
- **(b) The chain is broken when a loss is found.** `append_act` raises. The lock prints the
  failure to the attempt's log and proceeds. The receipt already reads the chain's posture as a
  finding, so the loss is not silent behind a broken chain.
- **(c) The LOST row is read as a verdict somewhere.** Every attempt reader filters PROMOTE, FAIL and
  REFUSED (`audit`, `attempts_on`, `read_line`, `last_promotion`). Pinned by
  `test_a_lost_row_is_never_counted_as_a_verdict`.
- **(d) CL-960: a pre-adoption inventory now costs an estate copy** (about 2 GB, minutes). That is
  accepted: it is the price the hermetic form already charges, and the only honest one.
- **(e) CL-960: the CURRENT release's inventory still writes live ledgers** beside the standing
  loops. That is authorised code (28.A(iii)). Named as a LIMIT.

## 8. Research (step 8)

Fetched 2026-12-01 by a research leg; the quotes are verbatim from the fetched pages.

| Grade | Source | Verbatim | Scope |
|---|---|---|---|
| B | anacron(8), man7.org (a spec; sells nothing) | "After the command exits, Anacron records the date (excludes the hour) in a special timestamp file for that job" | It records on completion, so a killed job re-runs. Catch-up exists, but there is no record of the loss. Our line already re-attempts the next night; this row adds the record. |
| B | systemd.timer(5), freedesktop.org (a spec; sells nothing) | "If true, the time when the service unit was last triggered is stored on disk." "Defaults to `false`." | It stores the START, so a killed run counts as run. An argument for keeping start evidence (our marker) and reading it against the outcome. |
| B | Kubernetes CronJob docs (a spec, CNCF; **argues the other way: skip, do not retry**) | "After missing the deadline, the CronJob skips that instance of the Job"; "Kubernetes treats them as failed Jobs." | Even the skip-not-retry design RECORDS the miss as a failure. So we skip the dead attempt (the next night runs HEAD) and record it. |
| C | Corbet, LWN 794707 (sells subscriptions) | "PIDs are reused" | The pid-liveness limit, LIMIT (a). |
| A | Burrows, Chubby, OSDI 2006, peer-reviewed, replication per our R-CL643 (**argues the other way: leases, not pid liveness**) | a lease is "an interval of time extending into the future during which the master guarantees not to terminate the session unilaterally" | A lease would remove the pid-reuse limit. Not adopted: one machine, one account, and the marker already exists. Recorded as the route if LIMIT (a) ever bites. |
| standard, ungraded | NIST SP 800-53 r5 CM-4(1) (csf.tools mirror) | "Analyze changes to the system in a separate test environment before implementation in an operational environment," | A candidate is analysed in a separate environment (the estate copy), never the operational one. |
| standard, ungraded | CISA, Secure by Design and Default | "A secure configuration should be the default baseline." | The safe form becomes the default. No unsafe override is added. |
| B | Google SRE book, Release Engineering (Google sells cloud services) | "We want to guarantee that the tests pass in the context of what's actually being released." | Run the candidate's OWN commit. The hermetic route uses the stamp's commit. |
| B | Honeycomb, "Testing in production" (sells observability; **argues the other way**) | "every deploy is a test. In production." with "Making rollbacks wicked fast and reliable." | Its conditions assume rollback. Rows appended to an append-only live ledger cannot be rolled back, so the counter-view's own condition fails here. |

Not quoted: ARIES (Mohan et al. 1992) and Gray & Reuter were not retrievable in this run. They are
not leaned on.

**Decided on** the A row (Chubby) for the limit and its route, and on the CM-4(1) standard plus the
B specs for the shape: keep start evidence, read it against the outcome, record a miss even when the
next run does not retry it, and test candidates off the operational store. Nothing is decided on C.

## 9. Reconciliation (step 9)

- **Code** (what runs): the stale marker is replaced silently; the inventory hands any release the
  live root.
- **Vault** (what was ruled): §28.E asks for an attempt a day with its verdict on the chain.
  §28.A(iii) and F109 let only the adopted release run against the live stores.
- **Research:** record a missed run, and test a candidate off the operational store.

**Why they disagree:**
- CL-953 is **an unbuilt intent**. CL-427 built the marker to stop two attempts overlapping, not as
  evidence.
- CL-960 is **an unbuilt intent**. The non-hermetic inventory predates adoption (CL-244, 2026-10-17)
  and was never re-scoped once releases became adopted or not.

## 10. Simulation leg (step 13)

Not applicable: no figure, threshold or policy moves. The two-day window (CL-427) and the hermetic
copier (CL-537) are unchanged.

The input space is enumerable:
- a marker that is absent, alive or dead;
- a LOST row inside or outside the window;
- a newest verdict that is present and recent, present and stale, or absent;
- a release that is current or not current, and its stamp with or without a commit.

Each case is a planted test.

**Simulation leg (planted run):** tests/test_cl953_lost_promotion_attempt.py

**Simulation leg (planted run):** tests/test_cl960_inventory_live_root.py

## 11. Contract (step 11)

- **Goes quiet:**
  - (CL-953) no night whose attempt was killed reads *"no promotion attempt"*. It reads LOST with
    the commit, the pid and the log's last line. Due at the first lost attempt after the build.
  - (CL-960) no new live `bg_events.jsonl` or `probe_runs.jsonl` row carries a release id other
    than the current one from an inventory. Due from the build.
- **Must not move:**
  - THE DAY's verdict kinds;
  - a GREEN or NOTHING TO PROMOTE day;
  - `test_release_promotion.py`'s pure no-attempt reading;
  - the current release's inventory against the live root;
  - `--hermetic COMMIT`.

  Neither row is in `scripts/fix_loop.py`, so the contract is recorded here.

## 12. Build (step 17)

`adaptive_apex/governance/promotion.py`:
- `LOST = "promotion_lost"`;
- `lost_attempt(live)`, read-only: the marker whose pid is dead, with the log's last write and
  last line;
- `record_lost(live, doc, on=, found_by=)`: one LOST row on the chain;
- `attempt_lock`'s stale branch records the loss BEFORE it removes the marker.

`adaptive_apex/health/release_promotion.py` `audit`: LOST rows in the window, and a dead marker
still on disk, are named.
- With no verdict in the window, the day reads *"no promotion VERDICT ... N attempt(s) LOST"*.
- With a recent verdict, the loss is a note.
- With no verdict ever, the day is RED with the loss.
- `reading_for` no longer reads SKIPPED while a dead marker exists.

`tools/release.py` `_inventory`:
- a release that is not `releases.json`'s current one runs HERMETIC on its own stamped commit,
  said out loud, and a stamp with no commit is refused;
- the record carries `adopted` and `asked_for`;
- the CONDITION line names where the loops ran.

`build --inventory` takes the same path.

What the mechanism does that the checks do not require:
- the LOST row carries the evidence: the log's last line and its time;
- the unreaped marker is read the SAME night, because the receipt is read before the next attempt
  starts;
- the candidate's inventory still RUNS, so the pre-adoption check people use survives.

## 13. Proof (step 18)

- Plants first, on HEAD 2b448ebc: `tests/test_cl953_lost_promotion_attempt.py` 6 failed, 2 passed
  (the twins); `tests/test_cl960_inventory_live_root.py` 4 failed, 1 passed (the twin). Each
  failure was for the named reason ("a killed attempt read as no attempt", "the stale marker was
  deleted and nothing recorded", "an UNADOPTED release's loop ... was handed the LIVE root").
- After the build: 8/8 and 5/5. The focused set and its counts are in the addendum.

## 14. Break-test (step 14)

- **Reused holdout, hindsight labels, small N, uncounted trials:** nothing is fitted; not
  applicable.
- **Cost differences:** a pre-adoption inventory now builds an estate copy. That is stated above
  and accepted.
- **A settled ruling it re-opens:** none. CL-427's window, CL-537's copier and 28.A(iii) are kept.
  Adoption authority (F109) is untouched.
- **An existing module it duplicates:** none. It reuses `_hermetic_release`, `append_act`,
  `_pid_alive` and `release_state`.

**Agreement:** code, vault and research agree that a killed attempt is evidence to record and read,
and that a candidate is tested off the operational store by default. The code disagreed only by
unbuilt intent. One leg dissents in part: Chubby's leases would close the pid-reuse limit that this
build carries as a LIMIT.
