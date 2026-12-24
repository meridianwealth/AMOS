## Addendum 2050 — F118 / CL-1149 and CL-1100 BUILT at 1a093b1c: the loop no-op gate GREEN on two seeds with every plant caught, and the hermetic lane passes its four record-and-account tests; CL-1186 recorded as moved to F352 (2026-12-24)

**Context.** Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING, after a clear. R-CL1218-1..7 and R-CL1468-3
are still with Hussain. Neither is built provisionally, because both are kept-kind:
- retiring a gate that stands on a ruled pre-registration is *"Hussain's per gate"* by CL-1218's own row, and
  `gate_retirement.refusals` refuses any entry he has not ruled;
- J5's bar is a §46.3 matter.

So the rest of the cluster is built instead. `assignments.py move` recorded CL-1186's move from F118 to
F352-RELEASE-GATE-KEPT-KINDS, where amos-assistant parked it on 2026-12-21 under addendum 1798. `handoff_check` had
named the move as missing.

**CL-1149. THE GAP (R3).** `scripts/mc_loop_stage_noop.py` read RED on every recorded run, for two causes, neither
of them a stage difference.
- (1) `_stable` named a callable by `__qualname__` and rendered anything else as `str(o)`. A `functools.partial`
  (the sweep's `_fold_select`) has no `__qualname__`, so the HEAD-vs-tree baseline DIFFERED on identical code, at
  call 29, by a memory address alone.
- (2) `drive()` re-pointed the loop module's paths into the world, but not two library readers that resolve their
  stores from their own tree: `hold_selection._HOME` (the dated universe snapshots) and `aux_feeds.resolve` (each
  aux feed's live `data/aux` copy). Since the stores left git, each such read is an untracked estate read, so I5
  read BROKEN.

**BUILT.**
- A partial is named by its function and bound arguments, each by the same rule.
- Any address in any rendering is masked (`_ADDRESS`).
- Both library homes are re-pointed into the world for the drive and handed back after it. A feed the world holds
  no live copy of falls to its TRACKED original, the versioned input I5 names.

**What the mechanism does that the check does not require:** a changed binding still differs (twin); every
address-only rendering is stable, not only `_fold_select`'s; and a third self-rooted reader is still named by I5,
not silenced.

**CL-1100. THE GAP (R3).** In the sealed suite's hermetic lane, four tests failed for reasons that are not their
code.
- (1) `gate_report._publish` made its temporary beside an EXISTING record before the link refused it. That
  contradicts `write_record`'s own *"it exists with the same text ... nothing is written"*. The lane's store guard
  refused the write (*"LiveStoreWrite ... artifacts\.mc_size_verdict_rcl467.json.32736-0.partial"*), so every test
  running a gate whose record exists saw the gate die with no output. That is cl467, and cl474's size-verdict
  reader.
- (2) `tests/test_cl1041_privileged_temp_entry.py` read the account with `getpass.getuser()`, which on Windows
  reads only the environment. The lane's allow-list sets no USERNAME.

**BUILT.**
- `_publish` looks first, and the link still guards the race the look cannot see.
- The two cl1041 tests read the account from the process token (`GetUserNameW`), the account the ACL and the owner
  query act on.

**What the mechanism does that the check does not require:** no re-run of ANY gate writes a `.partial` beside its
record, in or out of the lane, including the path that sends a differing run to scratch.

The row's fifth test (cl853, `queue_ab_readout.py`) already passes in the newest promotion. That was CL-1064's fix,
not claimed here.

**PROOF.**
- `tests/test_cl1149_noop_gate_homes.py`, 5 collected. On 31d034ffb, 3 plants FAILED on their own causes and 2
  twins passed (`research/cl1149/plants_on_head.txt`). 5 of 5 after, and 19 of 19 with
  `tests/test_cl894_noop_gate_data_layer.py`.
- `tests/test_cl1100_hermetic_lane.py`, 5 collected. On 31d034ffb, 3 plants FAILED and 2 twins passed
  (`research/cl1100/plants_on_head.txt`). After: 35 collected, 35 passed, with the cl1041 file and
  `tests/test_artifact_records.py`.
- `tests/test_cl1041_privileged_temp_entry.py` was edited by function identity: 7 collected before and after.
- The shipped path, CL-1149. Untracked copies of the live stores were planted in wt-A4 and removed after:
  - HEAD's gate: RED, I5 BROKEN on 7 reads, baseline DIFFERS;
  - the fix: GREEN, I5 HOLDS, IDENTICAL on 196 calls and 66 ledgers;
  - fresh seed 1157113656 with `--all-plants`: GREEN, and 6 of 6 plants RAN and were caught, the live-read plant
    among them (`research/cl1149/gate_*.txt`).
- The shipped path, CL-1100: in a hermetic export, under `sealed_suite.environment` and `guard_source`, the four
  failing nodes plus cl1041 whole read 9 passed with USERNAME absent (`research/cl1100/lane_after_fix.txt`; HEAD's
  failures in `research/cl1100/hermetic_env_repro.txt`).
- Focused: 342 collected, 342 passed (`research/cl1100/focused.txt`).
- `scripts/fix_loop.py diagnose` refuses CL-1149 as not a live queue row, the same as CL-1093 and CL-1148. The
  plants and twins are the proof.
- fix_blast `--commit 1a093b1c`: RUNNING when this addendum landed. Its result follows as a dated line under this
  addendum.
- Notes: `research/R-CL1149-noop-gate-homes-and-partial.md` and
  `research/R-CL1100-hermetic-lane-record-and-account.md` (route, differential, gap, classification, pre-mortem,
  graded sources, reconciliation, measured, simulation leg (planted run), break-test, agreement).

**Classification.** Engineering, both. No money, venue order, universe or compliance. No §51/§46.3 amendment: I5's
rule, the IDENTICAL criterion, and cl467's and cl474's assertions are unchanged. No new number.

**LIMITS.**
- CL-1149's I5 condition was reproduced with three snapshots, not the live tree's hundred. They are the same
  reader.
- CL-1100 was proven in a hermetic export of 94c036f1 with the fixed files copied in, not in a full sealed run.
  The nightly promotion's lane is the full proof.

RULINGS: none yet. None raised by these builds. R-CL1218-1..7 and R-CL1468-3 are pending with Hussain, as sent.

FILES. `scripts/mc_loop_stage_noop.py`; `adaptive_apex/governance/gate_report.py`;
`tests/test_cl1041_privileged_temp_entry.py`; `tests/test_cl1149_noop_gate_homes.py`; `tests/test_cl1100_hermetic_lane.py`;
`research/R-CL1149-noop-gate-homes-and-partial.md`; `research/R-CL1100-hermetic-lane-record-and-account.md`;
`research/cl1149/`; `research/cl1100/`; `MILESTONE_LEDGER.md` (this addendum).
