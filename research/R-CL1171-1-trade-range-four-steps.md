# R-CL1171-1 — what range T2 condition (b) checks a paper trade count against, and in what unit

Session A8, F03-DATA-GATE-GATES-NOTHING hand #11. The row is CL-1171 (TESTING; it needs a ruling, and it
is not a kept kind). Under the hand, it is researched by the four steps and then built PROVISIONAL.

**Four-step: step 1 of 4**

The ruling asked: *"the per-family or per-spec expected range (and whether it counts fills or round
trips) is a criterion; engineering raises it, the owner rules it"*.

## Route (R4, in order; the claim with its FILE and QUOTE)

The claim: `scripts/t2_live_run.py` passes condition (b) a range that cannot refuse. At lines
1825-1826: *"paper_trade_count=len(fills),"* and *"expected_trade_range=(1, 10 ** 6),"*.
`adaptive_apex/testing/promotion_judge.py` `t2_promotion_gate`: *"lo, hi = expected_trade_range"*.

1. **Our own data.** `data/tester/t2_status.json` (as of 2026-12-22): 49 rows, 46 HOLDING_AT_T1, 2 VOID,
   1 DEMOTED. Every holding row stops BEFORE the gate, on cost at the deployed size, so (b) is not even
   evaluated today.
2. **Its own docstring.** (b) is *"paper trade count within the spec's expected range"*. No range is
   computed anywhere. The family plan the status rows carry (`sesoi.N`, round trips a year) says of
   itself: *"a LABEL and an evidence plan (addendum 665); read by no gate"*.
3. **Provenance and scope.** `sesoi.N` is a FAMILY figure (`profile_source`
   `artifacts/cl41_required_depth_2026-10-09/result.json`). It is not the spec's own backtest rate.
4. **Who consumes it.** Only `t2_promotion_gate`, and the gate's record reads (b) MET.
5. **The store of what happened.** The paper fills behind `len(fills)` are per-leg shortfalls
   (`_paper_fills_bps`), so a round trip counts 2 and a buy-and-hold counts 1.
6. **Ledger.** Addendum 303 (2026-09-18) recorded (b) as unenforced and did not repair it.

Step 2 answered the claim. Clause (b) applies: no range exists to check against.

## Differential

- **G1. No expected rate exists at the gate.** The spec's backtest trade count is not stored per
  strategy. Searched: `data/tester/registry.jsonl` carries family, instrument, scorecard_status,
  source_batch, spec_hash, strategy_id and verified_on, and no count. `data/tester/strategy_metrics.json`
  carries no row for these ids. The only rate in reach is the family plan `sesoi.N`.
- **G2. (b)'s purpose is already served elsewhere.** The row's own WHY is *"the paper twin is not the
  strategy that passed"*. `adaptive_apex/testing/t0_parity.py` checks exactly that, bar by bar: *"signals
  recomputed from fresh data must match the frozen spec bar for bar, and yesterday's recorded signals
  must still be true today"*. So if T0 holds, the twin IS the spec, and a rate departure reads as the
  MARKET giving the rule a different number of signals than its backtest did. That is not a broken
  twin.

The evidence separates them like this. G2 removes the WHY the row gives, but it leaves a different
question open: whether the forward regime still produces the trades the evidence was sized on. That is
what a ruling on (b) has to decide.

## Gap (R3)

**Missing:** an expected trade rate at the T2 gate in a stated unit. **Today, without it:** (b) passes
any strategy with one fill, and the gate record reads MET.

## Classification (drill step 6)

TESTING. It is a criterion in a promotion decision path (a NEW NUMBER), so it is Hussain's ruling. It is
built PROVISIONAL under ledger 0766b79b. It is not a kept kind: no Sharia, live order or money is
involved, and the gate it touches promotes paper to a pilot.

## Pre-mortem — "this was built and failed within a month: why?"

- The range is set from the family plan, and a strategy that legitimately trades rarely in a quiet
  regime is held as failing (b) when its twin is correct (G2).
- A short paper span makes any interval meaningless: 6 days for S-BG-15164.
- HOLD and buy-and-hold rows have no family N, so the gate either refuses them all or exempts them
  silently.

## 1. Step 1 — each option broken alone, on the live record (2026-12-22)

Census: `research/measure_cl1171_trade_rate.py`, output `research/data/R-CL1171/trade_rate_20261222.json`.
For each strategy, paper fills are compared with the family plan over the paper span read from
`data/forward/telemetry.jsonl`. Expected fills = 2 x N x years. The 99% Poisson band is chosen a priori
for this census only; it is not proposed as a threshold.

- **49** rows, of which **10** can be measured at all: they carry a family N and telemetry. The other 39
  are 35 HOLD-*, BH-ISUS-001 and three with no N or fills.
- **All 10 meet today's (b)** (at least 1 fill).
- **2 of 10** fall outside a family-plan 99% band:
  - S-BG-0239: 9 fills against 2.13 expected over 0.263 years, ratio 4.23, P(X >= 9) = 0.00037.
  - S-BG-15164: 3 fills against 0.17 expected over 0.016 years (6 days), ratio 17.9.
- The other 8 have ratios from 0.94 to 2.57.

**O1 — a per-family range from `sesoi.N` (a Poisson band on 2N fills a year).**
- **Breaks:** N is a family planning label *"read by no gate"*, not the spec's rate.
- S-BG-15164's refusal comes from a 6-day span, where any count above 1 is extreme. So O1 needs a
  minimum span, which is a second new number.
- 39 of 49 rows have no N.
- Survives only with a span floor and an explicit exemption class.

**O2 — a per-spec range from the spec's own backtest trade rate.**
- **Breaks:** no store holds it per strategy (G1). It would need a replay of each frozen spec over its
  development window at T2.
- The backtest rate is in-sample, so a band centred on it inherits the creation window's regime.
- Survives as the right CENTRE if the replay is cheap. T0 already replays the signals.

**O3 — the expected count is a replay of the frozen spec over the SAME paper window.**
- **Breaks:** T0 parity already proves the paper signals equal that replay bar for bar (G2), so the
  count would match by construction. This duplicates an existing module (break-test item 7), and it
  can never refuse while T0 holds.
- Dropped as a range. It remains the reason (b) is not a twin check.

**O4 — keep (b) unenforced, but record it honestly: NOT CHECKED, with the unit (fills), the count and the
family-plan ratio, read by no gate.**
- **Breaks:** nothing in the record lies any more, but (b) still gates nothing, and the gate's MET is
  replaced by a label.
- Survives as the floor any option must also provide.

**Unit.** Fills count legs, so a round trip counts 2 and buy-and-hold counts 1. Any range must state
which it means. The census uses fills against 2N, and the two agree once converted. The current gate
mixes them: *"paper trade count"* in the docstring, `len(fills)` at the call.
