# R-CL723 — a store retired on purpose, told to the liveness check (F34-LIVENESS-SCOPE, CL-723)

Session A5, worktree wt-A5, 2026-11-16. Handed by the dispatcher at A5's F11 close submit
(batch B-3b, Hussain "yes"). The row was logged by A2 at the end of CL-719
(`research/R-CL719-regime-lag-door.md`, "Built", "A consequence, stated"). Row class `eng`,
no ruling asked.

## 1. Route (R4)

**The claim:** `HC.store_liveness` cannot be told a store's writer was stopped on purpose, so
a store a ruling retires reads as stalled for ever. FILE and QUOTE:
`adaptive_apex/health/store_liveness.py` (as at 051f5e7e) — every store is judged by
`alive.observe(stage, age, ...)` then `if age > deadline: late.append(...)`, and the only
exclusions are `if stage in wired: continue` and `census_excludes` (folders and fixture files).

1. Our own cached data: `data/health/harness_ledger.jsonl` (live, read-only). Every
   `HC.store_liveness` receipt from **2026-10-14 to 2026-11-12** names
   `data/health/append_only_snapshots.json` as stopped (29.0 d late against a 1.0 d limit on
   11-10, 31.0 d on 11-12). The question is in SHADOW (`detector_changes.py`, I33), so the AMBER
   was reported as "would read AMBER", never raised.
2. The docstring: "One receipt names every store whose age is past its own limit." No word on
   a store meant to stop.
3. Provenance and scope: the deadline is learned per store (`AliveBaselines`,
   `PROVISIONAL_FLOOR = 6` rewrites); its scope is "while the writer runs" — nothing records
   when that stopped being true.
4. Who consumes: the nightly (`scripts/run_health_checker.py` 6e) and, once adopted, the
   detector gate; a standing AMBER makes the receipt read the same on the night a real store
   stops.
5. The store of what happened: `append_only_snapshots.json` in the tree is a one-time
   migration seed since F58 / CL-167 (commit 5e303035, 2026-10-12) moved
   `AppendOnlyMonitor`'s baseline to `<git common dir>/amos-live-stores/<tree>/append_only`
   (`health/checkers/architecture.py` `_out_of_tree_baseline`). CL-719 (9e5049c7) stopped
   `bg_regime_lag_live.json` and `bg_regime_dials.json` (`scripts/loop_background.py`
   `class_dial`, "RETIRED 2026-11-16 ... Nothing in the loop calls it").
6. The ledger: CL-719's build record names this consequence and logs it as this row.

Step 5 answered: the claim SURVIVES, and is wider than the row — the in-tree append-only
snapshot is the same defect, already producing a standing alarm for a month.

## 2. Check what exists (S3, S4)

- `capability_inventory.py --check store_liveness`: one module, this one.
- `--check retire`: 93 modules; the one that matters is `governance/live_stores.py`
  `retire` / `read_seen` / `note_seen`: a person's act marking a D/E store that is **gone** on
  purpose so `lost_stores` stops naming it. `--check retired_store`: none.
- Measured from the code: `note_seen` runs `d["retired"].pop(rel, None)` for **every D/E store
  on disk**, each night. A store retired from writing but kept on disk would be un-retired the
  same night. That register's meaning is "absent on purpose"; this row's is "present, no longer
  written". Reusing it would have changed what `lost` means.

## 3. Differential (two or more candidate gaps)

- **G1 — no retirement record in the liveness check** (the row). Evidence for: three stores,
  three commits that stop their writers on purpose and keep the file on purpose; the check has
  no input that could carry that.
