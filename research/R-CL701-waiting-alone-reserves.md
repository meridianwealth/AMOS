# R-CL701 — a WAITING ALONE claim reserves nothing (F91)

Session A2, worktree wt-A2, 2026-11-13. Handed by amos-assistant on
Hussain's "yes" (F91, vault 7a41a143, repo 64e3ae8c); the design was sent by
A10, who logged the row.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/fold_claims.py`
`decide`, at HEAD 0d9c6f43: *"for hk, h in st.active.items(): ... if alone or
h.alone or overlap(union, h.units): holders.append(list(hk))"*. A WAITING
claim lives in `st.waiting`, never in `st.active`, so it is never a holder.

1. **Our own cached data.** The live claims ledger
   (`data/governance/fold_claims/claims.jsonl`, 2,539 rows read-only on
   2026-11-13) answers: 21 claims were granted to a NEW claimant while A5's
   F21-GOVERNANCE-TOOLING alone claim was waiting (rows 2088 to 2281,
   2026-11-12 and 2026-11-13), and that alone claim YIELDED three times
   (rows 2370, 2371, 2376). Measured below.
2. **The failing thing's own docstring.** `decide`: *"granted when nothing
   else holds an overlapping unit; otherwise it WAITS on the holders"*. It
   speaks of holders only. The module docstring's deadlock rule (*"wait only
   on a holder that is not itself waiting"*) was built for incremental
   EXTENSION (`research/R-WAVE-CLAIMS.md`) and is silent on queue order.
3. **Provenance and its scope.** `alone` comes from `tools/fold_clusters.py`'s
   cluster map (*"[F21 alone]"*, R-WAVE-CLAIMS section 49); its scope is "this
   build excludes every other". Nothing scopes it to ACTIVE only: the
   docstring's silence is not a declared gap (clause b).
4. **Who consumes the value.** `tools/fold_claim.py` (claim and status),
   `dispatcher.forecast` (copies `waiting` and calls `decide`),
   `handoff_check` (reads `waiting[...]["want"]`). None reads a reservation.
5. **The store of what happened.** Step 1's ledger: the defect claim SURVIVES.
6. **The ledger.** The vault row (open-items line 1295) records the same two
   episodes from the assistant's side. No disposition other than the hand.

Answered at step 1 and confirmed at 5: a real defect.

## Differential

- **(a) The claim side: `decide` ignores a waiting alone claim.** Predicts
  grants to claimants with no prior holding while the alone claim waits,
  INCLUDING sessions told to release and re-claim. The replay shows 21 such
  grants, among them A9, A6 and A10 re-claiming on 2026-11-13 (rows
  2278-2281), exactly the instructed release-and-re-claim.
- **(b) The dispatcher side: new hands handed while an alone cluster builds
  (CL-670, F160).** Predicts new clusters starting; it does not predict a
  RE-claim of the same cluster being granted. Rows 2281 (A10/F172 re-claimed)
  and 2278-2279 are re-claims, so (b) cannot be the whole gap. Both are real;
  (b) is A10's row and not built here.
- **(c) The alone claimant's own YIELD.** When an active holder in the way is
  itself waiting (extending), the alone claimant YIELDS, and a yield row pops
  it from `waiting`: it then holds no place at all. Rows 2370-2376. This is
  the same gap by a second door: a fix to (a) alone would leave it.

## Gap (R3)

**Missing:** a place in the queue for an ALONE claim that is waiting. **Today,
in its absence:** every new claimant that does not overlap an ACTIVE holder is
granted, so an alone claim waits until, by chance, the estate is empty at the
moment it polls; and when a holder in its way is extending, it yields and
loses even the record of having waited.

**What the mechanism does that the check does not require:** it orders
waiting alone claims among THEMSELVES by their first wait row (`seq`, kept
across re-waits), so two alone claims never reserve against each other once
the holder leaves (a deadlock the naive reservation would create); and it
writes `alone` onto wait rows and re-writes an old unmarked wait on its next
poll, so the reservation exists on the record, not only in memory.

## Classification

Governance tooling: who may edit which file. Not money, a venue order, the
universe or compliance; no §51 or §46.3 amendment; no append-only rewrite (the
claims ledger gains a field on new rows; old rows read as before); no external
send; no new number in a decision path (the claim route is not a trading
decision path). Inside the delegation interval.

## Pre-mortem

Assume it failed in a month. Why?

1. **A dead waiting alone claim blocks the estate.** A session waits alone,
   then is cleared or crashes without releasing: every new claim WAITS
   behind it forever. Before CL-701 the same dead wait cost nothing.
   Measured exposure: 230 wait episodes on the live ledger, 0 still open,
   224 closed the same day, the longest 3 days. Mitigation in the build:
   `fold_claim.py status` now prints `[ALONE: reserves against every new
   claim, CL-701]` on the waiting line, so the blocker is named; `release`
   already works on a waiting key. The dead-holder sweep
   (`fix_loop.py dead-holders`) is the route for a gone session. LIMIT.
2. **Non-alone work slows.** The reservation drains the estate for the alone
   claim. Measured in the simulation (below): the mean wait of a non-alone
   task rises. Reported, not hidden.
3. **A session polls its wait with a different `alone` flag.** `fold_claim.py`
   sets `alone` from the cluster map automatically, so the flag is stable.
4. **The dispatcher forecast copies `waiting` without `seq`.** It copies the
   dicts whole (`dict(claims_state.waiting)`), so `seq` and `alone` travel.

## Research (graded)

| # | Source | Grade | Finding | Use |
|---|---|---|---|---|
| 1 | Courtois, Heymans & Parnas, "Concurrent control with readers and writers", CACM 14(10), 1971, doi 10.1145/362759.362813 | A | the SECOND readers-writers solution: once a writer is waiting, no NEW reader may start; readers already in finish. It prevents writer starvation, at the readers' cost | the alone claim is the writer: a NEW claimant waits behind it, an active holder finishes. The design is this solution |
| 2 | the same paper, its first solution, and Hoare, "Monitors", CACM 17(10), 1974 | A | ARGUES THE OTHER WAY: writer priority can starve READERS; Hoare's monitor alternates batches for fairness | the cost to non-alone work is real; measured below. Alone claims are rare (9 of 1,496 claim rows), so a reader-starvation regime is not reachable on our mix; stated as a limit |
| 3 | Gray & Reuter, *Transaction Processing: Concepts and Techniques*, 1993, ch. 7-8 (lock manager: granted group, FIFO wait queue, conversions) | A (the standard text; the design every lock manager since follows) | a new request compatible with the granted group but not with a WAITING request queues behind it (FIFO, to prevent starvation); a CONVERSION by a holder is served before new requests, because making a holder wait behind a request that waits on it is a deadlock | the extension exemption is the conversion rule; the alone reservation is the FIFO rule, applied to alone requests only |
| 4 | Coffman, Elphick & Shoshani, "System Deadlocks", ACM Computing Surveys 3(2), 1971 | A | deadlock needs circular wait | a reservation binds only claimants holding nothing, and nothing waits on a key that holds nothing: no cycle passes through it. Hence the alone claimant holding nothing may WAIT where the yield rule would release it |

No B or C source was leaned on.

## Reconciliation

- **Code** ran a holders-only grant: no queue. **Vault** (open-items 1295,
  Hussain's "yes" to A10's design) intends an alone claim to be granted once
  its holders finish. **Research** (1, 3) is the second readers-writers / FIFO
  lock-queue rule. Code and vault disagree because of an **unbuilt intent**:
  `alone` was built (R-WAVE-CLAIMS) for exclusion while HELD, never for
  priority while WAITING.
- A10's design said a new claimant meeting a waiting alone claim would YIELD
  under the deadlock rule. Read against the code: the yield test runs over
  ACTIVE holders that are themselves waiting, and a reservation is not an
  active holder, so a reserved claimant WAITS. The yield that does bite is the
  alone claimant's own (Differential c), and research 4 says waiting is safe
  there. Built that way; the twin test keeps the yield for a holder that
  extends.

## Measured on this tree

Derived from data: the live claims ledger, read-only, through
`scripts/mc_cl701_waiting_alone.py --replay`. 2,539 rows; 1,496 claim, 733
release, 285 wait, 25 yield. 9 claim rows carry `alone`, all on
F21-GOVERNANCE-TOOLING (three sessions). 0 wait rows carry `alone` (the field
did not exist). 21 grants to a NEW claimant while an alone claim waited, all
past A5/F21, rows 2088-2281. 3 yields by an alone claim (2370, 2371, 2376).
230 wait episodes: 0 still open; 224 closed the same day, 5 the next, 1
after 3 days; median 3 ledger rows.

## Simulation

`scripts/mc_cl701_waiting_alone.py`, clauses W1-W4 pre-registered in its
docstring before the first full run, R24 declared; plant = `decide` as at HEAD
0d9c6f43, on the same `claim`/`release`/`fold` path.

| Run | W1 stalled | W2 overtakes | W3 unsafe | alone wait (se) | non-alone wait (se) | W4 paired diff (se, worlds) |
|---|---|---|---|---|---|---|
| fixed 701+702, 400 worlds each, SHIPPED | 0 | 0 | 0 | 5.18 (0.08), n 2,405 | 5.20 (0.06), n 9,321 | 2.92 (0.14), 749 |
| same, PLANT (HEAD decide) | 0 | **3,814 (RED)** | 0 | 8.25 (0.17) | 3.44 (0.05) | |
| fresh 739933, 400 worlds, SHIPPED | 0 | 0 | 0 | 5.28 (0.12), n 1,227 | 5.20 (0.08), n 4,905 | 3.06 (0.19), 377 |
| same, PLANT | 0 | **2,003 (RED)** | 0 | 8.57 (0.24) | 3.56 (0.07) | |

Every gated clause holds on both; W4's difference is about 21 and 16
standard errors. The cost, reported not gated: a non-alone task waits about
1.7 ticks longer (3.44 to 5.20), about 50%, in worlds where one task in five
is alone; on the live mix (9 alone claim rows of 1,496) the alone share is
under 1%, so the live cost is far smaller. A 60-world smoke run before the gate read: shipped 0 stalls, 0 overtakes, 0
unsafe pairs; alone wait 5.59 ticks (se 0.22) shipped against 8.56 (se 0.45)
under the plant, paired difference 2.85 (se 0.36); non-alone wait 5.33 (se
0.16) shipped against 3.48 (se 0.13). The smoke run is not the gate.

Scenario coverage against the research: writer starvation (1) is W2 and W4;
reader starvation (2) is the reported non-alone wait; conversion before new
requests (3) is the extension in every world (probability 0.3 per task) and
W1; circular wait (4) is W1.

## Break test (before adopting)

- **Reused holdout:** the live-ledger replay is the incident the design was
  written from; it is evidence of the gap, not of the fix. The fix's evidence
  is the seeded worlds, which the design never saw.
- **Hindsight labels:** "new claimant" is computed by the same fold the code
  uses, not assigned after the fact.
- **Small N per cell:** 9 alone claim rows ever, one cluster. The live
  evidence is one long episode; the worlds carry 300+ alone tasks per run.
- **Uncounted trials:** the 60-world smoke run, then the registered run. Two.
- **Cost differences:** the non-alone wait rises (reported above). It is the
  price research 1 names; alone claims are rare.
- **A settled ruling it re-opens:** none. The deadlock rule (R-WAVE-CLAIMS)
  stands for every holder that extends; the CL-437 append-record rule and the
  CL-640 name key are untouched.
- **An existing module it duplicates:** none. `capability_inventory --check
  reservation` and `--check "waiting alone"` find only this build's script.

**Agreement:** code, vault and research agree that an alone claim must hold a
place while it waits, and that a holder extending its own claim must not be
bound by that place; they DISAGREE on the cost: the research says writer
priority can starve readers, and the simulation measures a slower non-alone
queue. The cost is carried as a limit, not hidden.

## Limits

1. A dead waiting alone claim blocks every new claim until released
   (pre-mortem 1). Named in `status`; released by `release` or the
   dead-holder sweep.
2. Only ALONE waits reserve. An ordinary waiting claim still reserves nothing,
   so a later non-overlapping claim can be granted ahead of an earlier
   ordinary waiter on a different unit (unchanged; not this row).
3. A wait row written before CL-701 carries no `alone`: it reserves only once
   its claimant polls again (pinned by
   `test_the_wait_row_records_alone_and_an_old_unmarked_wait_is_rewritten`).
4. The dispatcher half (no new hand while an alone cluster builds) is CL-670,
   A10's, not built here.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Courtois, Heymans & Parnas, "Concurrent control with readers and writers", CACM 14(10), 1971, doi 10.1145/362759.362813 (line 103) |
| A | the same paper, its first solution, and Hoare, "Monitors", CACM 17(10), 1974 (line 104) |
| A | Gray & Reuter, *Transaction Processing: Concepts and Techniques*, 1993, ch. 7-8 (lock manager: granted group, FIFO wait queue, conversions) (line 105) |
| A | Coffman, Elphick & Shoshani, "System Deadlocks", ACM Computing Surveys 3(2), 1971 (line 106) |
