# R-CL1137 — a tripwire on the router's unread credits, in place of a reader (F283 / CL-1137, session A2, 2026-12-23)

Hand: F283-ROUTER-MATURATION-UNREACHABLE #6, dispatched to A2 on 2026-12-23 from batch B-2026-12-22c
(Hussain, "do"). CL-1137 was the only open row. amos-assistant routed it on 2026-12-23 (A2's
message 076128c3, its answer the same hour), verbatim: "go with the tripwire. Build it (a health
question or test that turns red when matured outcomes per group reach the e4 informing count, about 13
per patch, derived from gate 2's world, grade D, CL-1455 precedent), close CL-1137 "as studied" citing
1733, 1775 and the tripwire, then submit F283's close." This note re-opens nothing in
`research/R-CL1134-router-maturation-legs.md`. Its sections 5 to 8 are the research this build stands on,
and they are not repeated here.

## Route (R4)

The claim: **no decision reads a matured router credit**. Its file is
`adaptive_apex/prospecting/boundary_learning.py`, where the only write is
`with open_append(out_dir / "router_credits.jsonl", "a", encoding="utf-8") as fh:`, and nothing in
`adaptive_apex/`, `scripts/` or `tools/` reads that store back (CL-1137's cell, measured 2026-12-09).

- **Step 5, the store.** The live tree's `data/prospecting/router_credits.jsonl` was read on 2026-12-23.
  It holds ONE row, `boundary_on` 2026-10-01, with `credits` {}. `data/prospecting/maturation_legs.json`
  does not exist: no boundary has run since F283's builds (85ff6479, 2026-12-11), and the running
  release r20261207-0ba5bb7 predates them. The next quarterly boundary is 2027-01-01.
- **Step 6, the ledger.** Addendum 1733 dropped the reader by its pre-registered criterion (e).
  Addendum 1775 recorded the finding as amos-assistant directed: "the gate dropping every reader IS the
  finding". Addendum 1926 RULED R-CL1134-1, which includes the 2.2-3 year window at the ratified target.
- Step 6 answered the claim. The claim stands, and so does the finding that no reader should be built yet.

## Differential

- (A) **A reader is missing.** Rejected by the record. Two rounds found that no form passes (e)
  (note sections 5 and 8), and R3 forbids building again on the same reading.
- (B) **What is missing is any mechanism that notices when a reader becomes worth building.** Today the
  only thing that says "build the reader once the data can carry it" is the word OPEN in a register
  cell. Matured credits would keep accruing, unread, and nothing would tell anyone.
- What separates them: the finding's binding quantity is matured outcomes per group (note section 6,
  e4). That is a quantity on the store, so it can be watched. **(B) is the gap this build closes.**
  (A) stays the finding.

## Gap (R3)

What is missing: a check that reads the credit store and says when a group holds enough matured outcomes
for a reader to inform a decision. What the system does today in its absence: nothing. Credits accrue
unread, and the deferral lives only in an OPEN register cell, which no loop reads.

## Classification

This is not money, a venue order, the universe, compliance, a §51 or §46.3 amendment, an append-only
rewrite or an external send. The count 13 is a **health trigger**: it re-opens research. It is not a
number in a trading or targeting decision path. Nothing about criterion (e) is changed (R3).

## Pre-mortem

Assume the tripwire failed within a month. The possible reasons, and the answer to each:
- **It tripped on repeats.** `recorded_outcomes` routes every MATURED strategy again at each later
  boundary, so summing `n_outcomes` over rows double-counts. The answer is to count distinct
  strategy ids. This is pinned by a test.
- **It read an absent store as a measured zero.** Absence is answered quiet WITH its reason. Pinned.
- **It never runs.** It is a live-lane test, declared in `tests/live_state_tests.json`, so it runs in
  every live-lane read and in the nightly full suite.
- **13 is wrong for the estate's sparser world.** This is stated as a limit. The tripwire only
  re-opens research, and the reader's own gate still decides.

