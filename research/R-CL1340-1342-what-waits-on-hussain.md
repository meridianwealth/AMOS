# CL-1340 and CL-1342 — what waits on Hussain did not reach the surfaces he is shown

F35-SITTING-RULING-ROUTE / CL-1340 and CL-1342, session A2, worktree wt-A2, 2026-12-11. Both logged by the audit
(W10.05). Eng rows, no ruling.

**Simulation leg (planted run):** tests/test_cl1340_unjoined_waits.py

## Route

- **CL-1340.** `data/governance/session_states.jsonl` records each WAITING-HUSSAIN with its ask id, and no reader checks
  that ask against the rulings queue. Measured by the auditor on 2026-12-10: of 37 ask ids builders waited on,
  R-CL1086-2 and R-CL742-3 were on no surface. Step 4 (who consumes the value) answered it: the only code reader of
  a WAITING-HUSSAIN detail is `coordinator_checks` (line 187), which clears the deferred-ask tracker and never asks.
- **CL-1342.** `l_emitter._tasks`, the surface CLAUDE.md names for "what waits on Hussain right now", read only draft
  CRs and fix-class-I work orders: it showed 2 items while the queue held 244 and the presentation list 91. R4 (a):
  two owners of one question disagree.

## Differential

1. **The surfaces do not read the record of what waits** (these rows).
2. **The record is incomplete.** For R-CL742-3 this is true: it lives only in a session's memory. A wait declared
   with its id still reaches the queue through the new join, and an ask nowhere in the record stays a session's
   duty to log (W5).

## Gap

What is missing is one join from a declared wait to the queue, and one row on L.json that counts the queue. Today
an ask can wait for days with no item, and L.json shows under 1% of what waits.

## Classification

Eng. A queue item is added only where a session declared it waits on him, and L.json gains one counted row. Neither
decides anything for him.

## Pre-mortem

A month on, this fix has failed if:
- a stale WAITING-HUSSAIN keeps an item alive after the ask was answered. Only a session's LAST declaration counts,
  and an id any queue item or ledger provisional names joins nothing;
- the L.json row hides a failure. An unreadable queue is said ("could not be read"), never dropped.

## Sources

| Grade | Source | Where the estate quotes it | Bears on |
|---|---|---|---|
| A | Parasuraman, Sheridan and Wickens 2000, s IV.C (information automation) | `research/R-CL1082-1-answered-later.md` section 3 | surfacing to the operator; decisions stay his |

## Reconciliation

The code keeps the waits and the queue apart. The vault's W10.05 asks for one place that shows every pending
decision. The literature puts the automation at the information stage. They agree once the join and the counted
row exist.

## Measurement

Measured on this tree (tests above, and `tests/test_cl1342_l_tasks_rulings.py`):
- a declared wait on an ask no surface carries becomes `WAIT-<id>`;
- a carried ask, a session no longer waiting, and a missing store add nothing;
- L.json's tasks carry the queue's and the provisionals' counts, with the oldest age.

The live counts at the next L.json emit are the nightly's.

**Agreement:** the auditor's census and the planted runs agree on both gaps. The ledger sentence 'is OPEN with
Hussain' (1643) is still not read as a raise by `ledger_raises`, whose grammar gates pin. The join reaches it through
the session's declared wait instead, and that difference is recorded here.
