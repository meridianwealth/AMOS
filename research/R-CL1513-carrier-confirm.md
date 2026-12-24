# R-CL1513 — R-CL1086-2's provisional numbers: is the confirm on a surface? (F277 / CL-1513)

*Session A14, worktree wt-A14, 2026-12-24. Cluster F277-D-GATE-CALIBRATION, row CL-1513, dispatched
2026-12-24 from batch B-2026-12-22c (Hussain, 2026-12-22: "do"). Research only; nothing built.*

## Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, row CL-1513: *"R-CL1086-2's
numbers (c = 1/2, the range Ra, X1) are built PROVISIONAL and wait on Hussain, and no OPEN row carries
them: CL-1086 is settled, so the rulings queue and the dispatcher cannot see the confirm owed"*. Its
evidence: ledger addendum 1801's LEFTOVERS line and `adaptive_apex/alerts/rulings.py:1300`, *"Measured
2026-12-10: of 37 ask ids builders waited on, R-CL1086-2 and R-CL742-3 were on no surface."*

* Step 1 (our cached data): the 2026-12-10 measurement predates addendum 1801 (2026-12-21), which is
  where R-CL1086-2's numbers became a ledger provisional. It cannot speak for the time after.
* Step 2 (the failing thing's docstring): `rulings.queue` builds its items from the register, the
  fault log, **`_ledger_items` (the ledger's provisionals, whatever the status of the row they came
  from)**, inputs, and CL-1340's unjoined waits. A settled CL-1086 does not hide a ledger provisional.
* **Step 5 (the store that records what happened) answered.** Measured on this tree against the live
  repository and vault, `research/data/R-CL1513/measure_surfaces.py`, output
  `research/data/R-CL1513/measure_surfaces_20261224.txt`:
  - `provisionals()` (the ONE enumeration, CL-105): `ADD-1801`, standing IN_FORCE, settled False,
    made 2026-12-21.
  - `presentation_list()` (what the assistant presents, oldest first): carries `ADD-1801`.
  - `queue()` (the phone queue): carries `ADD-1801` and `CL-1513` (and `ADD-1654`, the ruling of
    the method). `ADD-1513` in that output is a false match on the digits, a different addendum.
  - Replayed on the ledger as it stood when the row was logged (`git show d8de81d9:MILESTONE_LEDGER.md`,
    the last ledger commit before 2026-12-22 12:00Z): `governance_interval.ledger_provisionals` finds
    R-CL1086-2's RULINGS segment. So the confirm was on the queue on the day CL-1513 was written.
* Step 6 (the ledger): addendum 1923 (Hussain's blanket confirm of four-step-READY provisionals,
  2026-12-23) names R-CL1086-2 among those **NOT covered**, *"R-CL1086-2 (numbers under a ruled id)"*,
  and keeps it as a separate ask. So the assistant saw it and held it out deliberately; it is an
  ask in hand, not an invisible one. No later addendum records it ruled.

**The defect claim does not reproduce on today's stores, nor on the 12-22 ledger.** The part that
stands: the dispatcher does not hand a settled row, so no BUILDER was pointed at the confirm. That is
correct behaviour: the confirm is Hussain's word, not a build, and it travels on the assistant's queue.

## Differential

* **(a) A surfacing gap**: a provisional under a settled row reaches no queue. Separated by step 5:
  `_ledger_items` reads provisionals independently of row status; measured present, replayed present.
  **Rejected.**
* **(b) A presentation gap**: on the queue but never put to him. Separated by addendum 1923, which
  names it and keeps it out of the blanket confirm by the confirm's own criterion (numbers under an
  already-ruled id), not by oversight. **The residual: the ask has not yet been put to him alone.**
* **(c) The note is not ready to put.** Separated by `tools/ask_readiness.py`
  `research/R-CL1086-2-eb-width-build.md`: **READY** (prereg 10570618, results 6aa8922e, refetch 4/4
  rows checked, 4 SUMMARY-ONLY rows listed; verify 46/46 claims checked, 1 unverifiable listed).
  **Rejected.**

## Gap (R3)

No mechanism is missing. What is owed is his confirm or correction of three numbers already built
PROVISIONAL at 0db0e595 (addendum 1801): c = 1/2, the range Ra, the refusal X1. What the system does
meanwhile: (d) stops on E1 over Ra and refuses out-of-range fills, IN_FORCE as built. This row is
the carrier CL-1459 asks for; it stays OPEN until he answers.

## Classification (drill step 6)

A number in a decision path (condition (d) of the promotion judge). **STOP for the sitting**: his
word, through amos-assistant. Nothing is built under this row; the numbers stand as built.

## Pre-mortem

Assume this row is still open in a month. Why? (1) The ask is lost again because it is put inside a
batch whose criterion excludes it; answered by sending it ALONE, with the c = 3/4 alternative named.
(2) The dispatcher re-hands the cluster to a builder who rebuilds the four steps; answered by parking
the cluster `--waits-on R-CL1086-2`.

## Sources

This row moves no number and needed no new reading. The one source the ask rests on is carried
from the R-CL1086-2 note, which read it in full (step 2 there, pypdf text of the fetched PDF, sha256
prefix d783b1200025fbdf); this session did not re-read it.

| grade | id | source | what it says | bears on |
|---|---|---|---|---|
| A | S4a | Waudby-Smith & Ramdas, "Estimating means of bounded random variables by betting", JRSS-B 2024 (peer-reviewed), https://arxiv.org/pdf/2010.09686, Theorem 2 (as quoted in `research/R-CL1086-2-eb-width-build.md` §2) | the predictable plug-in empirical Bernstein CS, valid for (0, 1)-valued data; c = 1/2 the source's first default | the c in the ask |

**Simulation leg:** scripts/mc_r_cl1086_2_eb_width.py (R24 literal; the gate the ask's break-test
cites, run of record `artifacts/mc_r_cl1086_2_eb_width/run_2026-12-21.json`; not re-run here, no
figure moves under this row).

## Reconciliation

Code (what runs): `rulings.queue` carries ADD-1801; (d) runs E1 + Ra + X1. Vault (what was ruled):
K6 at addendum 1654; the numbers provisional at 1801; CL-1513 OPEN. Research: the R-CL1086-2 note,
READY. They disagree on one point: the vault row says the queue cannot see the confirm, the code
shows it does. Cause: **a stale document** — the row rested on the 2026-12-10 measurement, which
predates the provisional.

**Agreement:** the queue code, the replayed 12-22 ledger and addendum 1923 AGREE the confirm is on a
surface and has been since 2026-12-21; only the vault row's reading DISAGREES, and that disagreement
is explained by the date of its evidence. All legs agree the residual is his word on c, Ra and X1.

## The ask (sent to amos-assistant, CL-167 shape)

R-CL1086-2's numbers, built PROVISIONAL (addendum 1801, note READY): confirm or correct.
Recommendation: confirm as built, c = 1/2 (the source's first default, Waudby-Smith & Ramdas 2024
Theorem 2), Ra = [0, the venue's largest (c) contain limit], X1 = refuse a fill outside it.
Alternative: c = 3/4 recovers about a fifth of the fills (median-limit stop 115 vs 143, tightest
limit 84% vs 30% stopping) with coverage still 1.000 (note §5.3). Break-test: GREEN, gate 9a0ff303,
`artifacts/mc_r_cl1086_2_eb_width/run_2026-12-21.json`.
