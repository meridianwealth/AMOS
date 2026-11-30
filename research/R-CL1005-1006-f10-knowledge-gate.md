# R-CL1005 / R-CL1006 — the F10 knowledge-and-bounds gate: a worktree crash, and a calibration that moved

Session A3, worktree wt-A3, 2026-11-30. Both rows joined F10-LOOP-COST-INPUT (A3's hand) after the CL-913 hand-off.
They were logged by A6 from the F74 / CL-958 census (`research/R-CL958-promotion-reds-owners.md`).

**Four-step: step 1 of 4**

## 1. Route (R4), both rows, in order

The defect claims, as logged in vault `05-build/open-items.md`:
- CL-1005: *"`inv_calibration`, where `got = (d.case, ...)` reads `d` BEFORE the `d is not None` guard on the next
  line"*. In the release export it says: *"the gate's verdict is a crash, not a verdict on cost knowledge"*.
- CL-1006: *"ATEYY.US derives THIN_ROLL 47.36 bps where the registry and the rule's docstring say 56.00"*.

1. **Our cached data.** The four 15-minute series I5 reads (`data/cache/{AMD,CHRW,AIQUY,ATEYY}_US_15m.csv`) are
   DECLARED live state for this gate in `scripts/gate_state_manifest.json` (CL-424, RULED, addendum 951). The
   release lane copies them in: the promotion log `data/governance/promotion_runs/2026-11-30.log` line 9 reads
   *"declared gate state carried: 14; absent from live: none"*, and line 318 reads *"gate
   scripts/mc_f10_cost_knowledge_and_bounds.py: RED rc 1 in 51.7 s"*. The twin the gates run in is built by the
   same `_hermetic_release(..., with_artifacts=True)` (`tools/release.py` `_twin_identity`), which calls
   `_copy_declared`.
2. **The failing thing's docstring:** `inv_calibration` (CL-224) reproduces the v1 and v2 registered figures.
3. **Provenance and scope.** The v1 figures (ATEYY 56.00, AIQUY FLOOR_OR_CONSTANT) were derived on 2026-09-22 from
   the cache as it stood then. Those bytes are not in git: no commit on any ref touches `data/cache/*_US_15m.csv`,
   the evidence snapshot branch `evidence/live-stores` holds no `_15m.csv`, and no fingerprint record names them.
   **The bytes under the v1 registered figure cannot be read today.**
4. **Who consumes the value.** Creation charges ATEYY's registered schedule (`execution/cost_registry.py`). The
   release lane reads this gate RED.
5. **The store that records what happened.** `data/governance/gate_verdicts.jsonl` has release_gate RED for this gate
   on 2026-11-28 (41.0 s), -29 (41.4 s) and -30 (51.7 s). A6 reports the last GREEN as 2026-11-13 (a close at
   2e8dc1cf). A6 also ran the code with `REPO` and the working directory set to the live tree: *"RED: 9 of 10
   invariants hold"*, with I5 the one failing.
6. **The ledger.** Neither row has a disposition, and no ruling exists to re-ask.

**What the routing finds.**
- **(a) A contradiction between two owners, which is a finding (R4 clause a).** CL-1005's evidence cell says the
  release lane's verdict is the crash. The promotion log says the declared files were carried and nothing was
  absent, and A6's own live-tree run is RED on I5 only. So the release RED is CL-1006's calibration miss, not
  CL-1005's crash. CL-1005's crash is real only where the files are missing: a worktree, or any copy that does not
  carry them. Its claim about the release lane does not hold. CL-1006 is what turns the release lane RED.
- **(b) CL-1005's code defect stands as written.** `inv_calibration` reads `d.case` before `d is not None`. A
  missing series turns an invariant into an AttributeError, and the guard on the next line never runs.
- **(c) CL-1006's question is not engineering's to close.** The registered v1 figure stands on bytes that cannot
  be read today. On today's bytes, for the same closed window [2025-09-22, 2026-09-22), the rule derives ATEYY
  47.36 and AIQUY 15.38 (A6, both before and after the only nearby code change). Every way to make I5 green moves
  a number or a check: re-deriving and restating the registered figure is a cost number in a decision path; moving
  the gate's expected value is a check change (R3, which forbids it in the act of a build). So step 6 of the drill
  classifies CL-1006 as **STOP, parked for the sitting**, with a four-step ask.

## 2. What is buildable now, and what is not

- **CL-1005 (eng):** compute `got` after the None guard. Where a series is missing, report the invariant as
  UNMEASURED with the file named, never as an AttributeError and never as GREEN. That is the same shape as
  CL-913. It does not touch I5's criterion, and it does not make the release lane GREEN: the release lane carries
  the files, and its RED is CL-1006.
- **CL-1006 (parked):** the four-step ask. A first sketch of the options, to be broken one at a time in steps 1-3:
  (A) restate ATEYY and AIQUY v1 as known now, by bitemporal correction, from today's bytes;
  (B) keep v1 as registered, and move I5 to assert reproduction only where the bytes a figure stood on are
  pinned and readable, reading UNMEASURED otherwise (a check change on its own route, 46.3 or 51);
  (C) pin today's bytes for the four names (a fingerprint or a snapshot) so the next vendor revision is caught
  against a recorded state, together with A or B.
  The money question (is 56.00 or 47.36 the better charge for ATEYY) is Hussain's.

RULINGS: none yet. CL-1006 will carry one ask, R-CL1006-1, after its four steps.
