# R-CL1237: the artifact-records watcher counts a repaired incident forever

Session A2, F66-ARTIFACT-RECORDS-UNGUARDED, 2026-12-23. Row: vault `05-build/open-items.md`, CL-1237 (audit R12
W02.01, measured by A15 on 2026-12-09; door lines 3dbc4287). Claim: `tools/fold_claim.py claim
F66-ARTIFACT-RECORDS-UNGUARDED --session A2 --file adaptive_apex/health/artifact_records.py --file
tests/test_cl1237_artifact_records_repaired.py` at 4d4c8d287. Tree synced to f262bffa8 before the edit.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/artifact_records.py` (HEAD f262bffa8), `receipt_from`:

    new_c = [c for c in lost_c if not c.census]

Every committed loss after `CENSUS_CUT` is counted. Nothing reads whether git later put the record back.

**Steps, in order.**
1. *Own cached data.* `data/health/harness_ledger.jsonl`, HC.arch.artifact_records: every receipt since 2026-10-23
   is SKIPPED with "it would read AMBER: 2349..2357" (A15's measurement, in the row). Re-measured on this tree below.
2. *Docstring.* *"Losses in commits that are ancestors of `CENSUS_CUT` are the CENSUS ... A loss after the cut ...
   reads AMBER."* It says nothing of a restoration. That is silence (R4 (b)), not an explanation.
3. *Provenance and scope.* `CENSUS_CUT = "8fee97b"`, *"Chosen a priori as 'the tree the rule was first checked
   on'"*. Its scope is the history before 2026-10-12. The 2026-10-22 incident lies outside it.
4. *Consumer.* `scripts/run_health_checker.py` runs it with `shadow=` from the detector gate.
   `adaptive_apex/health/detector_changes.py` keeps it in shadow *"until a loss after the cut is named"*. A saturated
   receipt can never show that, so the genuine losses are raised to no one.
5. *What happened.* git history: fb81af0c (2026-10-22, "base") deleted 1,735 records and added 614 junk files.
   dd25f057 repaired it the same day.
6. *Ledger.* The repair is on the record (Hussain's yes, ledger lines cited by the row).

Step 5 answered. The defect survives: a repaired loss is still read as a loss.

## Differential

* **(a) Move `CENSUS_CUT` past dd25f057.** Rejected. It changes a chosen-a-priori figure in a check (R3), and it would
  also bury the genuine 2026-10-28 and 2026-10-29 rewrites that follow the cut.
* **(b) A hand-kept list of excused commits.** Rejected. A list can mask a real loss, and every future repair would
  need a hand edit.
* **(c) Read the repair from git. Chosen.** A loss whose words a later committed state of the record carries again
  is repaired. The undo of a loss is not a second loss. An incident's junk removed by the incident's own repair is
  not a loss.

The evidence that separates (a) and (c): the 8 genuine rewrites dated after fb81af0c. Only (c) keeps them raised.

## Gap

**Missing:** any reading of a restoration. **Today:** every repaired loss stays counted every night, the receipt
saturates at about 2,357, it sits in shadow, and the genuine rewrites inside it are raised to no one.

## Classification

Inside the delegation interval. A health detector's reading changes. No money, no orders, no compliance, no §51 or
§46.3 amendment, no new number (no threshold is added), and nothing under `artifacts/` is written. Adoption out of
shadow stays the detector gate's (H68). It is not changed here.

## Pre-mortem

Assume this failed within a month. Why?
1. A genuine loss reads repaired. Rule 1 needs a LATER committed state that keeps every word (by `record_change`, the
   ledger monitor's own rule). Rule 3 needs the adding commit to be an incident ALL of whose losses the same deleting
   commit repaired. Twins: `test_twin_a_real_record_added_then_deleted_is_not_an_incidents_junk` and
   `test_twin_a_partial_repair_keeps_the_unrestored_record_and_the_junk_raised`.
2. Commit order across branches confuses "the commit just before". `_touches` walks `--topo-order`.
3. Nightly cost. Measured 3.7 s -> 6.2 s on this tree (one more `git log` pass, and blob reads only for losses).
   CL-909's budget concern is noted. The cost is bounded by the number of losses, not the size of the history.
4. A record rewritten and rewritten back by hand reads repaired. That is the word back, which is what the rule
   protects. Stated as a limit in the docstring.

## Research

The rule this applies is already the module's own, graded at CL-205 in `research/R-F66-artifact-records.md`: a
consistency proof checks that *"the first m inputs D[0:m] are equal in both trees"* (RFC 9162 §2.1.4, quoted in the
module docstring). That source is not re-read for this note (addendum 1833).

| Grade | Source | Quote (as carried in the module) | Scope here |
|---|---|---|---|
| A | RFC 9162 §2.1.4 (normative), NOT USED: not re-read, carried from CL-205 | "the first m inputs D[0:m] are equal in both trees" | A record is consistent with its commitment when a later state still carries it. Rule 1 asks exactly that of a LATER state, not only the next one. |
| A | Crosby & Wallach 2009 (in the docstring), NOT USED: not re-read, carried from CL-205 | each commit is a commitment the next must extend | The original rule, applied pairwise. Rule 1 widens it to "some later state", which is what makes a repair visible. |
| **argues the other way: NO SOURCE READ** | the counter-position, argued from the estate's own record | a loss is an event: once a word was lost, the history says so for ever, and a watcher should keep counting it | No external source was read (addendum 1833). The watcher's question is whether a record has lost a word that is still lost. The event stays in git and in the receipt's counts ("REPAIRED in git", with the commits named). Only its alarm is dropped. |

**Graded leg: none read in full** (the A rows are carried from the module's CL-205 sources, not re-read).

**Simulation leg (planted run):** tests/test_cl1237_artifact_records_repaired.py

## Reconciliation

* **Code:** the watcher counts every post-cut loss. `record_change` already defines "keeps every word".
* **Vault:** CL-1237 asks that a repaired loss stop saturating the watcher, so that it can be adopted and the genuine
  rewrites raised.
* **Research:** consistency against a commitment, as the module already cites.

All three agree. The one point of difference: the row speaks of a "route to record a restoration", which could be
read as a hand-recorded list. **Why the build reads it from git instead:** git IS the record of the restoration (the
module's own docstring says *"Git is the snapshot"*), and a hand list is option (b), rejected above.

## Measured on this tree's stores

`research/cl1237/measure_cl1237_repairs.py` (read-only, git only), output `research/cl1237/measure_cl1237_repairs.out`,
on this tree at f262bffa8 (derived from data: this repository's git history):
* committed changes read: 2,419. Losses after the cut: 2,358 before the reading, 9 after.
* 2,349 repaired: 1,735 by rule 1 (all in fb81af0c, restored by dd25f057) and 614 by rule 3 (dd25f057 removing
  fb81af0c's junk). That is exactly the incident.
* The 9 left: A15's 8 genuine rewrites (cd93f6e2, 0e2b34a8, 7663578d, a389fcfe, 496c862f, aae23b25, 130e9f06,
  4abfcd5d), plus ONE NEW one, **9fe7f58b (2026-12-22): `artifacts/mc_cl409_g4_intraday/prereg_sha1.txt` REWRITE
  (241 -> 302 bytes)**, after the audit's measurement.
* The shadow receipt on this tree now names those 9 commits by line, where it used to hold 2,357.
* Two of the 9 (7663578d, 9fe7f58b) are `prereg_sha1.txt` pin updates. 9fe7f58b is A4's pre-registration
  amendment 8 (F118 / CL-1470), and its new line carries the replaced sha forward ("+A7 7bfc5571"). The pin's shape
  is one line replaced by design, so these may be a pin-file shape the watcher's rule does not know rather than a
  lost word. **Not decided here.** Whether a sha-pin file is a record is a question about the check (R3), routed to
  amos-assistant in the hand-off.

## Build

* `adaptive_apex/health/artifact_records.py`: `Change.repaired`. `_touches` is one `git log --topo-order --reverse`
  pass of A/M/D per path. `mark_repaired` applies rules 1-3. `committed_changes(..., repairs=True)` calls it.
  `receipt_from` raises only unrepaired post-cut losses and counts the repaired ones in the counts line with the
  first three named.

**What the mechanism does that the check does not require:** it reads every FUTURE revert or restore with no edit
and no list. It keeps a genuine deletion of a real record raised (rule 3's incident condition). It keeps the
repaired losses visible in the counts. And by unsaturating the receipt, it surfaced a loss no one had seen
(9fe7f58b).

**Plants:** `tests/test_cl1237_artifact_records_repaired.py`, 7 nodes on real throwaway git repositories. Run with
f262bffa8's `artifact_records.py`, the plant `test_plant_a_repaired_incident_reads_green_not_amber_forever` is RED
for the defect's own reason (`assert 'AMBER' == 'GREEN'`, "6 committed record(s) rewritten or deleted after the
census"). The other six also fail there, because `repaired` and `repairs=` do not exist. With the fix: 7 collected,
7 passed (three clean runs). One further run failed in the fixture's `git add` ("unable to write file
.git/objects/...: Permission denied"), which is the environment, not the logic. Neighbour
`tests/test_artifact_records.py`: 23 collected, 23 passed, unchanged.

**Agreement:** code, vault and research agree. The row's "route to record a restoration" is read as git itself, not a
hand list, because the module already makes git the snapshot. Adoption out of shadow is left to the detector gate.
The 9 unrepaired losses, among them the new 9fe7f58b, are true findings for their writers' owners. This build does
not excuse them.
