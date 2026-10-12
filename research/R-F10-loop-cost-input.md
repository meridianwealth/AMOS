# R-F10 — the creation loop's cost input (F10 `LOOP-COST-INPUT`)

*2026-10-12, session eb33a9. Fault rows CL-06, CL-09, CL-17, CL-198 and the
engineering half of CL-152; CL-14 and CL-152's ruling half were closed by
Hussain's sitting the same day (ledger addendum 665, dated notes). The build is
`adaptive_apex/research/cell_cost.py`, wired in `scripts/loop_background.py`;
`scripts/run_specifications.py` (`_Held`); `adaptive_apex/execution/
venue_fee_measure.py` (the drift reader). The gate is
`scripts/mc_f10_cost_input.py`, artifact `artifacts/f10_cost_input_2026-10-12/`.
The literature leg in full, every quote read in the source, is
`research/F10-literature-leg.md`.*

Grades: **A** peer-reviewed and replicated · **B** practitioner- or
vendor-measured, self-published by someone selling something (named) · **C**
marketing or anecdote · **D** our own measurement or simulation · **E** chosen
a priori / worth pre-registering. Decided on A; B shaped; C used for nothing.

---

## 1. Station 1 — every row re-measured, and four were restated

| Row | What the row says | What was measured on 2026-10-12 |
|---|---|---|
| CL-17 | equity charged a flat 11.02 bps; AMD 1.24 vs 11.02 "8.9x too conservative"; ATEYY 10.9x too cheap | **Wider than stated, and keyed on the wrong thing.** The loop asked the registry ONLY about instruments in the fabric's targeting table; everything else got `CLASS_COST.get(bucket, DEFAULT_COST)` keyed on the UNIVERSE BUCKET's name. All **9 of 9** registry-priceable instruments were charged the interim. **125 fx pairs sit in `equities_singles` and 4 Group-B crypto in `research_only`**, so both paid the equity 11.02 bps. AMD's "1.24" is the rate-only dial; all-in it is 7.78 at USD 1,000 and 2.43 at USD 5,000 — the direction of AMD's error depends on the notional, which the row did not state |
| CL-06 | 5 of 14 distinct passes refused at T2 | **5 of 15** T2 rows REFUSED, the same five instruments (ABBN.SW, 009150.KO, DPLM.LSE, MCK.US, PSO.US). **1,252 of 1,265** universe members are ABSENT to T2's oracle, so "refuse before judging" is the outage `cost_coverage` measured for G09 (step 8 would hand creation zero rows). Nothing on record asked for the five registrations |
| CL-09 | `r_volume_spike` charges cost every bar | Confirmed, and **wider**: the countdown leaks into four consumers, not one — the cost charge, the loop's turnover count (`nxt != pos`), the timing test's `float(pos)`, and `t0_parity` (which happened to normalise). Measured over SPY, BTC-USD and QQQ: **3,264 of 3,884** value changes (84%) change no exposure; **only 1 of the 20 rules** in `SINGLE` leaves {0, 1}. CL-11 was ruled the same day to bring `volume_spike` into the hunt, so the defect was about to go live in the loop |
| CL-198 | bare `CHFZAR` reads ABSENT | Confirmed (drift line `ibkr: ABSENT=1`). Three more defects in the same reader, none named by a row: `known_by` was the MEASUREMENT day, so ISUS was compared against the superseded v2; the spread path scanned `schedules`, which lists versions and not correction rows; fees were compared to a point, not the venue's band |
| CL-152 (eng) | — | The three ISUS "drifts" reproduce exactly (10.6 vs 18.0, 106 vs 135, 0.106 vs 5.13), all from 2026-10-01 pre-Y08 rows priced in pence against v2 |

**A latent defect found while routing, not in any row:** `cost_coverage.cost_block`
stores `surface(side="BUY").point_bps` as `round_trip` — ONE leg. Measured:
CHFZAR 20.85 vs 41.71, BTC 80 vs 160, AMD 3.78 vs 7.78. Its own comment says
the registry path is "unexercised by real data", which is why it never fired.
After this build the loop never reads a REGISTRY block (the registry is asked
directly), so it has no production reader; it is logged through the fault door
rather than fixed in a module this cluster does not own.

## 2. Reconciling the three sources

