# R-F82 — a non-US equity's creation cost is derived per exchange, and the fx crosses' minimum is a floor

Cluster `F82-NON-US-EQUITY-COST`, rows CL-282 and CL-300. Handed by
amos-assistant on 2026-10-19 (assignments ledger, e49d264). Built by session
adaptive-apex-oneclick-prod-e0. CL-300's route is delegated under
R-COST-CORRECTIONS (addendum 665).

## §1 Gap (R3), named before the build

**CL-282.** `cell_cost.kind_interim` charged every unregistered NON-US equity
the declared constant, 11.02 bps a round trip, with no floor and no bound.
Its own basis said so ("UNMEASURED here, and under R4 (c) a declared gap
places no bound on the error in either direction"). CL-224 had given US names
a derivation, and nothing gave one to the 122 non-US names in the creation
universe.

**CL-300.** The three registered fx crosses (CHFSGD, CHFZAR, MXNZAR) carried
IBKR's USD 2.00 per-order figure as a flat ADD on top of the 0.20 bps rate in
version 2. The published tier is max(USD 2.00, 0.20 bps x notional), the
form EURUSD.FOREX v1 and ISUS v3 already resolve by.

**What each mechanism does that its check does not require.** CL-282 holds a
fee table that a future registration of a non-US name reads instead of
re-typing (R-002). It also keeps a floor that is a TRUE lower bound, separate
from the charge, so a reader can see what is certain and what is
conservative. CL-300 restates the old range for a late-known lookup and keeps
the point-in-time answer, so "what did we believe then" stays answerable.

## §2 Route (R4) and sources, graded

Steps 1 to 6 first. The estate's own record:

- `cost_registry.ISUS_MEASURED_BPS` and `ISUS_MEASURED_MIN` are IBKR's
  what-if at eight sizes (G37). They are the LSE tier, so LSE reads them.
- `fx_cross_ibkr_interim` is the fx tier.
- `spread_estimate.roll_identification` is CL-224's thin rule.
- The daily fx caches give the exchange rates.

No record held any other exchange's commission, so step 7 followed. Every
IBKR pricing host returned HTTP 403 to this session, so every commission
below is a SECONDARY quotation of IBKR's own regional page, and the table
carries `verify=True` on every row but LSE.

| Grade | Source | What it supports |
|---|---|---|
| A | Roll, *J. Finance* 39 (1984) | the spread from the negative first-order autocovariance; unit-free, so the listing currency enters nothing |
| A | Jahan-Parvar & Zikes, *Rev. Financ. Stud.* (2023) | low-frequency estimators read high where the spread is small against volatility: the conservative direction, as under CL-224 |
| B | IBKR tiered pricing (via secondary quotation): HK 0.05% min HKD 18; Japan 0.05% min JPY 80; Korea 0.06% min KRW 4,000; Australia 0.08% min AUD 5; Singapore 0.08% min SGD 2.50; Canada CAD 0.008 a share, min CAD 1.00, max 0.5%; Europe 0.05% min EUR 1.25 (Denmark DKK 10) | the commission legs. **VERIFY.** The SIX CHF minimum was not found and is a priori |
| B | HKEX / SFC / AFRC fee schedules: trading fee 0.00565%, SFC levy 0.0027%, AFRC levy 0.00015%, each side | the every-trade levies (the floor) |
| B | HK IRD stamp duty 0.1% each side on shares (ETFs exempt); HMRC SDRT 0.5% on UK share purchases (ETFs and non-UK issuers exempt); French FTT 0.4% on purchases of French issuers over EUR 1bn from 2025-04-01; Korea STT 0.20% on sells (2026, KOSPI 0.05% + 0.15% rural special tax) | the conditional taxes (the charge, never the floor) |
| B | HKMA convertibility undertaking 7.75 to 7.85; ECB ERM II DKK central rate 7.46038 | the a-priori exchange rates for the minimum |
| B | **Argues the other way:** Swiss transfer stamp duty (0.075% on Swiss securities, where a Swiss dealer is party) | whether it falls on this account's route was not established; a declared gap |

## §3 The rule (CL-282)

- **FLOOR.** The tiered commission (the larger of the rate and, for Canada,
  the capped per-share figure), plus the levies every trade pays, on both
  legs. The minimum is left out because it only ever raises the commission.
  Exchange and clearing fees and the tick are left out too. Everything left
  out is non-negative, so this is a true lower bound.
- **FEES CHARGED.** The commission with the per-order minimum applied at
  USD 5,000. The minimum is converted at the derivation's own rate: the
  cached USD cross where one exists, else the a-priori peg or reading. Every
  conditional tax is included, which is the conservative inclusion, and each
  condition is named on the basis.
- **THIN_ROLL.** Where Roll-15m is identified: fees plus its one-sided 99%
  upper bound, floored at the declared constant (design 2, §5).
- **FEES_OR_CONSTANT.** Otherwise, the larger of the fees and the constant.
  The spread is unmeasured there (R4 (c)).
- **OPT-IN** by `kind_interim(..., derive_non_us=True)`. The creation loop
  passes it at both calls. The default contract and CL-224's own pin (a
  non-US name under `derive_us` alone keeps the constant) do not move.

