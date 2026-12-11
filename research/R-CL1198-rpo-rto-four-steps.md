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

### 1.3 Added measurement, same day (before step 2): what E and D actually GROW in a day

`research/measure_cl1198_rpo_rto.py` section B3 compares the two newest D: copies
(`D:\AMOS-backup\2026-12-10` -> `2026-12-11`) file by file. **E-EVIDENCE-LEDGER grew 29.4 MB across
75 changed files (1 shrank: rewritten whole, not appended); D-DEDUP+EVIDENCE grew 3.3 MB across 13.**
So the irreplaceable day is **about 33 MB of new bytes**, out of about 1.9 GB of files touched (§1.0).
That re-prices O4. An intraday tail-copy of E and D is small. Its breaks (i) to (iv) still stand,
but its cost is no longer unknown.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources, fetched, quoted from FULL TEXT, and graded

Scale (addendum 411): **A** peer-reviewed or a standards body · **B** practitioner, self-published,
selling something (named) · **C** marketing or anecdote · **E** worth pre-registering.

### 2.1 Sources read in full text

| # | Source | Read | Grade |
|---|---|---|---|
| S1 | NIST SP 800-34 Rev. 1, *Contingency Planning Guide for Federal Information Systems* (2010), §3.2 BIA, p. 17 (PDF p. 31). https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-34r1.pdf | full text, by pypdf extraction this session | **A** (standards body) |
| S2 | Google, *Site Reliability Engineering*, ch. 26 "Data Integrity: What You Read Is What You Wrote". https://sre.google/sre-book/data-integrity/ | full HTML (research-leg) | **B**: practitioner's own book; Google sells cloud |
| S3 | Redgate Simple Talk, "Why disaster recovery takes longer than your RTO". https://www.red-gate.com/simple-talk/?p=113401 | through a summarising fetch | **B**: sells Redgate Monitor. **The source arguing the other way on how RTO is measured** |
| S4 | Veeam, "What is the 3-2-1 backup rule". https://www.veeam.com/blog/what-is-3-2-1-backup-rule.html | through a summarising fetch | **B**: sells backup software. **Argues the other way on declaring an RPO at all without an off-site copy** |
| S5 | Backblaze, "The 3-2-1 backup strategy". https://www.backblaze.com/blog/the-3-2-1-backup-strategy/ | through a summarising fetch | **B**: sells cloud backup storage. Same counter-reading as S4 |

**S1, quoted.**
- *"The ISCP Coordinator should next analyze the supported mission/business processes and with the
  process owners, leadership and business managers determine the acceptable downtime if a given
  process or **specific system data** were disrupted or otherwise unavailable."*
- *"Maximum Tolerable Downtime (MTD). The MTD represents the total amount of time **the system
  owner/authorizing official is willing to accept**..."*
- *"Recovery Time Objective (RTO). RTO defines the maximum amount of time that a system resource can
  remain unavailable before there is an unacceptable impact on other system resources, supported
  mission/business processes, and the MTD."*
- *"Recovery Point Objective (RPO). The RPO represents the point in time, prior to a disruption or
  system outage, to which mission/business process data can be recovered (**given the most recent
  backup copy of the data**) after an outage. Unlike RTO, RPO is not considered as part of MTD.
  Rather, it is a factor of how much data loss the mission/business process can tolerate..."*
- *"**When it is not feasible to immediately meet the RTO** and the MTD is inflexible, a Plan of
  Action and Milestone should be initiated to **document the situation** and plan for its
  mitigation."*
- *"...because it takes time to reprocess the data, that additional processing time must be added
  to the RTO..."*

**S2, quoted.** *"No one really wants to make backups; what people really want are restores."* ·
*"how quickly you need to be able to recover from a problem, and how much recent data you can
afford to lose"* · *"addressing a broad range of scenarios at reasonable cost demands a tiered
backup strategy"* · *"you only know that you can recover your recent state if you actually do so"*
· *"Does the recovery process complete in reasonable wall time?"* · *"Prove that data recovery works
with regular exercise, or data recovery won't work."* Scope: written for many sites at Google's
scale; nothing in it addresses a single host.

**S3, quoted (secondary).** *"Real recovery time = detection + response + restore or failover +
application reconnection + validation"* · *"Most RTOs fail because they only count the restore."*

