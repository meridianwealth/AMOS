# Proposed register question: is any OPEN item owned by nobody? (2026-11-17)

Requested by Hussain through amos-assistant on 2026-11-17. This is a **proposal only**, per AGENT.md rules 6-7. No
batch was run, and `index.json`, `families/` and `existing/` are untouched. It goes into the `register/<release>`
PR for approval.

Proposed id: **NEW-req1117-1**. This id is used until approval. Earlier runs used NEW-run2-n and NEW-run3-n, so
this one is distinct.

## Why the register missed it

Batches 1-3 saw X01/X08/X12 only as rulings waiting (LF13.08). They did not see the unowned layers:
- **CL-770:** 20 CL rows read OPEN in their Status cell but sat in no cluster. `fold_clusters` took openness from
  `CL_DISPOSITION`, not the Status cell. Fixed in 74a919d0 (2026-11-17 15:43Z, session A2).
- **CL-771 (F202):** 45 summary, CP and M14 items had no CL row, or their CL rows had been folded back into a
  reopened summary row. They now carry CL-772..816. Reader 25f3d4dd, CARRIES 6ae57594, addendum 1290.
- **Hands held by sessions that no longer run:** 33 such hands, held by ten prod-* names, were pooled today
  (ledger a93b7980).

**Search done before proposing (AGENT.md "Search first"):**
- `families/` and `existing/` contain no question on ownership of open register items.
- The nearest is **CQ-L09** (`existing/stage_L.json`): *"Can unknown-unknown families be found - unowned
  dependencies for anomalies, ..."*. It asks about unowned dependencies of anomalies, not register items with no
  holder, and it is CONDITIONAL_INFORMATION_VALUE.
- **LF13.08** reads rulings waiting, not work waiting with no holder.

## The question

**Question text.** "Is any OPEN item in any live fault or open-items register owned by nobody? Count three ways:
(a) an OPEN CL row in no cluster; (b) an OPEN non-CL item (CR-/HC-/GOV-/CP-/M14-) that no OPEN, clustered CL row
carries; (c) an OPEN hand whose holding session no longer runs. For each, does a mechanism name it on the nightly
without being asked?"

| Field | Value |
|---|---|
| parent_question_id | LF13.08. It exposed only the rulings layer. |
| lens | Organism - human in the loop: key-person risk and autonomy boundary (LF13's lens) |
| proposed_family | **LF13**, Key-person risk and autonomy boundary (PRE-FIRE, moves S1-5). Unowned work is the autonomy boundary failing silently: nothing escalates it, so only a person happening to look finds it. Alternate: LF19, if Hussain prefers it filed as a blind-spot generator question. |
| stage | **Stage-1.** It moves **S1-5** (LF13's criterion). It is not Stage-2 look-ahead, because the defect is live now. |
| depth | 1 |
| decision it could change | Whether a cluster close or the Stage-1 status can be trusted as complete. A board that reads clean while 45 items are invisible overstates progress on every criterion those items carry. |
| trigger | Every run. Also after any change to `tools/fold_clusters.py`, `adaptive_apex/health/assignment_health.py`, the register parsers, or any bulk fold or pool act. |
| form | One open probe (counts a/b/c with ids), plus a KEEP acceptance check: the nightly names each count without being asked. |
| gap_not_covered_because | The search above found no question on ownership of register items. CQ-L09 covers anomaly dependencies, and LF13.08 covers rulings. |

## Expected answer and evidence route

The expected answer **on the working copy as of 2026-11-17 ~16:55Z** is below. The figures are derived from data:
`tools/fold_clusters.py --check`, run read-only from this session.

- **(a) and (b): 0.** The check printed *"OPEN FAULTS 130 | CLUSTERS 197 | MAPPED 801"* and *"OK — every open
  fault is in exactly one cluster"*, with no UNOWNED section listed. This matches the CARRIES commit 6ae57594:
  *"--check now OK with no UNOWNED OPEN ITEMS (open faults 130)"*.
  **Caveat, observed but not diagnosed:** one run at about 16:52Z ended *"NOT OK"*. Two reruns minutes later read
  OK. `tools/fold_clusters.py` is also staged-modified in the shared tree, so a peer's edit in flight is the likely
  but unverified cause. The answer should cite the nightly's reading, not a single ad-hoc run.
- **(c): a reader exists, but it is not on the nightly, and its findings went unacted for four days.**
  *(Corrected before sending. My first draft said nothing reads holder liveness. That was wrong: the search below
  found the reader.)*
  - `adaptive_apex/governance/stall_reader.py` (F149 / CL-616 role 2) reads **STOPPED_HOLDER**: *"a session
    holding OPEN hands that the session registry does not read as running: the work is held by nobody."* Its own
    docstring records *"Measured 2026-11-13: 21 hands under eleven prod-* names"*.
  - It runs only "whenever the coordinator acts" and "writes nothing". The nightly `assignment_health` KINDS
    (`assignment_health.py:98-100`) carry no dead-holder kind. EXTRA_HANDS named the prod-* holders only because
    each held more than one hand, and STALL fires after `STALL_DAYS = 3` on a single hand.
  - `build_progress.dead_holders` (F148 / CL-615) reads dead holders of **claims**, not board hands.
  - So the 2026-11-13 reading of 21 became 33 pooled on 11-17 (a93b7980). Detected, not acted on.
  The expected answer to (c) is therefore: **named on demand, not named by the nightly, and with no route from
  STOPPED_HOLDER to a pool act.** Plant one dead single-hand holder and see what each of the two readers names.
- **Release vs working copy.** None of this is in the adopted release r20261111-b88fad4:
  `git merge-base --is-ancestor 25f3d4dd b88fad4a` fails. Expected tag for (a) and (b):
  **FIXED_IN_WORKING_COPY_NOT_RELEASED**, open_item_ref CL-770 / CL-771. Expected tag for (c): **NEW**, as a
  non-defect gap. The reader exists and is correct. Whether the nightly should carry it is the ruling above.

**Evidence route (read-only):**
1. `py -3.14 tools/fold_clusters.py --check`. Read the verdict line and the UNOWNED section.
2. `data/health/assignments_health.json` on the newest nightly. Count UNOWNED_ITEM, ORPHAN, STALL and EXTRA_HANDS
   by session.
3. The board (`tools/assignments.py`). Take every OPEN hand's session and check it against the running sessions
   (ListAgents, or the session registry the dispatcher reads). Any hand whose holder is not running is a
   count-(c) item.
4. `git merge-base --is-ancestor <fix> <adopted>` for 74a919d0, 25f3d4dd and 6ae57594, to set the scope tag.
5. Ledger a93b7980 and addendum 1290, for the baseline counts (33 pooled, 45 unowned).

**Prediction.** At the first run on a release containing 25f3d4dd, (a) and (b) read 0, or the nightly names each
one. (c) reads at least 1 within two weeks of any session ending mid-hand, with no condition naming it as dead
until STALL. The metric is the count of OPEN hands whose holder is not running, measured against the nightly's
named findings.

**Sub-question for Hussain alongside the proposal (no ruling assumed).** STOPPED_HOLDER already exists in
`stall_reader`. Should the nightly carry it too (`assignment_health` gains a kind fed by the same session-registry
reading), or should it stay coordinator-read? My recommendation is the nightly. The four days from 21 hands
(11-13) to 33 pooled (11-17) show that an on-demand reading did not reach an act. The mechanism and the decision
are Hussain's, and nothing has been built.
