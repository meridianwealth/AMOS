# R-I58 (CL-108) — the fix loop read a ROW from every receipt of its CLASS

*Research, break tests, simulation and build, 2026-10-06, under Hussain's
standing instruction for health-checker upgrades. Found by the I54 blind
reads (ledger addendum 598): two readers, from the store and the ruling
perspectives, independently.*

## 1. Route — the claim, with its file and quote (R4)

`adaptive_apex/health/fix_loop.py` `_matches`: *"return any(qid == w or
qid.startswith(w + ".") for w in wanted)"*. A CAPABILITY finding records
*"question_ids=[f"CAP.{gap_class}"]"* (`adaptive_apex/health/capability.py`
`capability_finding`) while its receipt is *"f"CAP.{g}.{cap.name[:40]}""*.
R4 step 1, our own data: 57 of 74 live rows matched the ledger by prefix
only; on 2026-10-06 forty `CAP.G8.*` receipts of OTHER modules kept every G8
row FIRING. Step 2, the module's docstring: `condition_key` was written for
dated finding ids. Step 6: `adaptive_apex/health/finding.py`
`stable_finding_id` ("keyed on the DEFECT") replaced them on 2026-09-26, and
the fix loop's key was never updated.

## 2. Gap

**Missing:** a row-level reading of a row's OWN receipts, and one identity
for a condition however its finding was filed. **What runs today:** a cleared
CAPABILITY row can never close (five cleared on 2026-09-10 and stayed OPEN);
one defect filed under a dated and a stable id is TWO rows (ten pairs); and
the 22 known-opportunity replay misses — filed under their stage class,
receipted per opportunity — were never opened at all.

## 3. Differential