**S4, quoted (secondary).** Veeam: *"Keep at least one copy off-site"*, to *"isolate backup data
from any single point of failure"*. Backblaze: the off-site copy should be *"ideally more than a few
miles away"*. Neither states an RPO figure.

### 2.2 NOT USED

- No source arguing that per-class objectives are overhead for a small system was found. The
  research-leg searched two queries and returned none, so "tiering is overhead" is UNSOURCED and
  not leaned on.
- S3 and S4 were read through a summarising fetch, not as page text. They shape the reading; they
  decide nothing.

### 2.3 What the full texts change against step 1

1. **Who sets the values is settled by S1 (A), and it agrees with the row.** MTD is what *"the
   system owner/authorizing official is willing to accept"*; downtime is determined *"with the
   process owners, leadership"*. The row says *"the owner's calls"*. So a build may carry only
   PROVISIONAL values with their basis, and Hussain rules the numbers. That confirms O3 break (iii);
   it is not a defect of O3.
2. **The granularity is "specific system data" (S1), and S2 says requirements are independent and
   the strategy tiered.** Neither prescribes per-CLASS values, but S1 sets objectives per process
   and per data, not per estate. That weakens O1 and O2's single number. No A source requires our
   ten classes; the CL-167 classes are the existing grain, so using them duplicates nothing.
3. **S1, S2 and S3 agree that a scratch-restore time is not an RTO.** S1's RTO is unavailability
   *of a system resource* against the mission. It explicitly adds *"processing time"* to reprocess
   data. S2 asks whether *"the recovery process"* completes. S3 (B) says counting only the restore
   is the commonest failure. **O2 break (i) is confirmed by an A source: `drill_s` is one term of
   the recovery time, a lower bound, and must never be reported as the RTO.**
4. **S1 says what to do when an objective cannot be met: document the situation.** That is the
   form for the host-loss line, and for an RTO that is unmeasured. It is not a silent gap and not a
   default number. It is a declared, dated state with its owner. Against a host loss, S1's RPO is
   *"given the most recent backup copy"*: no copy survives a host loss, so no recovery point exists.
   The line reads UNBOUNDED, cites 863, and is the item 863's re-opening would change.
5. **S4 (B, sellers of off-site storage) argues that a declared RPO without an off-site copy
   misleads.** That is the counter-reading, and it is the reason the host-loss line must be in the
   SAME table as the on-machine objectives, not in a footnote. A reader who sees "RPO 24 h" must
   see "host loss: UNBOUNDED" beside it. **It does not re-open 863**; it decides only where the
   limit is displayed.
6. **S2's "prove it by exercise" supports O5, the measured return-to-service drill, as the route to
   a measured RTO.** The research-leg grades a full return to service on a second machine as **E**,
   worth pre-registering. That is an off-host act, and it is held with 863.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation with its reason (BEFORE any pre-registration)

### 3.1 Refinements, each from a break in step 1 or a finding in step 2

