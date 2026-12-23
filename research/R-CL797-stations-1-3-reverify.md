# R-CL797 — stations 1 to 3, re-verified 2026-12-23 (F85-US-REALTIME-ENTITLEMENT hand #14, session A6)

Session A6, worktree wt-A6, HEAD 7f87dc839. Hand: dispatched from batch B-2026-12-22c
(Hussain, 2026-12-22: "do"), RESEARCH ONLY to station 3 of `05-build/fault-build-order.md`
(re-verify, cluster, rank). Build method invoked at hand start (addendum 411). Nothing built,
no claim taken, no ruling re-asked (R2): CL-797 is RULED, R-CL797-1, ledger addendum 1612,
Hussain *"recommendation taken for 1"* — E2-3 stays OPEN on three named absences, no build.

Research already on record and read first (not repeated here): `research/R-F85-entitlement-and-what-waits-on-it.md`
(A9), `research/R-CL286-entitlement-reader.md` (A14), `research/R-F85-four-steps-CL286-3-CL797-1.md` (A14, the
four steps behind R-CL797-1), `research/R-CL1044-1-e2-3-instrument-four-steps.md` and
`research/R-CL1455-1-e2-3-oracle-direction-four-steps.md` (A2). Station 3 owes no literature leg;
the graded sources for this row are in those notes.

## Station 1 — RE-VERIFY (R4 steps 1-6, run today)

The row (vault `05-build/open-items.md`, CL-797): *"E2-3 cannot score: there is no matched-venue intraday
equity quote. Ruled to stay open on a stated absence."* Ruling 1612 restated the absence as three.
Each was measured today, 2026-12-23 ~23:30Z, on the live tree's stores (read only) and this tree's code.

| # | Absence named by R-CL797-1 (addendum 1612) | Measured today | Outcome |
|---|---|---|---|
| 1 | a realtime matched-venue record in OPEN, MID and CLOSE | `data/health/us_entitlement_probe.jsonl`: 4 rows, 2026-12-10, 12-11, 12-18, 12-21, every one SPY.US conid 756733, grade `DP`, two-sided, verdict `DELAYED`. `data/forward/ibkr_session.jsonl`: last AUTHENTICATED 2026-12-22T05:11:10Z, NOT_AUTHENTICATED 401 at 2026-12-23T23:24:52Z. `data/health/ibkr_quote_spreads.jsonl` unchanged since 2026-10-20 (21 rows; every US row counted 0, grades delayed / not reported). | **LIVE** (unchanged). CL-286 sits in F350-IBKR-US-FEED-ENTITLEMENT (addendum 1798), parked on his feed act; R-CL286-3 not ruled (addendum 1612: IBKR support ticket open). |
| 2 | a registry time-of-day dimension | `adaptive_apex/execution/cost_registry.py:986` `resolve(..., as_of_timestamp: date, ...)`: a DATE, no hour or session argument. `run_scenario("E2-3")` today: both UTC_10 and UTC_22 resolve `cost_resolved_bps=80.0`, schedule `KRAKEN_BTC_USD_SPOT_TAKER@1`, oracle `passed=False, failure_class=3`. `execution/intraday_spread_profile.py` exists (the inventory finds it) and says of itself it is *"a measurement record and deliberately not a pricing input"* — a seam (S5), not an absence. | **LIVE** (unchanged). |
| 3 | CL-1044, the harness instrument | Built PROVISIONAL under addendum 1799 (`tests/test_cl1044_e2_3_satisfiable.py`); R-CL1044-1 RULED by Hussain 2026-12-23 (addenda 1923-1926, *"yes to all provisionals which have been through th four step method"*): no §46.3 repair, E2-3's FAIL stands as a true verdict, and the oracle CAN pass on its run instrument. Run today: that file plus `tests/test_scenario_results_apex.py`, 58 collected, 58 passed. | **CLOSED-BY addendum 1799, confirmed by 1923-1926.** |
| 3' | (new since 1612) CL-1455's §51 amendment | R-CL1455-1 RULED by Hussain 2026-12-22 (addendum 1863, *"yes"*): E4, no §51 amendment now; the amendment is a PRECONDITION of any time-of-day cost, held by the tripwire `test_tripwire_e2_3_hours_resolve_one_cost_until_cl1455_is_ruled` (green today, inside the 58). | **A new precondition**, ruled. |

**Station 1 outcome: RESTATED.** Absence 3 is closed (CL-1044 ruled, built). In its place stands a
ruled precondition that did not exist when 1612 was given: CL-1455's §51 amendment (oracle direction,
and hours taken from a matched-venue quoted spread observing the compared hours on the same days,
across more than one regime — R-CL1455-1 §3.2, §4.1). So CL-797 today waits on **(1) the realtime
record (F350 / CL-286, his act), (2) the registry time-of-day dimension (a new number in a decision
path), and (3') the CL-1455 §51 amendment**, and (2) may not be built before (3') by ruling 1863.