## §4 CL-300, measured before and after

Registry lookups, 4 crosses x 5 (as_of, known_by) pairs x 5 sizes: **45 of
100 move**.

- Examples: CHFZAR at USD 5,000 goes from 4.2 to 4.0 bps commission a side;
  CHFSGD at USD 250,000 from 0.56 to 0.40.
- Every point-in-time lookup before 2026-10-19 is unchanged.
- A lookup of a version-2 day known on or after 2026-10-19 reads "2c".

Creation's registry charge (T2's own oracle), derived from data, round trip
at USD 5,000 from 2026-10-19:

| Cross | Before | After |
|---|---|---|
| CHFZAR | 9.709 | 9.309 |
| CHFSGD | 17.352 | 16.552 |
| MXNZAR | 14.40 | 14.00 |

Unchanged:
- Paper's fx class figure, 6.20 bps a side. It never carried the add, so
  the row's claim that it did is refuted.
- Creation's fx floor, 8.4 bps, which has its own fault row.

Record: `artifacts/f82_non_us_equity_cost_2026-10-19/cl300_before_after.json`.

## §5 Simulation and the CL-282 measurement

The gate is `scripts/mc_f82_non_us_equity_cost.py`. Its rule was fixed
before any world ran and is unchanged from CL-224's.

**Design 1 (the US form) was REJECTED.** Clause (a) held: across the thin
worlds the derived charge was permissive on 1,171 cells against the
constant's 4,536. Clause (b) failed on 4 of 945 worlds, all Canada at
s = 5 bps and 0.10% per-bar vol, with a worst excess of 0.625. Canada's
per-share fee is about 3 bps a round trip, so an identified small spread
left the charge under the world's unmodelled exchange fee while the constant
stayed above it. Design 2 floors THIN_ROLL at the constant, and its
confirmation runs on the fresh seed 4242.

**Design 2, measured (seeds 20261019, 7, 11 and the fresh 4242; 1,260
worlds of 8 reps).** The gate is GREEN, with 8 of 8 invariants holding.

- Clause (a): thin worlds permissive on 1,551 cells derived against 6,048
  for the constant.
- Clause (b): the worst excess share is 0.0.
- The floor sits above the world's truth on 0 draws.
- All 5 plants go RED on their own invariant:
  - floor-with-conditional: J1;
  - taxes-dropped: J3;
  - point-not-bound: J8;
  - future-read: J5;
  - constant: J6 and J7.

Record: `artifacts/f82_non_us_equity_cost_2026-10-19/gate_result.json`,
sha1 ee4aaf7a13ce.

**The gate's own checks were wrong three times, found by running them, not
by reading them.**
- J3 read its expected taxes from the table the taxes-dropped plant had
  emptied. It now reads a snapshot taken before any plant.
- With design 2's floor at the constant, no check could see the
  point-not-bound plant, so J8 was added.
- J8 first recomputed Roll from the raw floats, not from the CSV bytes the
  derivation reads, and so read 0.156 bps off on the healthy code.
- In addition, the future-read plant first moved the window's start and so
  read nothing at all.

**The live universe, derived from data** (122 non-US equities, as of
2026-10-19, `live_before_after` in the record):

- None is registry-priced.
- 67 of 122 charges move off the constant.
- **48 sat BELOW their true floor under the constant: all 10 AU, 26 HK,
  11 KO and 1 SG.** Afterwards, 0 sit below it.

