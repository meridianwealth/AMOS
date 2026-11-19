# R-CL818-826-843 — a hand held by a stopped session, a reopen onto one, and a door to correct a row move

F91-SESSION-ACCOUNTABILITY, rows CL-818, CL-826 and CL-843. Session A2, worktree wt-A2, 2026-11-18.
All three rows: owner eng, Needs a ruling `no`. Research note (drill steps 2-10); the builds follow it.

## Route (R4)

- **CL-818 claim.** `adaptive_apex/health/assignment_health.py` has
  *"KINDS = ("STALL", "SECOND_LOOK", "ORPHAN", "RELEASED_OPEN", "REOPENED", "RULED_UNHELD","*,
  with no dead-holder kind. `adaptive_apex/governance/stall_reader.py`'s docstring says STOPPED_HOLDER
  is read *"whenever the coordinator acts, and it writes nothing"*.
- **CL-843 claim.** `adaptive_apex/governance/assignments.py` `reopen` appends
  *"{"event": "reopened", "cluster": cluster, "session": cur.session, ..."*, with no liveness reading.
- **CL-826 claim.** `adaptive_apex/governance/assignments.py` `move_row` refuses a second move with
  *"does not hold {row}: nothing to move"*, because `all_rows` excludes `moved_out`. The corrective
  events of addendum 1294 went through `_append` directly.
- **Step that answered.** Step 2, each module's own docstring, and step 6, the ledger. The reopen is
  ruled under addendum 675 ("the checker reopens"), and that ruling does not say onto whom. The
  11-17 pooling of 33 dead hands was done by hand at Hussain's word (a93b7980). No owner contradicts
  another: these are unbuilt intents.

## Check what exists

- `tools/capability_inventory.py --check roster` and `--check retired`: no session roster exists.
- The one liveness reader is `governance/build_progress.registry_names`, over Claude Code's
  `~/.claude/sessions` registry. It reads LIVE / UNREAD, and a name absent from it is not running.
- `stall_reader.silent_hands` already turns that reading into STOPPED_HOLDER.
- `assignments.release` (CL-756) is the pooling act: a RELEASED cluster is held by nobody and is
  never reopened onto its releaser.
- `worktree.py list` binds trees to names, but it still binds every dead `prod-*` name, so it is no
  roster.

## Differential

1. **Liveness, by which evidence?**
   - (a) **The session registry at the reading's instant.** This is stall_reader's ratified reading,
     with no new number. Error mode: a session closed for the evening reads STOPPED. If no entry is
     LIVE at all (night, or a machine stop like today's 15:46Z), every holder would read STOPPED.
   - (b) **Activity silence beyond a history threshold.** This needs a new number in a decision path,
     and the measurement below shows it is slow and close to the edge.
   - (c) **The retired naming scheme** (`prod-*`, addendum 1004). It has no number and is exact for
     every dead holder measured, but it is blind to any future retired name.

   Taken: **(a), guarded**. The registry is MEASURED only when at least one entry is LIVE. With
   none, the reading says UNMEASURED and names nothing, so a machine stop or a night with no session
   is never read as a mass death.
2. **CL-843, the act.**
   - (i) Reopen onto the closer as now; the nightly only names it.
   - (ii) Reopen and, when the closer reads STOPPED_HOLDER under (a), release it to the pool in the
     same run, the `why` naming the reading.
   - (iii) Reopen onto nobody: a new event shape.

   (ii) composes two existing verbs and leaves the ruled reopen intact. **But it is an automatic act
   on a liveness reading whose error mode is pooling a live session's work.** That choice is put to
   Hussain through the four steps before it is built. CL-818's reading is built first, so the act
   would rest on a reading that already runs.
3. **CL-826, the verb.**
   - (a) Let `move_row` accept a row already moved out. This silently widens a guard that exists to
     stop double moves.
   - (b) A separate `correct_move` that refuses unless the caller names the target the board
     currently records, appends `row_moved` carrying `corrects`, and has the fold drop the wrong
     target's credit.

   **(b) taken.**

## Gap (R3)

- **CL-818.** Missing: a nightly reading of a hand held by a session that is not running. Today a
  single dead hand surfaces only as STALL, after three run days, under the dead name.
- **CL-843.** Missing: a rule for who receives a reopen when the closer no longer runs. Today it goes
  to the dead name, and the board shows it OPEN to nobody at work.
- **CL-826.** Missing: a door to re-point a recorded row move. Today the only route is a raw
  `_append`: no holds-check, and no record that the event is a correction. The fold also keeps the
  wrong target's `moved_in` credit when a second `row_moved` arrives, because only the source's
  `moved_in` is popped.

## Classification (step 6)

- **CL-818** is a health-checker reading, under Hussain's standing word of 2026-10-05 (no ruling
  wait). It adds no number.