This restates the WORDING of 1612's third absence, not its disposition: E2-3 stays OPEN, no build,
exactly as ruled. A2 put the answer to absence 3 to Hussain as a proposed dated note (addendum 1799,
"PUT TO HIM, not applied"); I found no record that the note itself was applied to the vault row, and
I do not apply it either (it edits the cell of a settled ruling). It is surfaced to amos-assistant.

R4 clause (c) check: the probe's DELAYED rows are a measurement (the venue's own grade), not a
declared gap, so absence 1 is measured-absent, not "unmeasured". No contradiction between owners
found (clause a): the vault cell, ruling 1612, the harness's own `why_it_fails` text and today's run
agree that both hours resolve one 80 bp cost.

## Station 2 — CLUSTER by mechanism

F85's rows in `tools/fold_clusters.py:1217` are 711, 741, 797, 1044, 1455; its mechanism text names the
entitlement (*"the IBKR account carries no US realtime market-data entitlement..."*), which since
addendum 1798 is CL-286's and lives in F350. CL-797's Where cell is `adaptive_apex/scenarios/apex_harness.py`
and its gap is E2-3 not scoring. Of its three restated absences only (1) is the entitlement; (2) is the
cost registry and (3') is a §51 amendment.

Finding, not acted on: **CL-797 is the last open row of a cluster whose mechanism now belongs to another
cluster.** By station 2's own rule (owner module + gap), CL-797 is an E2-3 / cost-registry row that
DEPENDS on F350 rather than a member of the entitlement mechanism. A move (to its own cluster, or to
F350 with a waits-on) is a door act through `fault_intake` and the board; it is proposed to
amos-assistant here, not done, because this hand is research only and the move changes what the
dispatcher hands.

## Station 3 — RANK

- Constraint: not on the money path (a scenario's score; no venue order, no cost a strategy is charged today).
- Frees: register row **Y03 `M14-E23`** (`tools/register_order.py --freed`: *"Y03 M14-E23 [engineering/tier 2/m14-stage-1]"*).
- Detection: seen — E2-3 is recorded FAIL class 3 in the scenario run, and the CL-1455 tripwire turns red on the first hour-varying cost.
- **Tier 2, a priori** (frees a register row). Blocked on, in order: F350-IBKR-US-FEED-ENTITLEMENT (Hussain's feed act / R-CL286-3), then CL-1455's §51 amendment (ruled precondition, addendum 1863), then the registry dimension (a new number in a decision path: delegation-interval STOP, FIX_DRILL step 6).

Nothing here is buildable by engineering today. The next act on CL-797 is his (the feed), and the one
after it is a §51 amendment with its own evidence.

## Graded leg

Station 3 owes no literature leg (station 5 does). The sources behind this row were graded and read in
full by the parent notes' authors; none was re-read this session, so none is carried over as used here.

**Graded leg: none read in full**

| Grade | # | Source | Used |
|---|---|---|---|
| B | S1 | the 6509 market-data-availability legend as an open-source IBKR client copies it (graded B in `research/R-F85-four-steps-CL286-3-CL797-1.md` row S1; the client sells nothing, the copy is second-hand of IBKR's) | NOT USED here (not re-read this session); today's grade `DP` is read from our own probe store |
| A | U1' | the hour-of-day spread effects change size with the regime (graded A in `research/R-CL1455-1-e2-3-oracle-direction-four-steps.md` row U1'; argues against fixing hours from one period) | NOT USED here (not re-read this session); cited only as the basis ruling 1863 already stands on |

**Simulation leg (planted run):** tests/test_cl1044_e2_3_satisfiable.py

Run today on HEAD 7f87dc839 beside `tests/test_scenario_results_apex.py` (which carries the CL-1455
tripwire and its plant): 58 collected, 58 passed. No figure, threshold or policy moves in this note, so
no `scripts/mc_*` gate is owed. The run shows the oracle's GREEN twin passing and its flat-cost plant
failing class 3, the verdict `run_scenario("E2-3")` returned today.

**Agreement:** the three legs agree. Code (today's `run_scenario("E2-3")`: 80 bp at both hours, FAIL class
3; `resolve()` takes a date), the record (ruling 1612 and the vault cell: OPEN, no build; rulings 1863 and
1923-1926 on CL-1455 and CL-1044) and the stores (the probe's four DELAYED rows, the session store's
401 today) say the same thing. The one disagreement is of WORDING, not of state: 1612's third absence
names CL-1044, which the record has since closed, and the record's newer precondition (CL-1455's §51
amendment) is not yet in CL-797's cell.

## For amos-assistant

1. CL-797 re-verified: RESTATED (absence 3 closed by 1799 / 1923-1926; CL-1455's amendment now a ruled precondition). Disposition unchanged: OPEN, no build.
2. Proposed: move CL-797 out of F85 (its mechanism now lives in F350) — or park F85 `--waits-on` F350; recommend the park, since the move gains nothing until F350 moves.
3. A2's proposed dated note on 1612's absence 3 (addendum 1799) appears not applied to the vault cell; this note's station-1 table is the measured basis if it is.

RULINGS: none asked. FILES: this note only.
