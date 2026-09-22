# R-F6 — H33 escalates by gap class, and the ladder runs at all

*2026-09-22, seventh session. Build order F6, ruled by Hussain the same day.
Research → break-test → MC → build.*

## 1. What exists (measured, not recalled)

`learning_health.escalate` counts recurrence per class and escalates past
`RECURRENCE_LIMIT` (3), naming a process root from `PROCESS_ROOTS`; its own
docstring says *"An unknown class escalates with root 'unmapped' — visible, so
the map grows rather than the class hiding."* H41 added a four-level ladder
above it (`escalate_multilevel`: L2 process fix, L3 architectural review, L4
meta-capability) with declared-prior thresholds of 3 / 6 / 12 in a 28-day
window, plus an s44 remediation-load trigger at more than 8 open orders on one
component.

**Two things were wrong, and the second is larger than the ruling asked about.**

1. `PROCESS_ROOTS` is keyed by PROCESS class (`stale_locator`,
   `chasing_update`, `false_alarm`, `code_ahead_of_spec`,
   `schema_assumed_not_sampled`). Every finding the estate files is keyed by
   GAP class (2026-09-22: G7 273 · G8 84 · G5 78 · G12 70 · G2 28 · G11 12).
   No gap class is a process class, so nothing could escalate by that path.
2. **`escalate_multilevel` and `escalation_receipts` were called from
   nowhere** — not the nightly, not the weekly heavy run, not any script.
   Measured by grep across the repo: the only references are their own
   definitions. The ladder had never run once, which is exactly why the
   harness ledger carries **zero** H33/H41 receipts. A mechanism that is not
   called is not a mechanism.

## 2. The gap, named

A class of defect could recur without limit and nothing would say so. The
estate's own remedy for "this keeps happening" existed in code, was never
invoked, and could not have fired if it had been.

## 3. Alternatives weighed

1. **Map every gap class to a process root now.** Five roots exist, none of
   which describes "capability sufficiency" or "ownership". **Rejected** —
   that is inventing a diagnosis; the ruling says `unmapped`, named.
2. **Escalate only classes that HAVE a root.** The defect in mirror image: a
   class with no root would hide forever, and the roots table would never grow
   because nothing would ever demand a ruling. **Rejected** — it is the MC
   plant.
3. **Re-tune the thresholds to the estate's volume.** Measured, every gap
   class clears the L4 prior (G7 at 273 against 12), so the ladder pins
   everything at meta-capability on day one. That is informative, not wrong:
   H41 declared those numbers PRIORS *"until the H33 control charts hold
   enough history"*. **Rejected as a silent act** — re-ruling a threshold is
   Hussain's, and the reading is recorded for him instead (§6).
4. **Widen the window.** Same objection. The window is H33's own 28 days.

## 4. Built

`adaptive_apex/health/gap_escalation.py` — `gap_class_counts` (in-window only,
the day threaded in, a finding with no class is never given one),
`component_open_orders`, `root_for` (the ruled G8 → `code_ahead_of_spec`;
every other class names itself as unmapped), `escalations`, `receipts` (the
process root on EVERY level's receipt, not only L2 — measured: with everything
at L4, a root shown only at L2 would never have appeared at all). Wired into
the nightly in `scripts/run_health_checker.py`, guarded. Pins +6; MC gate
`scripts/mc_gap_escalation.py` (400 worlds GREEN: window, one level per class,
a root always, no clock, absent-files-nothing; `--plant-skip-unmapped` RED in
400 of 400).

**First reading on the live store (2026-09-22):** seven receipts — G7 273,
G8 84, G5 78, G12 70, G2 28, G11 12 all at L4, and component 50 (the harness
itself) at L3 on 498 open orders.

## 5. What the mechanism does that no check requires (R3)

The estate now says, every night, which classes of defect keep coming back and
what process is responsible — or that no process has been named for them yet.
Before this it could not have said so however long the recurrence ran, and the
silence read exactly like calm.

## 6. Recorded, not built — for Hussain

- **The H41 thresholds do not fit the estate's volume.** Priors of 3 / 6 / 12
  in 28 days put every gap class at L4 immediately. They were declared
  provisional until the control charts held history; the charts now hold it.
  Re-ruling them is a ruling, not a build.
- **498 open orders on component 50** trip the s44 load trigger by a factor of
  62. Same class of observation: the trigger works, the prior does not fit.
- Four gap classes (G7, G5, G12, G2, G11) still have no process root. Each
  needs one ruling, and every nightly receipt now names the gap.