- **CL-826** is a board door with no number.
- **CL-843 (ii)** changes who holds work after a ruled act, so it goes to the sitting as one ask,
  with the four steps.

## Pre-mortem

1. The nightly ran with no session up, and every holder was named STOPPED. Mitigated: no LIVE entry
   means UNMEASURED.
2. A session Hussain closed for an hour was named STOPPED. For CL-818 this is a SHADOW finding, so
   the cost is noise. For CL-843 it is the reason the act goes to the sitting.
3. A corrected move left the wrong target still credited, so MOVED_UNHELD read it as held. Mitigated:
   the fold drops the stale `moved_in`, with a plant on exactly that.

## Research, graded (from knowledge; not fetched for this note. The ask's step 2 fetches and quotes them in full text)

| Grade | Source | Interest named (B) | Use here |
|---|---|---|---|
| A | Chandra and Toueg 1996, "Unreliable failure detectors for reliable distributed systems", JACM 43(2) | — | decides: a crashed process cannot be told from a slow one by waiting alone, so any timeout trades completeness for accuracy (differential 1b) |
| A | Hayashibara et al. 2004, "The phi accrual failure detector", SRDS | — | shapes: suspicion as a level from the gap history, not a fixed timeout (it is the basis for measuring the gap history below) |
| A | Gray and Cheriton 1989, "Leases", SOSP | — | argues the other way: do not detect death; make ownership expire unless it is renewed (an alternative for CL-843, held as E) |
| E | hands as leases renewed by activity | — | worth pre-registering if (ii) is rejected |

## Reconciliation

- **Code:** the liveness reading exists on demand and is wired to no act.
- **Vault:** the rows ask for a nightly reading (818), a reopen rule (843) and a door (826).
- **Ledger:** Hussain pooled dead hands by hand (a93b7980).
- **Research:** waiting alone cannot separate dead from slow, which the measurement confirms.

**Why they disagree:** unbuilt intent (818 and 826), and an unruled question (843).

## Own measurement (derived from data)

`research/measure_cl818_dead_holder_gaps.py` reads the board, the builder progress log, the close
queue and the Commit-Session trailers, through `stall_reader.load` on the live root, run on
2026-11-18 at about 16:50Z.

- 31 sessions; 2,533 gaps after which the same session acted again.
- Those gaps: p90 2.5 h, p99 64.7 h, p99.9 119.5 h, **max 164.0 h** (prod-e0, which later retired).
- Live A1-A10 sessions: largest resumed gaps 42.9-67.6 h.
- The five holders that read STOPPED_HOLDER: silent 178.8-285.3 h (prod-6c, 0d, 3c, 55, 2f), one OPEN
  hand each, the same five CL-843 names.

So a silence rule tight enough to be fast (tens of hours) would name live sessions, which are quiet
for 60 h and more. One loose enough to be safe (over 164 h) would take seven days. That is
differential 1(b) rejected on our own stores.

`tools/stall_reader.py` with the registry, at the same instant, names exactly those five as
STOPPED_HOLDER. Without the registry it names them as SILENT_HAND, and every A-session reads within
the p90.

## Agreement

**Agreement:** code, ledger and research agree that the hand of a non-running session is held by
nobody, and that silence alone cannot say so quickly.

**Disagreement:** whether the nightly may ACT on the registry's reading (CL-843 ii). Left to the
sitting.

*Dated note, 2026-11-19 (A2, at CL-863's request; R-24 (c)):* this note names
no simulation leg in words the R-24 (c) reader finds. The leg exists for CL-843:
`scripts/mc_cl843_reopen_release.py`, pre-registered at 8cf6e5e0 and run at
930bd83b (`artifacts/mc_cl843_reopen_release.json`; the four steps are in
`research/R-CL843-reopen-onto-stopped-closer.md`). Option (ii-c) FAILED its
pre-registration, and Hussain ruled (A), the status quo (ledger note 57e33e0c).
CL-818 and CL-826 moved no figure, threshold or policy, so drill step 13 owed
them no simulation; their legs are the board measurements above. Stated so the
reader sees the leg rather than its absence.