| Exchange | n | after, bps (min / median / max) | floor min | cases |
|---|---|---|---|---|
| HK | 26 | 31.70 / 31.70 / 75.71 | 11.70 | 20 fees, 6 Roll |
| TO | 25 | 11.02 / 11.02 / 47.58 | 0.05 | 19 fees, 5 Roll, 1 no price |
| TSE | 22 | 11.02 / 11.02 / 11.02 | 10.00 | 22 fees (no 15-minute cache) |
| SW | 12 | 11.02 / 11.02 / 51.64 | 10.00 | 8 fees, 4 Roll |
| KO | 11 | 32.31 / 32.31 / 32.31 | 12.00 | 11 fees (the minimum binds) |
| AU | 10 | 16.00 / 16.00 / 64.72 | 16.00 | 7 fees, 3 Roll |
| LSE | 6 | 60.57 / 60.57 / 72.38 | 10.57 | 5 fees, 1 Roll (SDRT 50) |
| AS, XETRA | 3, 2 | 11.02 | 10.00 | fees |
| PA | 2 | 50.00 | 10.00 | fees (FTT 40) |
| CO | 2 | ~101 | 10.00 | Roll, print bounce (§5 Agreement) |
| SG | 1 | 16.00 | 16.00 | fees |

**Agreement:**
- The published tables (B) and the estate's own data agree that the
  minimums barely bind at USD 5,000. The derivation's own exchange rates put
  every minimum below its rate except Korea's (6.15 against 6.00 bps).
- The simulation agrees with CL-224's finding that a Roll POINT
  under-charges, so the bound is charged.
- They disagree on one name: Roll identifies 87.6 bps on GMAB.CO, a large
  cap. That is print bounce in the vendor's bars, not a quote (268 reversal
  pairs above 1% in a year). It is logged as its own fault, not absorbed
  here.

## §6 Provisionals (in force, awaiting presentation)

- **R-CL282-1.** Adopt grade-secondary commission figures, flagged VERIFY,
  until each is read from IBKR's page or the broker's what-if preview. The
  cluster note asks for "a primary-sourced, dated read". The 403 made that
  impossible here, and the preview needs the gateway login.
  *Dated note, 2026-10-20: RATIFIED by Hussain, "yes", option (a) (ledger
  addendum 821), after the gap was closed. IBKR's European and Asia-Pacific
  stock commission pages answer curl with a browser User-Agent (HTTP 200,
  rendered on the server; the fetch tool's 403 was the tool's, not the
  host's). Every Tiered lowest-tier rate and minimum for the eleven rows
  matched the table, including SW's a-priori CHF 1.50, and LSE agrees with its
  measured tier. The eleven rows now carry `verify=False` and cite the pages,
  saved with sha256 under
  `artifacts/f82_non_us_equity_cost_2026-10-19/ibkr_pricing_2026-10-20/`. The
  pages' fixed tiered per-order maximums (EUR 29.00 for AS, PA and XETRA; CHF
  49.00 for SW) are not carried, and this is now a stated gap in §7.*
- **R-CL282-2.** Do NOT charge one currency conversion a leg
  (`CHARGE_FX_CONVERSION = False`). The registry charges conversion on no
  row, so charging it here alone would make creation and the registry
  disagree. The estate-wide gap is its own fault row, needing a ruling.

## §7 Limits

- **CL-300, the v1 range.** v1's range keeps its 1c restatement (v2's add
  terms) for a late-known lookup. A chained 1c-to-3 correction cannot be
  declared without changing `test_every_version_step_in_the_default_registry_is_classified`,
  so it is left, in the conservative direction.
- **Conditional taxes.** They are charged on every name, so an exempt
  security is over-charged: an ETF, a non-UK issuer on LSE, a French small
  cap. The two Irish UCITS ETFs on LSE fall in the first group.
- **No tick floor.** No non-US tick table is held.
- **No quote record.** The account samples no non-US quote.
- **Fixed per-order maximum** *(added 2026-10-20, addendum 821)*. IBKR's
  tiered plan caps an order at EUR 29.00 (AS, PA, XETRA) and CHF 49.00 (SW).
  `max_frac` holds only a fraction of trade value, so the table carries no
  fixed cap. At 5 bps the cap binds only above about EUR 58,000 and CHF 98,000
  an order, never at the creation notional of USD 5,000. Omitting it
  over-charges, the conservative direction. A schedule registered at such a
  size must carry the cap.
