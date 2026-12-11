# R-CL1198 — a declared recovery point and recovery time for the live stores, by the four steps (F104 / CL-1198, RPO/RTO half)

Session A11, worktree wt-A11, 2026-12-11. Cluster F104-NO-BACKUP, row CL-1198 (logged by audit
role R06, door lines 830767de, owner A11). Handed by amos-assistant 2026-12-11: *"Run CL-1198's
four steps in F104, build the recommendation PROVISIONAL, hold any off-host send for Hussain"*,
then *"Start the RPO/RTO half now, since it re-opens nothing. Record the off-machine half as
Hussain's addendum-863 LIMIT, citing 863 and 1274."*

**The row has two halves, and only one is researched here.**

- **Off-machine copy of the stores: NOT researched, a ruled LIMIT.** Addendum 863 (2026-10-23)
  ruled F104 option (A). The proposal ruled, `research/SPLIT-backup-and-account.md` line 45, says
  *"Never: ... the live stores to any remote"*. 863's own LEFTOVERS line reads *"a D: copy shares
  the machine, so only the push is off-site, and the stores never go off-site — LIMIT — by design
  of option A"*. Addendum 1274 restates it: *"859's 'the stores never leave the machine' is
  respected."* CL-1198's Today cell says *"no row owns that gap"*. That is true of the register's
  rows, but the gap is a limit Hussain accepted on purpose. Re-opening it is his call. amos-assistant
  has queued the question, citing the new fact that the paper book has been Stage 1 evidence since
  2026-11-16. If he re-opens it, that half gets its own four steps.
- **Declared RPO and RTO: researched here.** The row: *"no recovery point or recovery time
  objective is declared for any store, so the loss a host failure would cost is neither bounded nor
  measured"*. That re-opens nothing. Within 863's limit, the objectives can only be declared and
  measured against the losses a D: copy covers: C: disk failure, corruption, deletion, a bad write.
  Against a host loss the recovery point is unbounded, and the objective says so rather than hiding it.

**R2 check, before raising anything.** Searching the ledger for `RPO`, `RTO`, `recovery point` and
`recovery time` finds nothing declared. The only hits are 863's LIMIT line and 1274's restatement
above. The row's own measurement (R06, 2026-12-09) found *"only four imported question-register
provisions ... none a declared objective; the vault: none"*. There is no disposition on record.

**Route (R4), the defect claim with its file and quote.** `adaptive_apex/governance/backup_verdict.py`
lines 17-19: *"The watcher's staleness bound: one nightly cycle plus a two-hour slip, chosen a
priori (prod-18 §1.6, 26 h)."* `STALE_HOURS = 26`. Step 2, the failing thing's own docstring,
answers it: the estate HAS a de-facto recovery-point bound, but it is declared as a *watcher*
threshold and was chosen *a priori*, not as an objective anyone ruled. Nothing declares a recovery
time at all. The drills record `drill_s`, `store_drill_s` and `remote_drill[].s`, and nothing
compares any of them to a bound. Clause (c) applies: the 26 h is a staleness alarm. It places no
bound on what a 26 h loss COSTS, which is what the row asks.

**Four-step: step 1 of 4**

## 1. Step 1 — break EVERY option alone, on our stores

