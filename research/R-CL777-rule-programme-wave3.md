# R-CL777: the rule programme's eight short cells, wave 3 (F142, register row L98 CR-RULE-PROGRAMME)

Session A3, worktree wt-A3, begun 2026-11-18 at db40cd4b. RESEARCH ONLY until a pre-registration is committed; no rule
return is read anywhere in this note. Builds on `research/R-CL577-rule-programme.md` (addendum 1100), which is read first
and not repeated.

## Route (R4)

**The claim:** eight (interval, market) cells are short of designed rules and no candidate is open.
FILE `tools/rule_programme.py`, run `owed` on 2026-11-18 at db40cd4b, QUOTE: *"RESEARCH 1d   fx      short by 2; no open
candidate; refused so far: RP-filter"* (and seven lines like it: fx 15m by 1, fx 1h by 2, fx 4h by 2, fx 8h by 2, crypto 4h by
2, crypto 8h by 2, crypto 1d by 1). Step 2 (the owner's own docstring) answers that it is OWED WORK, not a defect: addendum
1100's note says the eight cells *"stay short, and that is on the record as owed work, not hidden"*. Step 6 (the ledger) gives
the route: R-CL577-1 (addendum 1091) puts rule entry with engineering through FIX_DRILL and the admission bar.

## Check what exists

`tools/capability_inventory.py --check` on overreaction, reversal, ibs, nr7, rule_programme (2026-11-18): the bench
(`adaptive_apex/research/rule_bench.py`), the runner (`scripts/run_rule_bench.py`), the library
(`adaptive_apex/research/rule_library.py`) and the reader (`adaptive_apex/research/rule_programme.py`) all exist and are reused
whole. Nothing new is needed to MEASURE a candidate: a candidate is a pure function and a grid entry in `CANDIDATES`.

Three settled facts bound the search, each read at its owner:
- **Seasonality is off FX as a theme**: `adaptive_apex/research/family_scope.py` `OUT_OF_CLASS = {"seasonality": (FX,)}`
  (R-CL576-1). No calendar rule may fill an FX cell.
- **Range input on FX is REFUSED as ratified**: `adaptive_apex/series/range_input.py:202`, *"FX and other markets stay
  refused (addenda 1083, 1085)"*; addendum 1085: *"FX, measured in the same sitting and NOT ruled ... FX stays refused as
  ratified"*. IBS, NR7 and Keltner on FX would re-open a settled ruling (break-test item 6). Out.
- **A one-point grid can never pass gate 1's plateau door** (`rule_library.PAUSED`, CL-614: *"nr7_close's grid has one
  point, so gate 1's plateau door can never evaluate it"*). Every wave-3 candidate carries at least two grid points, each
  with a stated basis.

## Differential

Two readings of why the cells are short, and what separates them:
- **(D1) No one has looked at the remaining structures.** Predicts: some never-benched structure clears every door.
  Evidence for: on FX only trend (`filter_rule`, `filter_fast`) and one clock rule were ever benched; the reversal theme was
  never benched on FX at any speed.
- **(D2) The cells cannot hold a distinct rule at our costs.** Predicts: every distinct candidate fails cost or overlap.
  Evidence for: the crypto sub-day refusals were all cost or phi with the daily form (R-CL577 table).
- **What separates them:** the cost ceiling per cell (measured below) against the trade rate a sourced structure makes,
  and phi against the daily form. A cell where no sourced structure can sit under its ceiling AND off its daily form is D2,
  and is closed with a reopen condition as crypto 15m/1h were; a cell with such a structure is D1, and is benched.

## Gap (R3)

**Missing:** designed rules on eight cells, or a dated closure that says why a cell cannot hold one and what reopens it.
**What the system does today in their absence:** the loops hunt nothing designed on those cells, and `owed` prints eight
RESEARCH lines with no candidate, so the coverage target reads as stalled. **What the build does that no check requires:**
for each cell, either a benched candidate with a recorded verdict or a closure with its measured reason, so that `owed`
reads either a candidate under test or nothing, and a closed cell names the fact that reopens it.

## Classification

Rule entry and settings: engineering's, R-CL577-1. No gate, threshold or bar moves (COST_SHARPE_LIMIT, DUPLICATE_PHI,
MIN_TRADES_PER_YEAR, ADMISSION_BAR and CL-254's 0.05 are read, never changed). Closing a cell is the programme's own act,
done by prod-53 for crypto 15m/1h under the same ruling. No money, order, universe or compliance path. Not parked.

## Pre-mortem

Assume wave 3 failed in a month. (i) A candidate was tuned against the doors until it passed: guarded by committing the
grids and the pre-registration before the first bench run, and by wave 2's rule that a move made after a reading is final.
(ii) Two reversal rules were admitted on one FX cell and are the same bet: the duplicate door (phi 0.40) reads them against
each other only if the first is in the book when the second is benched, so the pre-registration benches them in a stated
order. (iii) A cell was closed on cost when a cheaper venue tier exists: the reopen condition names the round trip. (iv) A
reversal rule was admitted on FX where the literature has it decayed: the counter-source is carried on its hypothesis.

## Own measurement: each cell's cost ceiling (derived from data, live cache read shared, registry as of 2026-11-18)

`COST_SHARPE_LIMIT * vol * sqrt(exposure) / round_trip`: the most trades a year a rule can make and still pass the cost door.
Vol is the median of the four reference series' own close-to-close vol over the bench's tail; the round trip is
`cell_cost.registry_cost` through the bench's own `_round_trip`. No rule's return was read.

| Cell | Median vol | Round trip (bps) | Max trades a year at exposure 0.1 / 0.2 / 0.3 |
|---|---|---|---|
| fx 15m | 0.064 | 12.4 | 16 / 23 / 28 |
| fx 1h | 0.069 | 12.4 | 18 / 25 / 31 |
| fx 4h | 0.081 | 12.4 | 21 / 29 / 36 |
| fx 8h | 0.090 | 12.4 | 23 / 33 / 40 |
| fx 1d | 0.105 | 12.4 | 27 / 38 / 46 |
| crypto 4h | 0.698 | 180 | 12 / 17 / 21 |
| crypto 8h | 0.713 | 180 | 13 / 18 / 22 |
| crypto 1d | 1.021 | 180 | 18 / 25 / 31 |

Read: **FX is not cheap in this estate.** Its registered 12.4 bps round trip against a 6-10% vol puts every FX cell's ceiling
near crypto's. The floor is MIN_TRADES_PER_YEAR = 3. So every short cell has a window of roughly 3 to 20-40 trades a year,
and a sub-day rule must also sit off its daily form (`SUBDAY_SAME_BET_PHI` 0.70 in the runner).