**The code** charged the bucket's constant; **the vault** (G09, G20, R-B
addendum 291, R-002) intends one cost source, the registry, senior to any
measurement, with absence declared and never zero; **the research** (§3) says
cost is per-instrument, right-skewed and size-dependent. They disagree for one
reason each:

* the code was **stale relative to the registry's own growth** — written when
  the registry held 2 schedules, it never learnt to ask about instruments
  outside the fabric's table, and the registry now prices nine of the
  universe's members;
* the vault's ruling that **economics is judged at the capital actually
  deployed** (665, decision 1) was never carried into creation, which priced
  at the fabric's USD 1,000 block convention — and §5 shows that convention
  is the wrong notional;
* the `CLASS_COST` table was keyed on a bucket name that the **universe sync
  later filled with other asset classes** — an assumption the data overturned.

## 3. The literature leg (A and B rows; the full tables are in `F10-literature-leg.md`)

| Grade | Source | What it says, verbatim where quoted | Used for |
|---|---|---|---|
| A | Novy-Marx & Velikov (2016), *RFS* 29(1) | "the danger of extrapolating transaction costs estimated on large, relatively liquid stocks to small stocks"; missing costs replaced by "the nearest match stock", the matching differing from direct estimates by "less than one basis point per month" | per-instrument cost; the MATCHED interim |
| A | Chen & Velikov (2023), *JFQA* 58(3) | "Trading costs are extremely right-skewed ... Anomaly portfolios load up on this right tail"; the spread is "a lower bound trading cost" | why a flat figure near the cheap mode under-charges what a search SELECTS; why a fee-only floor is the permissive direction |
| A | Hasbrouck (2009), *JF* 64(3) | "cross-sectional variation is larger than the aggregate time-series variation" (5th-95th percentile range of one-way cost at least 0.01, mostly 0.02) | one class figure discards the largest component of variation |
| A | Abdi & Ranaldo (2017), *RFS* 30(12) | Corwin-Schultz "further underestimates effective costs ... when stocks ... are less liquid" | bar-estimated spreads are biased low where cost is highest |
| A | Gârleanu & Pedersen (2013), *JF* (cost on the CHANGE in holdings) and Chen & Velikov (cost "whenever a portfolio weight is adjusted") | turnover-based charging | CL-09: cost on exposure changes, never on a signal value |
| A | Patton & Weller (2020), *JFE* 137(2) | the firm in Frazzini-Israel-Moskowitz "is exceptional"; cost depends on who trades and how | resolves the opposing view below on scope |
| A | JCGM 106:2012 (BIPM consensus standard) | conformity decided against "an interval of permissible values" | the drift reader compares to the venue's band |
| B | **Opposing:** Frazzini, Israel & Moskowitz (2018), "Trading Costs", AQR WP — **AQR sells the factor funds the paper vindicates** | actual costs "an order of magnitude smaller than previous studies suggest" — for "a large arbitrageur" using limit orders, by the authors' own statement "not those facing the average investor" | read and NOT adopted: this account trades as a small taker paying per-order minimums |
| B | Carver, qoppac.blogspot.com, 2021 — **sells books, maintains pysystemtrade** | a hard cost gate on top of a net-of-cost judge "is unduly conservative" | not re-opened: CL-14 kept the toll at break-even (665 note) |
| B | Interactive Brokers, published pricing (vendor) | stocks USD 0.0035/share, min USD 0.35; fx 0.20 bp, min USD 2.00; the commission is separate from the spread | the size-dependence; the fx floor |
| B | IBKR TWS API "Contracts" / OpenFIGI (vendor) | a contract needs "symbol, security type, currency and exchange"; ambiguity is an error | CL-198: a bare symbol is resolved against registry ids, and two matches are refused |

**What the literature changed in the design (it was not decorative):** the first
draft charged unmeasured fx the published commission alone, as "conservative".
The literature leg showed it is a LOWER bound — the PERMISSIVE direction for a
screen (Chen & Velikov). The rule became NMV's matched imputation: the median
of same-day venue-measured instruments of the same kind at the same notional,
floored at the published fee.

## 4. What was built (R3: the gap, and what the mechanism does that no check required)