- **O3 refined (O3′).** It declares an objective per GROUP of the ruled CL-167 classes. It never
  invents a class, and it reports `U-UNCLASSIFIED` as *"no objective: unclassified (n files)"*,
  never defaulted (fixes O3 break (ii); `live_stores` forbids the default). Its PROVISIONAL RPO
  is **26 h for every group, the existing `STALE_HOURS`** (a priori, prod-18 §1.6). It reuses a
  number the estate already holds instead of adding one, so the build moves no number and the
  value stays Hussain's to rule (S1 §2.3 item 1). Its RTO is **UNMEASURED**, a declared, dated
  state with the newest scratch-restore seconds shown beside it as a LOWER BOUND, never as the RTO
  (S1, S2, S3, §2.3 item 3). It has a **host-loss line, UNBOUNDED, citing addendum 863**, in the
  same table as the on-machine figures (S4's counter-reading, §2.3 item 5; S1's "document the
  situation", item 4).
- **Achieved RPO, read from the record, not from the copy's schedule.** For each group, the
  achieved recovery point at NOW is the age of the newest `copy_ok` row, and the worst on record is
  the largest gap between consecutive `copy_ok` rows. Both are read from `runs.jsonl`, with NOW
  passed in (S8). Today every group shares one nightly copy, so every group reads the same. The
  table still carries per-group lines, because O4 or a re-opening of 863 would change one group
  and not the others (O3 break (i) is real, and stated as a limit).
- **O4 is not built.** It tightens only the loss 863 already covers. Its measured cost is now known
  (§1.3, about 33 MB a day) and is offered to Hussain as an option with that figure. Its interval
  N would be a new number in a decision path, and nothing on the stores bases one.
- **O5 is not built.** A return-to-service drill would start loops from a restored tree, and the
  loops include the paper and live order path. That is a kind Hussain kept: the ledger note at
  commit 0766b79b keeps *"Sharia, live-money and ARCH-06 ratification rows still waiting for him"*
  (the same note also carries his "no cap" answer on the timer, which does not bear here). On one
  host it still cannot measure a host loss.
  It is offered as **E, worth pre-registering**, held with 863.

### 3.2 The recommendation, and its reason

**R-CL1198-1 (PROVISIONAL, self-resolved; the values are Hussain's to rule): build O3′.** It is a
writer-free module beside `backup_verdict.py`, `adaptive_apex/governance/recovery_objectives.py`:
- a dated declaration table: group -> ruled classes, RPO hours (provisional 26, basis named), RTO
  state (UNMEASURED), loss scope covered (C: disk loss, corruption, deletion), host loss
  (UNBOUNDED, 863);
- `assess(rows, now, class_bytes=None)`, pure: per group, achieved RPO now and worst-on-record,
  MET or EXCEEDED against the declared RPO, RTO UNMEASURED with its lower bound and the drill it
  came from, the host-loss line, and the unclassified count when the caller supplies a census;
- `tools/recovery_objectives.py`, which prints the table over a tree's record (read-only).

**Reason.** It is the only option that answers the row's question, *"the loss a host failure would
cost is neither bounded nor measured"*, without re-opening 863 and without inventing a number. The
loss a D: copy covers is bounded and measured per group. The loss it does not cover is declared
UNBOUNDED in the same table. The recovery time is declared UNMEASURED instead of being filled by a
scratch-restore figure (R4 clause (c)).

**What it does that the check does not require (R3).** The row's check is "an objective is
declared". This also (1) reads ACHIEVED against DECLARED from the record, so a declared figure the
estate stops meeting is visible; (2) refuses to report any drill's seconds as the RTO; (3) puts
the host loss beside the on-machine figures; (4) refuses to default an unclassified store.

**Break-test, the seven items (addendum 411):**
- Reused holdout: none; nothing is fitted.
- Hindsight labels: none; groups are the CL-167 ruled classes, fixed on 2026-10-12.
- Small N per cell: the cadence record is 45 rows. The claim "max gap 24.0 h" is a description of
  45 nights, not a prediction, and the table re-reads it every run.
- Uncounted trials: one design; O1, O2, O4 and O5 are recorded above.
- Cost differences: none; nothing is copied or sent.
- A settled ruling it re-opens: **none**. 863's LIMIT is displayed, not changed; STALE_HOURS is
  reused, not moved; 863's monthly drill and 905f4bc5's quarterly store drill are read, not altered.
- An existing module it duplicates: `tools/capability_inventory.py --check "recovery objective"`
  -> no module; `--check "rebuild t1_state"` -> no module. `backup_verdict.reading` gives a
  verdict and no objective. `live_stores.classify` is imported, not copied.

### 3.3 What step 4 must be able to overturn

The pre-registration must be able to fail O3′ if, on the real record or a planted one, it (a)
reads MET when a gap exceeded the declared RPO, (b) reports any drill seconds as an RTO, (c) omits
the host-loss line, or (d) puts an unclassified store under any group. If (a) fails on the real
record, the recommendation is wrong as built and is not sent as PROVISIONAL.

## 4. Step 4a — pre-registration (committed before the gate script and before any code)

**Gate:** `scripts/mc_cl1198_recovery_objectives.py`, committed ALONE after this section and before
any code. It runs `adaptive_apex.governance.recovery_objectives.assess` on the real record and on
planted records. **There are no random draws.** The gate is deterministic, so the fixed-and-fresh
seed leg of FIX_DRILL step 13 does not apply, and this says so instead of inventing a seed. No
figure, threshold or policy moves: the RPO is the existing `STALE_HOURS`.

**Inputs, fixed now.** The real record is `data/governance/backup/runs.jsonl` of the live tree,
read at the results commit with its row count and sha256 printed. NOW is that record's newest
`epoch`. The plants are built inside the gate from a 10-row synthetic record at 24.0 h spacing.

**Criteria. Each one is PASS or FAIL, and each says what a FAIL does to R-CL1198-1:**

- **C1, real record.** Every group reads MET both now and worst-on-record against 26 h. Step 1
  measured max gap 24.0 h and newest age 0. *FAIL means the recommendation is wrong as built (§3.3)
  and is not sent PROVISIONAL.*
- **C2, plant RED, one 30 h gap.** Every group's worst-on-record reads EXCEEDED, and the 30 h gap
  is named. *FAIL means the table can read MET over a breach (§3.3 (a)), so no build.*
- **C3, plant RED, newest copy 27 h before NOW.** Every group's now reads EXCEEDED. *FAIL as C2.*
- **C4, GREEN twin of C2, the same record with a 24 h gap.** Every group reads MET on both. *FAIL
  means the table cries wolf, so no build.*
- **C5, failed copy.** A row with `copy_ok` false between two good rows is not a recovery point:
  the gap is read across it (48 h, EXCEEDED). *FAIL means a failed night counts as a copy, so no
  build.*
- **C6, RTO.** With drill rows present, every group's RTO state is `UNMEASURED`. The lower bound is
  the newest `drill_s` or `store_drill_s`, with its stamp, and no output field carrying a number is
  named as an RTO. *FAIL means a scratch restore is reported as the RTO (§3.3 (b)), so no build.*
- **C7, host loss.** The output carries a host-loss line reading `UNBOUNDED` and citing `863`.
  *FAIL means §3.3 (c), so no build.*
- **C8, unclassified.** Given a census with a path that `live_stores.classify` reads as
  `U-UNCLASSIFIED`, the output counts it as unclassified and places it under no group. *FAIL means
  §3.3 (d), so no build.*

**Materiality.** Each criterion is binary and guards one of §3.3's four failure modes, or the real
record. No tolerance is set because none is needed: every figure compared is an hour count read
from the record against 26.

**What is NOT tested, and stays a stated limit:** the recovery time to service (UNMEASURED by
design), a host loss (UNBOUNDED by 863), and whether 26 h is the right value (Hussain's).

## 5. Step 4c — results, against the pre-registration 8e64b812

Gate `scripts/mc_cl1198_recovery_objectives.py`, committed alone at 333665cd, unedited since. It was
run on 2026-12-11 against `adaptive_apex/governance/recovery_objectives.py` as written for the build
(uncommitted at this commit; it lands under the provisional claim). Output:
`research/R-CL1198-gate.out.txt`, exit 0. Real record: the live tree's
`data/governance/backup/runs.jsonl`, 45 rows, sha256
`c84ed28ef8048ae8fb79f35bf504f7c9493133c4c3b39fded8c08c98fc5a1124`, NOW 1796967002.

| Criterion | Result | Reading |
|---|---|---|
| C1 real record | **PASS** | every group: now 0.0 h MET, worst 24.0 h MET, against 26 h |
| C2 one 30 h gap | **PASS** | worst 30.0 h EXCEEDED, every group |
| C3 newest copy 27 h old | **PASS** | now EXCEEDED, every group |
| C4 GREEN twin, 24 h | **PASS** | MET on both, every group |
| C5 failed copy | **PASS** | the gap is read across the failed night: 48.0 h EXCEEDED |
| C6 RTO | **PASS** | on the PLANTED record (drills 13.74, 12.54, 36.41 s; the last is newest): UNMEASURED, lower bound 36.41 s from the newest drill row, no numeric RTO field. On the real record the lower bound is 12.54 s (below) |
| C7 host loss | **PASS** | UNBOUNDED, cites 863, in the rendered table |
| C8 unclassified | **PASS** | the probe path is counted as unclassified and sits under no group |

**What the results do to R-CL1198-1 (§3.3 applied as written):** none of the four failure modes
occurs and C1 holds on the real record, so the recommendation stands and is built PROVISIONAL. On
the real record the RTO lower bound reads 12.54 s (2026-12-02 `store_drill_s`, the newest drill
row). That is a lower bound and nothing more, as declared.

**Asked of Hussain (one at a time, through amos-assistant):** R-CL1198-1, the values: the RPO per
group (provisional 26 h for every group), and whether the RTO stays declared UNMEASURED. The
options he can take with them: O4 (an intraday tail-copy of E and D, measured at about 33 MB a day,
§1.3) and O5 (a return-to-service drill, E, held with 863). Separately, amos-assistant has queued
his question on re-opening 863.