## Research

No new source was read for this build. The count rests on A13's own simulation (grade D), and the
literature that explains it is graded in the parent note's section 7, which is not re-read or re-graded
here (a source is never carried over unread).

**Graded leg: none read in full**

| Grade | # | Source | Used |
|---|---|---|---|
| A | T1 | Goldstein and Spiegelhalter 1996, JRSS-A 159(3):385-409, doi:10.2307/2983325 (read in full by A13, parent note section 7) | NOT USED here (not re-read this session) |
| A | T5 | Hofer et al. 1999, JAMA 281(22):2098-2105 (Spearman-Brown form; summariser depth in the parent note) | NOT USED |

## Reconciliation

- **The code:** no reader, and the store is written only by `boundary_learning.run`.
- **The vault:** CL-1137 OPEN on its finding.
- **The research:** no form informs at about 4.5 outcomes per patch; every seed clears near 13.

They agree that no reader is due now. They disagree on nothing about the tripwire. The open question,
the window length, is Hussain's and goes separately as R-CL1137-1.

## Own measurement

**Measured on this tree, derived from data.** The live `data/prospecting/router_credits.jsonl` was read
through the shipped `credit_reader_tripwire.reading` on 2026-12-23: 1 row, 0 unreadable, by_group {},
quiet because "largest group holds 0 matured outcome(s) < 13".

The count comes from A13's e4 (`research/data/R-CL1137/explore_outputs.md`). Matured outcomes per patch
by horizon, with the Spearman to q per seed:

| Horizon | Outcomes per patch | Spearman per seed |
|---|---|---|
| 7 years | 4.3-4.7 | 0.13-0.37 |
| 10 years | 8.0-8.2 | 0.22-0.52 |
| 14 years | 12.9-13.5 | 0.34-0.54, every seed above 0.3 |

## Simulation leg

No figure in a decision path moves, so no gate is run. The count is read off e4
(`research/data/R-CL1137/e4.py`, exploration, not pre-registered). That is why the count re-opens
research and never adopts a reader.

**Simulation leg (planted run):** tests/test_cl1137_credit_reader_tripwire.py

## Break-test (step 14)

- **Reused holdout:** none.
- **Hindsight labels:** none.
- **Small N per cell:** this is what the tripwire watches.
- **Uncounted trials:** one trigger form, and no reader adopted.
- **Cost differences:** none.
- **A settled ruling it re-opens:** none. Q13, R-CL1134-1, S3-3 and criterion (e) are untouched.
- **An existing module it duplicates:** checked with `tools/capability_inventory.py --check tripwire`
  and with `grep router_credits` over `adaptive_apex/ scripts/ tools/`. No reader and no watcher of this
  store exists.

## Agreement

**Agreement:**
- The three legs AGREE that no reader is due now, and that the binding quantity is matured outcomes per
  group. The tripwire watches exactly that quantity.
- They DISAGREE only on the window length: the ruled rule waits 2.2-3 years, and the staleness sources
  (note section 2) argue for less. That is Hussain's question, four-stepped as R-CL1137-1, and this
  build does not touch it.

## Build

- `adaptive_apex/prospecting/credit_reader_tripwire.py` (new, pure).
- `tests/test_cl1137_credit_reader_tripwire.py`: 9 tests.
  - The plant (13 distinct strategies in one group trip) and its twin (12 are quiet, with the reason).
  - Repeat routing counts once.
  - A memberless row is never summed.
  - An absent store and a torn line are each handled.
  - The basis is pinned.
  - The live tripwire.
- `tests/live_state_tests.json`: the live test is declared.
- With the module absent (HEAD), collection errors.

**Tests:**
- Focused: 33 collected, 33 passed.
- Live lane: 1 collected, 1 passed.

**What the mechanism does that the check does not require:** it counts distinct strategies across
boundaries rather than rows, it reads absence as a reason rather than as zero, and its failure message
names the act that retires it.