* **Registry first, through T2's oracle** (`cell_cost.registry_cost` ->
  `testing.cost_dial.resolve_cost_dial`): `cost_source == "registry"` IS "the
  order edge can price this", so creation and T2 cannot disagree on
  priceability (R-002's shape closed by construction, not by a check).
* **One creation notional, USD 5,000**, for all three sources — chosen by §5's
  pre-registered rule; venue-measured fx blocks (published at USD 1,000) are
  carried to it by re-pricing only the commission, keeping the measured spread.
* **The fallback keyed on the asset class** (`asset_access.asset_class_of`, the
  estate's one authority) and a metal's equity trade route; never the bucket.
* **A matched interim** (≥ 5 same-day measured peers of the kind: their median,
  floored at the published fee; else the floor, declared as a lower bound).
* **CL-06:** every judged row carries `cost` (bps, notional, source, basis,
  `t2_priceable`); a pass T2 cannot price writes a registration need to
  `data/loop_state/bg_cost_registration_needs.jsonl`;
  `cell_cost.open_registration_needs` folds those and T2's ABSENT refusals into
  ONE entry per instrument, re-checked against the registry on the day asked.
  Today it lists exactly the five T2 refused.
* **CL-09:** `run_specifications._Held`, an int whose value is the exposure (1)
  and which carries the countdown; every consumer is right with no change.
* **CL-198 / CL-152:** the drift reader joins by registry identity, compares
  fees in money at the venue's priced amount against its band, and resolves
  known by the check day. Live line before: `ibkr: ABSENT=1, DRIFT=3, EQUAL=2,
  UNMEASURED=5`; after: `ibkr: EQUAL=6, UNMEASURED=5` — the three ISUS rows
  inside the GBP 1.00-1.06 band against v3 restated, `CHFZAR` joined to
  `CHFZAR.FOREX` (1.226 vs 1.309 bps).

## 5. The simulation leg — break-test and Monte Carlo (D)

`scripts/mc_f10_cost_input.py`, **GREEN: 8 of 8 invariants, 8 of 8 plants RED,
all 8 plants ran**, sha1 `2ca19b95a276` on two runs.

* **I5, the notional — and the first design FAILED it.** On `mc_f10_rulings`'
  691,200 seeded worlds over the CL-65 v2 cells, measured per 1,000 cells
  (economic funded, uneconomic funded) under the 60%-null / uniform priors:

  | Route | 60%-null | uniform |
  |---|---|---|
  | today (class constants) | 65.83, 11.86 | 146.29, 8.13 |
  | ideal: all-in at the framework's deployed size (665) | 60.24, 8.43 | 133.88, 4.68 |
  | USD 1,000 (the block convention; my first design) | 44.31, 7.07 | 98.48, 3.86 |
  | USD 2,500 | 53.53, 8.21 | 118.96, 4.56 |
  | **USD 5,000 (adopted)** | **60.00, 9.11** | **133.33, 5.09** |
  | GBP 10,000 venue cap | 63.76, 10.22 | 141.68, 6.10 |
  | each instrument alone | 63.60, 10.13 | 141.34, 6.01 |

  Rule fixed BEFORE reading the table: adopt the most conservative option
  keeping ≥ 95% of the ideal's economic cells under both priors while funding
  no more uneconomic cells than today. USD 1,000 kept 73.6% — the flat
  minimums over-charged the fx crosses (CHFSGD 81.4 bps at USD 1,000, 17.4 at
  5,000). USD 5,000 keeps 99.6% and funds 23% / 37% fewer uneconomic cells
  than today. **Seeds 1 and 7 at 400 reps pick the same option** (99.6-99.7%;
  22.6-23.4% / 37.5%).
* **I4, the matched interim, leave-one-out on the estate's own measured
  instruments:** crypto (22) — the flat 160 under-charges **22 of 22**, the
  matched median 11 (median |log error| 0.43 -> 0.34); fx (21, at USD 5,000) —
  the flat 4.00 under-charges **21 of 21**, the matched rule 10 (0.92 -> 0.03).
  Identical at PEER_MIN 3, 5 and 10. Plant: crypto imputed from fx peers
  under-charges more — RED.
* I1 (registry iff T2 prices), I2 (bucket-blind), I3 (the fx floor below every
  measured and registered pair), I6 (`volume_spike` exposure path identical to
  the old rule's `bool` path; cost charged = 2 x trips), I7 (live drift line;
  four plants), I8 (needs = T2's ABSENT refusals) — all GREEN, each plant RED.

## 6. The break-test checklist, before adopting

* **Reused holdout:** none read; Part A reads recorded figures, I5 is planted worlds.
* **Hindsight labels:** none; costs are dated as of the cell's run day.
* **Small N per cell:** I5 rests on the **8 instruments** of the CL-65 v2 table
  — the only ones with a deployed-size truth. Stated; the seed robustness and
  the 95% margin are the guard, not a claim of generality. I4's populations
  are 22 and 21.
* **Uncounted trials:** five notionals were tried, all recorded in the artifact;
  the rule was fixed before the table was read.
* **Cost differences:** this IS the cost change. Crypto: 160 -> the matched
  median of measured peers (247 bps on 2026-10-12) for the ~528 unmeasured
  pairs — dearer, i.e. fewer toll passes; fx: 4.00 / 11.02 -> ~8.4-14 bps at USD
  5,000; registered equities move both ways (AMD 11.02 -> 2.43, ATEYY 11.02 ->
  58.3).
* **A settled ruling re-opened:** none. CL-14's toll multiple stays 1.0;
  R-ECON-1 at deployed size stays downstream (F02 wires the forward stage);
  R-B (T2 accepts no interim) is what this build makes visible earlier.
* **An existing module duplicated:** none — the registry oracle, the asset-class
  authority, the fx schedule builder, Y08's parser and the F10 ruling harness
  are all REUSED; no cost figure is re-typed.

## 7. Rulings

**SELF-RESOLVED, provisional until Hussain confirms** (delegation of 2026-10-01,
addendum 477, and his instruction for this cluster to resolve its rulings by
research):

* **R-F10-1** — creation prices every cell at ONE notional, USD 5,000, derived by
  §5's pre-registered rule against the ruled deployed-size route. Reverts in
  one constant (`cell_cost.CREATION_NOTIONAL_USD`).
* **R-F10-2** — an instrument with neither a registry schedule nor a venue
  measurement is charged the matched interim (median of ≥ 5 same-day measured
  peers of its kind, floored at the published fee), keyed on its asset class,
  never its universe bucket.
* **R-F10-3** — creation does NOT refuse to judge an instrument T2 cannot price
  (1,252 of 1,265 today); it records the fact on the judged row and, on a pass,
  the registration need, one entry per instrument.

*Dated note, 2026-10-12, same session (eb33a9):* **R-F10-1, R-F10-2 and R-F10-3
are RATIFIED** (Hussain, in session, verbatim: *"provisional rulings are
ratified"*; ledger addendum 689). The heading above is left as history. No
behaviour changed: the build already applied all three.

## 8. Limits, stated

* The notional is one size, not each cell's deployed size: that needs the live
  book's correlation (`mc_portfolio_risk_thresholds.proposed_weights`), which a
  toll cannot have. A cell whose deployed size will be far below USD 5,000
  (AMD's new-cell size is GBP 516) is under-charged its flat minimum here; the
  forward stage's R-ECON-1 at deployed size (F02) is where that is caught.
* Kraken blocks are carried unchanged to USD 5,000: the rate does not move, but
  the walk beyond the touch grows with size — a stated under-charge.
* The matched interim is matched on kind, venue and notional only — not on size
  or volatility, which no store carries per instrument (NMV match on both).
* The per-share price is the last cached ADJUSTED close.
* The equity interim (11.02 bps, ISUS v2's rate) has no peers to impute from:
  UNMEASURED for every unregistered equity, and under R4 (c) unbounded.
* The registration needs are recorded, not yet alerted: no nightly line or
  alert rule reads `open_registration_needs` (named on the register row).

**Agreement:** the three legs agree on the mechanism and disagreed on one
design choice, which was changed. The code measured that the registry was never
asked and that the bucket key mispriced 129 members; the literature (A) says
cost is per-instrument, right-skewed and size-dependent and that a flat or
fee-only figure under-charges what a search selects; the simulation (D) agreed
that registry-first cuts uneconomic passes, REFUTED the USD 1,000 notional the
code's own convention suggested (73.6% of economic cells kept), and selected
USD 5,000 by a rule fixed in advance. The opposing B source (FIM, AQR) does not
transfer to this account's scale and order type, and two A sources say so.
