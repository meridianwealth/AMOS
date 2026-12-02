# R-CL801-1 — G10 `CP-PAPER-SIG`, ruling 737's condition 3 and the paper twin's registry rate (F95, CL-801): the four steps

Session A3, worktree wt-A3, 2026-12-02. Ask id R-CL801-1. Hand: F95-PAPER-FX-NOTIONAL-FREE, row CL-801, dispatched
from batch B-2026-12-02, RESEARCH ONLY to station 3 (ruling-blocked). `tools/fold_claim.py claim` refused the
cluster on 2026-12-02: *"ruling-blocked by CL-801 ... no ruling given yet: YES — condition 3 of ruling 737 only"*.
Earlier research this note builds on and does not repeat: `research/R-F95-paper-fx-notional.md` (prod-07,
2026-10-20, addendum 824). No code is written before the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-02)

### 1.1 The route (R4, in order; the step that answered)

The defect claim, with its file and quote. CL-801 (vault `05-build/open-items.md`): *"Paper still charges a
size-blind class fraction per side (fx at the widest cross's full spread, equity with no minimum) instead of a
notional plus fee resolved through the registry on the bar date; ruling 737's build trigger (Z01's first sized
row) has now fired."* The code it names: `adaptive_apex/testing/asset_access.py` line 134,
`SIDE_COST_BY_CLASS = {"equity": 5.51 / 1e4, "crypto": 80.0 / 1e4, "fx": widest_open_fx_side_cost_bps() / 1e4}`,
read by `scripts/t1_paper_run.py` (`side_cost = SIDE_COST_BY_CLASS.get(cls or "")`) and passed to
`adaptive_apex/testing/t1_paper.py` `step_paper(..., cost_side: float, ...)`.

1. **Our own cached data.** Every paper fill in the live `data/tester/telemetry.jsonl` carries
   `"venue_fees_bps": 5.51` (equity) or the fx class figure: the claim holds on the store.
2. **The failing thing's own docstring.** `cost_dial.py`: *"`dial_bps` is the RATE round trip (size-invariant
   components ...), which is the quantity the paper twin charges (`asset_access.SIDE_COST_BY_CLASS`, a per-side
   RATE)"*. The docstring says the twin and the dial are the same quantity; the store shows they are not (1.2).
   A contradiction between two owners is the finding (R4 clause a).
3. **Provenance and scope.** The 5.51 figure predates the per-instrument registry; G10's register row says *"paper
   prices equity by a convention the registry has superseded"*.