- **G2 — the retiring commits should delete or move the store.** Then `lost_stores` would see
  it, and `live_stores.retire` already answers "gone on purpose". Evidence against: CL-719 keeps
  both files deliberately ("the record of what the door once read"; `loop_sandbox`'s seed is
  pinned to the dial measurement), and evidence stores are append-only by S6's spirit;
  deleting them to quiet a check is changing the system to suit the check (R3).
  *(Dated note, 2026-11-16, same session, after syncing onto 334496a8: the `loop_sandbox` seed
  pin quoted above was itself retired by A2's CL-724, f9f3313c. The dials file is still kept,
  as CL-719 said, "for the record it wrote"; the retirement row's reason says so.)*
- **G3 — the baseline should relearn**: a store silent long enough becomes "unmeasured".
  Evidence against: that turns every real permanent stall silent after a while — the exact
  fault I33 was built for (the benchmark's 35-day stale table).

Separating evidence: G2 and G3 both make a real stall and a ruled stop indistinguishable by
construction; only G1 keeps the distinction on the record. **G1.**

## 4. Gap (R3)

**Missing:** a record that a store's writer was stopped on purpose, with its basis, read by the
liveness check. **Today:** the store is judged on the cadence it learned while written and is
named stopped every night (already, for one store, for a month), with nothing to say the stop
was meant.

## 5. Classification

Health-checker logic, no money, no venue order, no universe or compliance change, no §51/§46.3
amendment, no append-only rewrite, no external send. No new number in a decision path: the
rule adds no threshold (a retirement takes force on the adoption DAY of a release carrying the
commit; a contradiction is a write on a LATER day). Health-checker upgrades need no ruling
(Hussain, 2026-10-05). Within the delegation interval.

## 6. Pre-mortem — "this fix failed in a month: why?"

1. A retirement silenced a store that was in fact still meant to be written (a wrong row).
   Answer: rows are in git with a commit and a basis that a test checks; and a retired store
   WRITTEN after its retirement took force is named AMBER — the record contradicts itself
   loudly.
2. The retirement was taken before the code reached the loops, so a real stall between
   commit and adoption went unseen. Answer: in force only from the first ADOPTED release
   whose commit contains the retiring one; before that it is "pending" and judged.
3. The checker runs where git or the release state cannot be read (a release folder has no
   `.git`). Answer: git is asked of `live_root()`; any failure returns None = pending = judged.
   Never fails quiet toward silence.
4. Future retirements forgotten. Not prevented: the AMBER is the prompt, and the row's fix is
   one dict entry. Stated as a limit.
5. A rollback to a release before the retiring commit restarts the old writer. Then writes
   resume after the in-force day → named "still written". Correct: the record no longer
   matches the running code, and a person should see it.

## 7. Research (graded)

Sources from memory of their published text; not re-retrieved this session (marked).

| Source | Grade | Finding | Bears on |
|---|---|---|---|
| Cvach, M. (2012), "Monitor alarm fatigue: an integrative review", *Biomedical Instrumentation & Technology* 46(4):268-277 (not re-retrieved) | A | 72-99% of clinical alarms are false or non-actionable across the reviewed studies; staff desensitise and miss true alarms | a standing non-actionable AMBER degrades the receipt |
| Sendelbach, S. & Funk, M. (2013), "Alarm fatigue: a patient safety concern", *AACN Advanced Critical Care* 24(4):378-386 (not re-retrieved) | A | same pattern replicated; recommends individualising and removing non-actionable alarms | the fix should remove the false alarm, not dull the check |
| **Argues the other way:** The Joint Commission, Sentinel Event Alert 50 (2013), "Medical device alarm safety in hospitals" (not re-retrieved) | B — an accreditor; it sells accreditation and its standards | reported alarm-related deaths where alarms had been silenced, turned off or set inappropriately; suppression outliving its reason is itself the hazard | a retirement must be scoped, attributed, and must not outlive its reason |
| Beyer, B. et al. (2016), *Site Reliability Engineering*, ch. 6 "Monitoring Distributed Systems" (not re-retrieved) | B — Google, selling cloud operations | every alert must be actionable; rules that fire without action should be removed | as above |
| Prometheus Alertmanager documentation, "Silences" (not re-retrieved) | B — open-source project whose maintainers' firms sell hosted monitoring | a silence carries its author, a comment and an END time | attribution and a bound on a suppression |

**The pattern:** remove the non-actionable alarm (A), but a suppression must carry who and
why, and must be bounded so it cannot outlive its reason (B, both directions). **Where we
differ, and why:** an end TIME would re-raise the same false alarm on a schedule (the A
finding again). The bound here is a CONTRADICTION instead: the retirement holds only while
the disk agrees the writer stopped, and only once the stopping code is live.

## 8. Reconciliation

- **Code** (what runs): no retirement in liveness; a "retired" register in `live_stores` for
  a different meaning (gone), un-retired nightly for any store on disk.
- **Vault** (what was ruled): CL-719 option (A) stops the writer and keeps the file; CL-167
  moved the append-only baseline out of the tree and kept the seed.
- **Research**: remove the non-actionable alarm, attribute and bound the suppression.
- **Disagreement and why:** code and vault disagree because each retiring build changed its
  writer and nothing told the census — an **unbuilt intent** (A2 named it; CL-167's build did
  not). Research and our design differ on the bound's form (time vs contradiction) for the
  reason in section 7.

## 9. Own measurement (derived from data: the live tree, read-only)

`store_liveness_receipt(..., root=<live>, read_only=True)` at 2026-11-16 ~15:50Z, from this
tree's code; `alive_*` state hashes identical before and after.

- `in_force_from("5e303035")` = **2026-10-19** (the first adopted release, 556c49d7, carries
  it); `in_force_from("9e5049c7")` = **None** — the current release is r20261111-b88fad4 and
  does not carry CL-719, which is why `bg_regime_lag_live.json` was still written at 12:53Z
  today.
- BEFORE (no record): AMBER, 40 stores late. AFTER (shipped record): AMBER, 39 late;
  `inputs_note` "1 retired on record, not judged; 2 retired on record but not yet in force".
  The one removed is `append_only_snapshots.json`.
- `bg_regime_lag_live.json`: 39 rewrites, learned limit 2.13 d — it would have been named
  about two days after adoption. `bg_regime_dials.json`: no samples (written once per class,
  last 2026-10-03), never judged.
- **The 39 others are not this row.** `alive_baselines.json` itself is 3.5 d old: the
  nightly has not completed since 2026-11-12 (task "AMOS Health Checker Nightly", last run
  2026-11-16 02:30, Last Result 1). Already on the register as **CL-726**, routed by
  amos-assistant; not re-logged.

## 10. Simulation leg

No figure, threshold or bound moves; the policy change is deterministic (a dict lookup, a
date comparison). The scenarios the research covers are planted through the production
function instead of sampled: retired-in-force (quiet, counted), not retired (named — the
twin), pending (judged, named), written after force (named AMBER), written on the force day
(not a contradiction), unreadable release record (pending). No `mc_` script: nothing to
sample.

## 11. Break test (the seven)

- reused holdout / hindsight labels / small N per cell / uncounted trials: not applicable —
  no estimation, no trial.
- cost differences: none.
- a settled ruling it re-opens: none — it implements CL-719's stated consequence; CL-167's
  out-of-tree move is cited, not changed.
- an existing module it duplicates: `live_stores.retire`. Not duplicated: different meaning
  (gone vs not written), and `note_seen` would un-retire a present store nightly (section 2).
  Extending it would change `lost`; a separate, git-tracked record is the honest form.
- Broke and fixed during the build: the first plant set built its record at import, so the
  whole file errored on HEAD and the twin could not run there; restructured so the twin
  passes no CL-723 argument and runs unchanged on HEAD.

## 12. Plants

`tests/test_cl723_store_retirement.py`, 10 tests. On HEAD 051f5e7e's module: 9 failed, 1
passed (the twin `test_the_same_store_not_retired_is_still_named_stalled`). On the fix: 10
passed. RED plant: `test_a_retired_store_in_force_is_not_named_stalled_and_is_counted`.

**Agreement:** code, vault and research agree the stop is real and meant and the alarm is
non-actionable; they DISAGREE on how a suppression is bounded (research: a time; here: a
contradiction with the disk plus the release record), for the reason in section 7, and the
disagreement is carried in the design rather than settled by ranking.

## 13. Limits, stated

- A future retiring build must add its row; nothing forces it. The AMBER is the prompt.
- Day resolution: a write by the old code on the adoption day is not a contradiction; a
  write on that day by a writer that never stopped is not seen until the next day's write.
- The in-tree `append_only_snapshots.json` is still a file the census walks; it is counted
  as retired rather than removed (removing it is CL-167's business, not this row's).

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Cvach, M. (2012), "Monitor alarm fatigue: an integrative review", *Biomedical Instrumentation & Technology* 46(4):268-277 (not re-retrieved) (line 110) |
| A | Sendelbach, S. & Funk, M. (2013), "Alarm fatigue: a patient safety concern", *AACN Advanced Critical Care* 24(4):378-386 (not re-retrieved) (line 111) |