Measurements: `research/measure_cl1198_rpo_rto.py`, read-only over the live tree
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`, NOW = the newest backup row's epoch
1796967002 (2026-12-11 05:30:02Z), so no wall clock is read. Output:
`research/measure_cl1198_rpo_rto.out.txt`. Every figure below is quoted from it (derived from data,
store named).

### 1.0 What the estate achieves today (measured 2026-12-11)

- **Copy cadence, `data/governance/backup/runs.jsonl`:** 45 runs, 2026-10-28 to 2026-12-11, all 45
  `copy_ok`. There are 44 gaps, median 24.0 h, max 24.0 h, none over 26 h. **The achieved recovery
  point against the loss of C: is at most 24 h.** The copy runs at about 05:30Z, so a C: failure at
  05:29Z loses a full day.
- **What a day's loss is, by the RULED store class (`live_stores.classify`, CL-167):**

  | Class (ruled disposition) | files | MB | written in the 24 h before NOW |
  |---|---|---|---|
  | E-EVIDENCE-LEDGER (never re-derivable) | 205 | 1,601.2 | 75 files, 1,556.3 MB |
  | D-DEDUP+EVIDENCE | 23 | 380.2 | 14 files, 378.9 MB |
  | M-MEMORY | 198 | 276.7 | 160 files, 265.3 MB |
  | U-UNCLASSIFIED (mostly `aux/`) | 1,272 | 163.7 | 663 files, 56.5 MB |
  | L-LOG | 157 | 22.8 | 21 files, 13.3 MB |
  | W-WRITE-ONCE | 623 | 67.4 | 49 files, 4.5 MB |
  | S-DERIVED (re-derived each run) | 28 | 4.6 | 22 files, 4.0 MB |
  | R-RUNTIME | 30 | 1.1 | 22 files, 1.1 MB |
  | K-CONTROL | 6 | 0.0 | 1 file |
  | F-FIXTURE (tracked in git) | 541 | 53.8 | 1 file |

  Over a day, 1,028 of 3,083 files (2,279.9 MB) are written. **The classes that cannot be
  re-derived (E and D) are written every day, so the 24 h window always takes evidence.**
- **Restore timings on record:** `drill_s` 13.74 (2026-10-28, 1,648 checked) and 36.41 (2026-11-27,
  2,359 checked); `store_drill_s` 12.54 (2026-12-02, 1,468 stores); `remote_drill` repo 50.12 and
  vault 5.32 (2026-11-18). **Each one restores into a SCRATCH directory and verifies. None returns
  the estate to service**: no loop restarted, no release re-adopted, no interpreter rebuilt. The
  time to service is UNMEASURED.

### 1.1 Each option, broken alone

The options are restricted to what 863's limit allows: nothing leaves the machine.

**O1 — status quo: declare nothing; `STALE_HOURS = 26` stays the only bound.**
- Holds: the cadence it watches is perfect on the record (45/45, max gap 24.0 h), and a
  missed night is TOLD (`alerts/rules.py` `BACKUP_TOLD` includes STALE).
- Breaks: (i) 26 h is a *staleness alarm*, chosen a priori; nobody has said 24 h of E-class loss is
  acceptable, and that is the question the row asks. (ii) There is no recovery-time bound at all.
  The drill seconds are recorded and read by nothing. (iii) One number for every class: a loss of
  `S-DERIVED` (rebuilt next run) and a loss of `E-EVIDENCE-LEDGER` (gone for good) are judged
  alike. (iv) A host loss is not represented: the record reads OK on a night when the only copies
  share one host. **It fails the row's own test: "the loss a host failure would cost is neither
  bounded nor measured".**

**O2 — declare ONE estate RPO and RTO as dated constants, and have the verdict compare them to
measurement.**
- Holds: it closes "no objective is declared" in the cheapest way, and the RPO comparison already
  exists (copy age against STALE_HOURS).
- Breaks: (i) It reuses `drill_s` as the measured RTO, but `drill_s` restores to scratch, so an RTO
  "met" at 36 s would be a claim no drill supports: R4 clause (c), a measurement of something
  else read as a value. (ii) It is still one number for every class, so either S is over-protected
  or E is under-protected. (iii) A host loss is still not represented.

**O3 — per-class objectives over the RULED classes, with each class's achieved recovery point
measured from the copy record and a host-loss line that reads UNBOUNDED.**
- Holds: it reuses the CL-167 class table instead of inventing a taxonomy (no duplicated module).
  It makes the decision the row asks for per class: E/D (evidence, never re-derivable), K/R
  (control and runtime state), M/L, and S (re-derived). The cost of a loss is stated in the class
  the loss falls on. A host-loss line reading *"UNBOUNDED, 863 LIMIT"* is honest, and it is the
  one figure a re-opening of 863 would change.
- Breaks: (i) The per-class achieved RPO is the same 24 h for every class today, because one
  nightly copy covers them all. The table only differentiates once some class gets a tighter copy,
  and an intraday copy of E/D to D: is a build that touches the backup's copy path (see O4). (ii)
  `U-UNCLASSIFIED` holds 1,272 files (mostly `aux/`). An objective for U is undefined, and
  defaulting it into a class is exactly what `live_stores` forbids ("never defaulted into a
  class"). (iii) The values are the owner's (the row: *"what RPO and RTO the estate holds itself
  to are the owner's calls"*). A build can only carry them PROVISIONAL.

**O4 — tighten the recovery point on the machine: an intraday tail-copy of the append-only E/D
stores to D: (every N hours).**
- Holds: E and D are append-only, so a tail-copy carries only the new bytes. A day's E+D write is
  1,935 MB of files TOUCHED, but appended bytes are far fewer; that is not measured here, and
  step 3 must measure it before any value is chosen.
- Breaks: (i) It protects only against a C: disk failure or a bad write, never a host loss, so it
  tightens the case 863 already covers and leaves the costly case alone. (ii) A copy of an
  appending file can tear: `runs.jsonl` already carries a `torn` counter, which is 0 on the newest
  row. (iii) It adds a writer path beside a nightly the record shows to be perfect (45/45), which
  is new risk for an unmeasured gain. (iv) The interval N is a new number with no basis yet.

**O5 — measure the recovery TIME properly: a return-to-service drill (restore, re-verify the
release, the loop manager's `ensure` in a dry mode) timed and recorded.**
- Holds: it is the only option that turns the RTO from unmeasured into measured, and clause (c)
  says that gap must not be filled by the scratch-restore seconds.
- Breaks: (i) Starting loops from a restored tree risks a live act (the order path is a kept kind,
  ledger 0766b79b), so a drill must stop BEFORE any loop starts. It then measures restore plus
  release verification, not service. (ii) The release model (CL-244) means recovery is "adopt a
  built release onto restored stores". Building a release takes minutes and runs the suite, so a
  monthly cost is real. (iii) No drill on one host measures recovery after losing that host.

### 1.2 Step-1 summary (no recommendation yet; that is step 3)

On our stores: the achieved RPO against a C: loss is ≤24 h with no miss in 45 nights. Every day's
window includes never-re-derivable evidence (E and D, about 1.9 GB of touched files). No recovery
time is measured anywhere; the 13-50 s drill figures are restores to scratch. O1 and O2 each fail on
clause (c): a staleness alarm and a scratch-restore time, each read as an objective it is not. O3
is the only option that states the cost of a loss per class, and its values are the owner's. O4
tightens the one loss 863 already bounds. O5 is the only route to a measured RTO, but it must stop
short of any live act.