4. **Who consumes the value.** Paper equity (the forward score), `containment.contain_cost` (T2 condition c: the
   paper shortfall inside the dial), and `evidence_sizing` (paper returns, netted by CL-346's fix, addendum 840).
5. **The store of what happened.** 1.2 below.
6. **The ledger.** Addendum 737 (ruled): G10 built at Z01's first sized row or by 2026-11-30; condition 2 *"the
   twin charges the registry RATE at the fill's notional, and T2 keeps adding the flat and impact"*; condition 3
   *"the instruments G10 cannot price (5 ABSENT, plus ISUS and MXNZAR x2 unpriced at the deployed size) get
   registrations or a ruling before the build. A class-rate fallback would be a silent default."* Z01's first
   sized row appeared 2026-11-17 (S-BG-0239, register row Z01), so condition 1 has fired, and the 2026-11-30
   date has passed as well.

Answered at step 6: the build is ruled and due. The open question is condition 3 only.

### 1.2 What the records show (measured 2026-12-02, derived from data)

The script is `research/cl801/measure_cl801.py` and its output is `research/cl801/measure_cl801.out.json`. It
reads the live `data/tester/t2_status.json` (as_of 2026-12-02), `registry.jsonl` and `telemetry.jsonl`, and the
registry through `build_default_registry()` at the synced HEAD d955ce73.

- **Every live paper strategy now resolves a registry rate.** All 46 of 46 HOLDING_AT_T1 strategies have
  `dial.resolved` True, with a schedule named. The 2026-10-15 list of eight has dissolved:
  - The 5 ABSENT are registered: AMD v2, CHRW v2, CHFSGD v3 and CHFZAR v3 are on the board, and the rest of the
    book through R-CL694-1 / CL-504 (2026-11-04 and 2026-11-16).
  - MXNZAR x2 (S-BG-7900, S-BG-7903) are VOID.
  - ISUS resolves `ISUS_IBKR_MEASURED@3`.
- **"Unpriced at the deployed size" no longer bears on condition 2.** `cost_dial._rate_and_size_terms` rounds
  the rate *"to 9 dp ... the rate dial must be EXACTLY size-invariant"*. The rate a twin charges therefore needs
  the instrument, the bar date and, for a per-share leg, the share price, but no notional. Two strategies still
  have deployed `UNMEASURED`:
  - BH-ISUS-001: *"no cached daily series for 'ISUS' to measure its risk"*;
  - HOLD-005930.KO-1d: *"series REFUSED: a one-day 10x move (unit seam)"*.

  Both resolve a rate (15.285 and 40.76 bps a side). Under condition 2 they are priceable. Under the all-in
  variant ruling 737 rejected, they were not.
- **The class figure is wrong in both directions, and mostly permissive.** Of 43 equity strategies:
  - **41 are under-charged.** The class 5.51 bps a side sits below the registry rate, from LIN 5.55 up to
    DPLM.LSE 41.93 (7.6x).
  - 2 are over-charged: AMD S-BG-0238 and S-BG-0239, at 4.82.
  - The fx pair is over-charged, as R-F95 found: 6.20 against 0.68 and 0.85.
  - Crypto is equal: BTC 80.0 against 80.0.

  Over the recorded fills, the registry rate would move paper equity by these first-order factors (no fill row
  records a side): ATEYY x0.98856 over 5 fills, DPLM.LSE x0.99636, 005930.KO x0.99647, 1308.HK x0.99712,
  CHFSGD x1.00221, CHFZAR x1.00214.
- **T2's condition (c) is vacuous for 41 equity strategies.** A paper shortfall of 5.51 a side always sits inside
  a dial of 6.8 to 83.9 round trip, so containment passes on the twin's cheapness. This is the exact failure
  `cost_dial`'s own docstring guards against for fx (*"the gate would pass on the pilot's smallness"*).
- **The new residual is TEMPORAL, not instrumental.** The registry is bitemporal, and a lookup known by the bar
  date returns ABSENT before a schedule was recorded.
  - 39 of 46 live strategies paper-stepped before their schedule was recorded: from 6 to 50 days, median 18.
    Most HOLD-* strategies began on 2026-10-29 and were registered on 2026-11-16.
  - 41 of the 68 live paper fills are dated before their schedule's `recorded_at`, across 38 strategies.
  - A twin that charged "the registry rate known on the bar date" would have had no rate for those fills.
  - Future admissions have the same shape. R-CL694-1 registers a hold-route pass only after T2 has refused it
    for want of a schedule. Paper therefore steps before registration by construction.
- **Stale preconditions on the row.** CL-801's text says *"Ruling 737 condition 3 ... and CL-346 (F101) stand
  before the build"*. CL-346 has read FIXED since 2026-10-20 (F101, addendum 840: *"the evidence sizer nets the
  deployed size's per-fill fixed fee before sizing"*). Only condition 3 stands. The row's "Needs a ruling" cell
  already says *"condition 3 of ruling 737 only"*, which agrees.

### 1.3 The gap (R3)

**What is missing:** a paper charge resolved per instrument, through the registry, on the fill's bar date. Today
the system charges one convention per asset class, which the registry superseded for 43 of 46 live strategies.
The consequences are a forward score overstated for 41 of them, T2 containment that passes on the twin's
cheapness, and fx over-charged. **What condition 3 asks before that is built:** what the twin does when a bar has
no schedule known for it. Today that is no instrument of the live book. It is every pre-registration bar, and
every new admission until its registration lands.

### 1.4 Differential

- **G1: the instrument gap of 2026-10-15 is still open.** Separated by the census: 46 of 46 resolve today. Refuted.
- **G2: the gap is the deployed notional (ISUS, 005930.KO).** Separated by the rate's size invariance, which the
  module pins. Refuted under condition 2, which is the ruled specification.
- **G3: a bar with no schedule known on its date (temporal).** Measured in 41 of 68 fills and recurrent by
  construction. **Stands.** This is the residual condition 3 must answer.

### 1.5 Classification

The build moves a cost in a decision path (paper equity, containment, sizing). The figures are the registry's
existing ones, so no NEW NUMBER is introduced. No money moves, no venue order is placed, and the universe, Sharia
status and append-only records are untouched. The build is ruled (737 condition 2). Condition 3 is a ruling
under the direction of 2026-11-20 (ledger 0766b79b) and the 2026-12-01 word: build the recommendation PROVISIONAL
once this note reads READY. No live act waits on it.

### 1.6 Options for condition 3, each broken alone on the records

- **K: keep the class figure (no build).**
  - Broken by ruling 737 condition 1, which has fired, and by 1.2: 41 forward scores overstated and condition
    (c) vacuous for 41.
  - Out.
- **F: class-rate fallback where no schedule is known.**
  - Broken by 737's own words, *"a class-rate fallback would be a silent default"*.
  - Broken by the registry's three rules: no default, no nearest match, no silent zero.
  - Out, unless Hussain re-opens 737.
- **B: Blocked. Paper does not step a strategy on a bar with no schedule known.**
  - Broken on the record: 39 of 46 live strategies would have lost from 6 to 50 days of forward bars (median
    18), including 41 of the 68 fills.
  - Admission therefore becomes gated on registration. That moves the universe door, which is Hussain's
    (delegation interval).
  - Its costs are lost observations and a new gate.
- **P: priced at the registry as known NOW, restating earlier bars.**
  - The registry's own correction rule (POINTERS 584, addendum 677) lets a `known_by` after the fact resolve a
    figure for an old range only when a schedule CORRECTS an earlier one. A first registration has nothing to
    correct.
  - Charging a pre-registration fill with a rate recorded later is a hindsight label in a decision-time store,
    which `step_paper`'s contract names as the violation.
  - Broken as written. It survives only as a SHADOW reading, never in the decision store.
- **U: step and record the fill, charged nothing and marked UNPRICED with `CostDialAbsent`'s reason; T2,
  containment and the sizer read an UNPRICED fill as a gap, never as zero.**
  - Keeps every observation. Rule signals do not depend on the charge (R-F95's W5), so the position path is
  unchanged.
  - Broken in part: until registration, paper equity runs gross, and a reader that does not know the mark reads a
    gross return as net. That is the silent zero by another route, so it survives only if every reader refuses
    UNPRICED.
  - Not yet measured: how many readers that is.
- **M: forward-only.** The registry rate is charged from the build date on. Fills already recorded keep their
  recorded class charge (append-only), and a bar with no schedule known takes U's mark.
  - It combines U for the temporal gap with no restatement of the past.
  - Broken in part: the forward record holds two bases with no window restart. R-F95 §5 states that this is a
    property of G10's build, not a reason to act.
  - The exposure is the 68 fills already recorded.

**Open for step 2:** the bitemporal literature on first-registration versus correction (P's break); "unknown
cost" handling in backtest and paper-trading practice (U's break); and at least one source arguing that a
conservative fallback is better than a refusal (against U/M, for F).