(a) The producers file the wrong question (the readers' reading: fix
`capability.py`); (b) the consumer compares the wrong things (fix the loop);
(c) both. Measured: three producers share the class-versus-item shape —
`capability.py`, `spec_requirements.py` and `opportunity_replay.py` — and the
class question is consumed elsewhere (`receipt_findings`, the closure chain,
the register's derived rows). Fixing one producer leaves two; changing the
finding's question changes what three other consumers key on. (b) is the
locus: the comparison is the fix loop's, and the join that is exact — the
finding id every per-item receipt already carries — is available to it.
**This disagrees with both readers' locus**, recorded as such; their class
and diagnosis stand.

## 4. Pre-mortem

The fix failed in a month — why? (1) It read the ABSENCE of a receipt as
GREEN on a night the producer crashed, and closed a real gap — the dangerous
direction. (2) It closed spec requirements that are genuinely absent, on
history from before they had any receipt of their own. (3) Merging the
duplicate rows lost a reader's or an agent's event. Each is a break test.

## 5. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Reiter, *On Closed World Data Bases*, in Gallaire & Minker (eds.), Logic and Data Bases, Plenum 1978 | absence implies negation ONLY over a complete record — the condition for reading a missing receipt as GREEN, hence the roster's completion heartbeat |
| A | Julisch, *Clustering Intrusion Detection Alarms to Support Root Cause Analysis*, ACM TISSEC 6(4), 2003 | alarms are attributed to a root cause by their specific attributes; generalised (coarser) keys are for triage |
| A (contrary) | the same paper's own result: generalisation cut the alarm load by 87% | coarse keys are VALUABLE — for grouping. Applied: the class question stays the finding's and the register's grouping; it is just never the key that decides whether one row fires or closes |
| B | Prometheus Alertmanager documentation (`Fingerprint()` "returns a unique hash for the alert"); Beyer et al., *The Site Reliability Workbook* (2018) — vendor / practitioner, cited by `finding.py` itself | an alert's identity is its label set, never the time it fired; resolution is per alert |
| D | the live stores, 2026-10-06 | 57 of 74 rows prefix-only; 10 duplicate pairs; 22 replay conditions never opened |
| D | `scripts/mc_fix_loop_detector.py` | the old and new readings on generated ledgers with crash nights |

## 6. Reconciliation

Code: the loop compares a class to items by prefix and keys conditions on a
format the estate retired. Vault: the fix-loop design (R-F2F, addendum 582)
says the checker closes a row when ITS detector reads GREEN three run days.
Research: identity is the specific key; absence is evidence only over a
complete record. The reconciled build reads each row from its own receipts,
by finding id, and lets absence count only where the producer's roster is
provably complete that night.

## 7. Classification

Inside the delegation interval: the health checker's own fix loop. No money,
no order, no number in a decision path (`QUIET_DAYS` unchanged).

## 8. Break tests, in the order they bit

1. **The first plant MISSED.** With one condition per class the old reading
   still closed nothing — because a roster writes nothing for a cleared
   condition and the old reading never read an absence as GREEN. The bug had
   TWO causes, not one; the plant was corrected to the world where the old
   reading IS right (class-keyed receipts with explicit GREENs), and goes RED.
2. **Absence on a crash night** reads UNMEASURED, never GREEN — pinned
   (`test_absence_is_green_only_on_a_night_the_roster_completed`).
3. **Spec requirements before their per-item receipts:** GREEN-by-absence
   starts only from the first night the roster carried finding-id receipts;
   the live replay leaves all ten spec rows reading NOTHING (never quiet),
   pinned (`test_no_roster_history_means_absence_proves_nothing`).
   `spec_requirements.py` now writes one receipt per ABSENT requirement,
   after its aggregate, which stays first and is the roster's heartbeat.
4. **A GREEN without a finding id** (the replay producer's) counts for the
   item whose question the row's own receipts carry — learned, not guessed.
5. **A receipt carrying ANOTHER condition's finding id** never counts, even
   on an exact question match.
6. **The duplicate merge:** both twins carry instance 1; the fold keeps one
   row, and a legacy id given to the CLI, `agent_event` or `reader_event`
   lands on the canonical row (the existing tests now exercise that path).
7. **The queue file's folder** existed only as a side effect of an event
   append; a quiet night raised. Fixed in the writer.

**Checked before adopting:** no holdout; no hindsight label; N stated; no
uncounted trial; no cost change; settled rulings — the fix-loop design served
(R-F2F), `QUIET_DAYS` unchanged; no duplicate module.

## 9. Simulation — `scripts/mc_fix_loop_detector.py` (R24; both plants RED)

200 ledgers × 30 nights × 8 conditions per class, roster and explicit
producers, a roster crash about one night in twelve (a priori), seed
20261006:

| reader | cleared conditions closed | still-firing conditions closed (false) | firing conditions read FIRING |
|---|---|---|---|
| PREFIX (what ran) | **0.00** | 0.00 | 0.48 |
| **OWN (this build)** | **0.99** | **0.00** | 0.98 |

With no heartbeat the roster conditions close at none and none falsely
(plant RED); with class-keyed receipts the two readings agree (plant RED).

## 10. Result on the estate (dry run, 2026-10-06)

The five rows the blind readers called false alarms close; the ten duplicate
pairs fold to one row each (74 → 64 before tonight's opens); the 22
known-opportunity misses open for the first time; no spec requirement closes
on history. `tests/test_fix_loop.py` +5 and `tests/test_health_spec_requirements.py`
+1, two-way.

**Agreement:** the three legs agree. The literature (A) keys an alarm on its
specific attributes and allows absence as evidence only over a complete
record — and, contrary, values coarse keys for triage, which the build keeps
for grouping; the live stores show 57 of 74 rows read through their class
and 22 real conditions never seen; the simulation shows cleared conditions
closing at 0.99 against 0.00 with no false close. **Where they disagree, the
finding:** the readers placed the fix in the producer; the record shows three
producers and several consumers sharing the class question, so the fix is in
the one place that compares — and the first plant's miss showed the old
reading had a second defect neither reader named.
