# R-CL1203 — the weekly evidence snapshot is due from the newest WHOLE take

Session A4, worktree wt-A4, F58-TRACKED-LIVE-STORES / CL-1203, 2026-12-11.
Built on 52c98704. Research, build and proof in one note.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/evidence_snapshot.py`
`weekly_due` (lines 364-373 at 52c98704) reads `last = manifest_meta(repo, tip).get("taken_on")`
for the newest snapshot of ANY reason, and `scripts/run_health_checker.py` (lines 243-264)
takes the weekly only `elif _ES.weekly_due(".", run_on)`.

- Step 1, our own data: the live branch `evidence/live-stores` (section 4) confirms
  the effect: 0 weekly takes ever.
- Step 2, the docstring: *"True when no snapshot exists or the newest was taken
  WEEKLY_DAYS or more before `run_on`"*. The function does what it says. The defect
  is that what it says is not the ruled duty.
- Step 3, the provenance and its scope: addendum 665 (CL-167): history kept *"weekly
  and at each addendum"*. Two halves, and the weekly half is the one covering stores no
  addendum cites. A due-test that any addendum take resets merges the halves into one.
- Step 4, the consumer: the nightly's ARCH.evidence_snapshot receipt is the only caller.
- Step 5, the store of what happened: `data/health/harness_ledger.jsonl` has 55
  ARCH.evidence_snapshot receipts, all GREEN `not due: newest snapshot ...`.

**Answered at step 3.** The defect claim survives: the code satisfies its own docstring
and not the ruling.

## 2. Check what exists

- `tools/capability_inventory.py --check` was not needed beyond the module itself.
  The mechanism lives in `evidence_snapshot.py` (`take`, `weekly_due`). Nothing else
  dates a whole take. `grep weekly_due` finds one caller (the nightly) and one test
  (`tests/test_f58_live_stores.py::test_the_weekly_cadence_is_due_from_the_callers_date`).
- `tools/evidence_snapshot.py take` passes `paths=None` when no `--path` is given, and
  the stager's refusal text (`ledger_stage.py` line 747) tells the author to run
  `take --addendum N` with no path. **So whole takes already happen, by habit, at
  addenda.** That is the differential's key fact (section 3).

## 3. Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G1. No whole capture ever happens; uncited stores go weeks stale (the audit's reading) | 0 snapshots with reason `weekly`; 55/55 receipts GREEN "not due" | 22 addendum takes captured 40-106 stores (2026-10-15 to 2026-12-10), consistent with `take --addendum N` without `--path`. All 81 on-disk stores that have grown since capture were captured 2026-12-10, by the 102-store take for addendum 1671 | **Rejected as stated.** Whole takes happen, but only by habit. |
| G2. Nothing records or measures WHEN a whole take last ran, so the weekly duty's due-test is answered by partial takes, and the coverage of uncited stores rests on authors' habits | the due-test reads `taken_on` of any snapshot. The gaps between ≥40-store takes reach 15 days (2026-11-19 to 2026-12-04). No manifest field distinguishes a whole take | — | **The gap.** |
| G3. The whole take itself misses stores | `on_disk` prunes `cache` (live_stores.py:621), so 4,035 of 4,038 E-class files under `data/cache/` were never captured | it is a different mechanism (what "whole" covers, not when it is due) | **Real, separate: logged as CL-1423** through the door, joined F58. |
| G4. The audit's "95 grown, oldest 2026-10-13" | `data/governance/register_snapshots/open-items/index.jsonl` is now M-MEMORY (`snapshotted()` False), yet carried in the manifest with its 2026-10-13 capture | a store reclassified out of SNAPSHOT is simply never re-captured. Its carried entry is stale by design of the carry | a reading artefact of G3 and G4, not CL-1203. Noted for CL-1423. |

## 4. Measured on our stores (live tree, read-only, 2026-12-11)

- `git log evidence/live-stores`: 129 snapshots. Reasons: 14 `manual`, 115
  `addendum N`, 0 `weekly`. Tip 90571437 (2026-12-11, addendum 1685) holds 233 stores.
- 22 snapshots captured ≥40 stores. Their dates: 10-12, 10-15, 10-16, 10-17, 10-19,
  10-20, 10-22, 10-26, 10-27, 10-28, 10-29, 11-02, 11-03, 11-04, 11-06, 11-11, 11-12,
  11-13, 11-16, 11-19, 12-04, 12-10. Largest gap 15 days (11-19 to 12-04). The
  "≥40 captured" heuristic for "was whole" is ours, chosen a priori. Before this build
  nothing recorded whether a take was whole, which is the gap.
- `LS.on_disk('.', SNAPSHOT)`: 227 paths. Of manifest stores on disk, 81 have grown
  since capture, all captured 2026-12-10.
- `data/health/harness_ledger.jsonl`: 55 ARCH.evidence_snapshot receipts, all GREEN.

## 5. The gap (R3)

**Missing:** a record of when every snapshotted store was last looked at, and a
due-test that reads it. **Today, in its absence:** the nightly's weekly is answered by
whatever snapshot is newest. A 1-store addendum take resets the clock. The whole capture
happens only when an author runs `take --addendum N` without `--path`, so an uncited
store's newest capture is as old as the newest such habit (measured up to 15 days).
The receipt says GREEN throughout.

## 6. Classification

Not money, venue, universe or compliance. No §51 or §46.3 amendment. No external send.
**No new number**: WEEKLY_DAYS = 7 stays as ruled. **Append-only:** the branch gains a
manifest key (`whole_on`) on new snapshots. No snapshot is rewritten. A whole take that
found nothing changed now lands a manifest-only commit, which is an append. Within the
delegation interval.

## 7. Pre-mortem: "it failed in a month — why?"

1. **The nightly reads every store every night**, because a whole take finding nothing
   changed returned no commit and so never advanced the date. Answered: it lands a
   manifest-only commit (plant `test_a_whole_take_that_found_nothing_new_still_records_its_date`).
2. **A take that names every store is not counted.** Answered: whole is the set
   looked at, not `paths is None` (twin `test_twin_naming_every_store_on_disk_is_a_whole_take`).
3. **A store born after the take started.** `on_disk` is read once, before the take.
   A store born during the take is not in `disk`, so the take is still whole for the set
   it saw. The next take sees the new store, and if that take is partial the new store
   waits at most one week. Accepted and said.
4. **The first nightly after adoption reads ~1.4 GB.** The live tip has no `whole_on`, so
   the first nightly is due and takes a whole snapshot. That is the same read every
   `take --addendum N` without `--path` already does. Accepted.
5. **A whole take with an unreadable store** (`not_captured`) still counts as whole: it
   looked. The receipt goes AMBER on `not_captured`, so the miss is said, not hidden.
6. **"Whole" excludes `data/cache/`** (G3). Whole means `on_disk`'s set, so CL-1423's
   fix widens it with no change here.

## 8. Sources, graded (research leg, 2026-12-11)

Read through a summarising fetch tool. The quotes are as that tool returned them.

| Grade | # | Source | Quote | Scope |
|---|---|---|---|---|
| B | 1 | Bacula Director manual, Job resource, Max Full Interval. https://www.bacula.org/9.6.x-manuals/en/main/Configuring_Director.html | "the maximum allowed age (counting from start time) of the most recent successful Full backup"; "If the Director cannot find a previous valid Full backup then the job will be upgraded into a Full backup" | Bacula Systems sells the enterprise edition and support; freshness runs from the last FULL, not a job of any level. Only applies when the directive is set. |
| B | 2 | Same page, Level=Full | "all files in the FileSet whether or not they have changed will be backed up" | as 1; a Full is defined by its file set |
| B | 3 | Borg prune. https://borgbackup.readthedocs.io/en/stable/usage/prune.html | "Checkpoint archives are not considered when comparing archive counts against the retention limits" | open source, nothing sold found; a partial archive is valid but kept out of the schedule's count |
| B | 4 | Borg FAQ. https://borgbackup.readthedocs.io/en/stable/faq.html | "Borg always creates a new full archive, but only transfers and stores new/changed chunks" | every run reads every file, which ours did not |
| B | 5 | restic forget. https://restic.readthedocs.io/en/stable/060_forget.html | "The policy is then applied to each group of snapshots individually" (grouped by host and paths) | open source; a 2-path snapshot cannot satisfy a whole-tree policy |
| B | 6 | **The other way:** Veeam forever forward incremental. https://helpcenter.veeam.com/archive/vbhpe/1/userguide/forever_forward_backup.html | "copies only those data blocks that have changed since the previous backup session" | Veeam sells Backup & Replication; no periodic full needed, but each run examines the whole machine for change |
| A | 7 | NIST SP 800-53r5 CP-9 (csf.tools mirror). https://csf.tools/reference/nist-sp-800-53/r5/cp/cp-9/ | "[Assignment: organization-defined frequency]"; CP-9(5) "consistent with the recovery time and recovery point objectives" | standards body; the frequency is ours to set, and ours is ruled: weekly |
| A | 8 | NCSC NZ, "Implement and test backups". https://www.ncsc.govt.nz/protect-your-organisation/implement-and-test-backups/ | "make sure your backups cover all the different systems, databases, and data sets" | graded A-minus: government guidance, not peer-reviewed; coverage of every data set |

Not fetched: NIST SP 800-34r1 (binary PDF), SP 800-209, ISO/IEC 27002:2022 8.13 (paywalled).

**Decided on A, shaped by B:** A (7, 8) says the frequency is the owner's to set and must
cover every data set. Ours is ruled weekly. B (1-5) says uniformly that a partial
capture does not reset the clock of the whole one. **The source arguing the other way
(6)** drops the periodic full only because every run examines every item. Our addendum
takes do not, so it does not carry over. Nothing here leans on C.

## 9. Reconciliation (code, vault, research)

- **Code** runs a due-test on any snapshot's date.
- **Vault and ledger** rule *"weekly and at each addendum"*, two halves.
- **Research** says the periodic whole capture is dated from the last whole capture.
- Code and ruling disagree because of an **unbuilt intent**: the first build (5e303035)
  had no partial takes yet (the first snapshot was a whole one), so "newest" and "newest
  whole" were the same thing on the day it was written. Addendum takes with `--path`
  came later and split them. No document is stale and no literature is overturned.

## 10. Simulation

**Simulation leg (planted run):** tests/test_cl1203_weekly_full_snapshot.py

None owed. Drill step 13 applies where a figure, threshold or policy moves. WEEKLY_DAYS
stays 7, and the policy (weekly whole plus each addendum) is the ruled one, now measured
as ruled. The plants are deterministic unit replays of the measured sequence (one whole
take, then partial takes every 3 days).

## 11. Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials:** not a
  statistical build. N/A, said.
- **Cost differences:** one whole read per week at most beyond today's habit
  (~1.4 GB read; only changed stores write blobs). A no-change week writes one manifest
  blob (~60 KB).
- **A settled ruling it re-opens:** none. It implements addendum 665's weekly half and
  leaves the addendum half untouched.
- **An existing module it duplicates:** none. `evidence_export` (CL-1072) exports
  whatever the branch holds and does not take snapshots.
- **The pinned test** `test_the_weekly_cadence_is_due_from_the_callers_date` takes
  `paths=[STORE]` in a repo where that is the only store, so the take is whole by
  definition. It passes unchanged and was not edited.

## 12. What the mechanism does that the check does not require (R3)

1. Every snapshot carries `whole_on`, so a citation can state when every store was
   last looked at, not only when its own store was.
2. Any whole take counts toward the weekly, including an addendum take without
   `--path` or one naming every store. Today's habit is credited, not duplicated.
3. A whole take that found nothing changed is recorded, so "looked and nothing moved"
   is evidence with a date.
4. `last_whole(repo)` is a reader for the nightly's receipt detail. That wording change is
   in `scripts/run_health_checker.py`, held by A10 (F20) at build time, so it is left
   for after that release. The behaviour needs no change there, because the nightly
   already calls `take(paths=None)`.

**Agreement:** code (the defect reproduced in 4 plants on 52c98704), measurement (0
weekly in 129, 55/55 GREEN receipts) and research (B sources 1-5 uniform, A 7-8
consistent) agree that a partial take must not move the whole-capture clock. **They
DISAGREE with the audit row's premise** that no whole capture happens: whole takes
happen by habit at addenda (22 takes of 40+ stores). The gap is the unmeasured cadence
and the due-test, not an absence of whole captures. The audit's "95 grown, oldest
10-13" count is explained by G3 (CL-1423) and G4.

## 13. Proof

2026-12-11, base 52c98704.

- Plants `tests/test_cl1203_weekly_full_snapshot.py`: 7 collected. On 52c98704, 5 fail
  (the 4 defect plants, plus the naming twin, which fails only on the new
  `Snapshot.whole` field) and 2 twins pass. After the build, 7/7 pass.
- The plants run together with every snapshot-touching suite (f58, cl1071, cl1072,
  cl1074, cl237/240, cl405, cl636/637, cl253): 117 passed, 1 deselected.
  `test_the_weekly_cadence_is_due_from_the_callers_date` was not edited.
- `scripts/mc_f58_live_stores.py`: VERDICT GREEN (unplanted).
- Focused, `tools/suite_time.py focused --paths <2> --scanners --run`: 996 collected,
  994 passed, 2 errors at setup. Both errors are git object-write failures under xdist
  ("Permission denied" / "Invalid argument"), so ENV, and each passes alone (2/2). Live
  lane: 4 collected, 4 passed. Raw output: `research/cl1203/focused_raw.txt`.
