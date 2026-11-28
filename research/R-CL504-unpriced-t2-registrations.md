# R-CL504 — Registering the five instruments T2 could not price (F128, R-CL504-1)

Session adaptive-apex-oneclick-prod-e0, 2026-11-04. Ruling: ledger addendum 1044, CL-504
RULED by Hussain, *"yes"* (option B, R-CL504-1). Code: `adaptive_apex/execution/cost_registry.py`
(`CL504_SCHEDULES`, `sell_transaction_tax_bps`). Pins: `tests/test_cost_registry_cl504.py`.
Gate: `scripts/mc_cl504_bound_coverage.py`.

## 1. Route (R4, in order)

1. **Our own cached data.** Each name's 15-minute closes (`data/cache/<STEM>_15m.csv`), and the
   cached daily CHFUSD and GBPUSD for the minimums. prod-49's derivation (`C:\t\derive5.py`,
   2026-11-03) was re-run on today's cache. ABBN, DPLM and 009150 came out identical. MCK and PSO
   moved by 0.03 bps or less, because the vendor added a handful of closes (MCK 6,556 to 6,582).
   The registered figures are today's, frozen as fixtures.
2. **The failing thing's own docstring.** `testing/cost_dial.py` says absence is a declared outcome
   and "no interim is accepted here". The refusal is correct and the unblock is a registration.
3. **Provenance and its scope.** F12 (addendum 772) is the footing the ruling names: a one-sided
   99% Roll-15m upper bound where Roll is UNIDENTIFIED. Its scope was SPY and gold. Its
   "conservative" was argued from the size of the true spread, never measured as the bound's own
   coverage. That is the gap §4 measures.
4. **Who consumes the value.** The T2 dial (`resolve_cost_dial`) prices BUY and SELL_TO_CLOSE
   separately through `CostSchedule.price()`. A tax put on `price()`'s `transaction_tax` component
   reaches the dial as a rate, and a minimum reaches only `at_notional`.
5. **What happened.** `data/tester/t2_status.json`: all five REFUSED on 2026-11-04 with *"cost dial
   ABSENT: no cost schedule for '<inst>' on any venue"*.
6. **The ledger.** Addendum 1044 (the ruling) and addendum 1036 (the figures as presented).
7. **External research.** §3.

## 2. Gap

**What is missing:** a dated cost schedule for MCK.US, PSO.US, ABBN.SW, DPLM.LSE and 009150.KO.
For 009150.KO, also any way to express a tax a jurisdiction levies on the SELLER.

**What the system does today without it:** T2 refuses all five. They keep accruing T1 paper
evidence that can never be judged for promotion.

**Checked first, as R-CL504-1 (ii) required:** does the US schedules' sell-only levy form already
carry Korea's 20 bps? **It does not.** `sell_regulatory_bps` is in `PER_SHARE_FIELDS`. On a
notional row with a minimum, `resolve_form` raises `VenueFeeFormAmbiguous`. It is also a venue
regulator's fee read by an adapter, not a tax. The test
`test_the_us_sell_only_levy_form_cannot_carry_a_tax_on_a_notional_row` pins this.

**Built:** `CostSchedule.sell_transaction_tax_bps`, charged by `price()` on the sell leg exactly as
`transaction_tax_bps` is on the buy. It defaults to 0.0, so every other schedule prices
byte-identically, and a test pins that. All five are therefore registered in this one act.

**What the mechanism does that the check does not require (R3):** the field is general. It
carries any jurisdiction's seller-side tax on any form. It is not a Korea special case: the fee
table's `conditional` entries with side SELL or BOTH (Hong Kong stamp duty is BOTH) now have a
registry home.

## 3. Sources, graded

| Grade | Source | What it says, and what it is used for here |
|---|---|---|
| A | Roll, *J. Finance* 39(4) 1984 | The spread from the serial covariance of price changes, identified only when that covariance is negative. This is the estimator and its identifying assumption: a random-walk efficient price |
| A | Chordia, Roll & Subrahmanyam, *J. Financial Economics* 2005 and 2008 (as cited by Baule et al.) | 5-minute stock returns show NEGATIVE autocorrelation across all size groups. That sign makes Roll overstate, the conservative direction |
| A | Heston, Korajczyk & Sadka, *J. Finance* 65(4) 2010 | Reversals beyond lag 1 disappear in bid-to-bid and ask-to-ask returns, so lag-1 negativity in trade prices is largely bounce. The bounce is what Roll reads |
| A | Gao, Han, Li & Zhou, *J. Financial Economics* 2018, "Market intraday momentum" | **THE OTHER WAY.** Continuation exists intraday: the first half hour predicts the last. It is not lag-1 at 15 minutes, but it is a regime where efficient-price momentum is positive, and that is the case Roll's bound fails in (§4) |
| B | Baule, Schlie & Zhou, "The Term Structure of Intraday Return Autocorrelations", CESA WP 14, 2025-04-23 (unpublished academic working paper; sells nothing) | On NBBO mid-quotes, so bounce-free, US stocks show a pooled 15-minute autocorrelation of **−2.70%**. Large caps bottom at −1.85% around 8 minutes. Continuations appear only sub-minute, in market stress and in the first half hour. This sets the realistic φ band for §4 |
| B | PwC Worldwide Tax Summaries, Republic of Korea, Other taxes (last reviewed 2026-06-04; a professional-services firm's summary) | Listed KOSPI/KOSDAQ shares: "Effective for share transfers made on or after 1 January 2026", 0.15% to **0.20%** including the special tax for rural development. Several press reports agree (0.05% STT on KOSPI plus 0.15% rural tax). This is the 20 bps on the 009150 sell |
| A | Pearson plc ADR deposit agreement, SEC Form F-6 exhibit 99(a), 2024 (the issuer's own filing) | JPMorgan Chase Bank depositary, one share per ADS, "up to U.S.$0.05 per ADS per calendar year", and up to USD 0.05 per ADS per cash distribution. This is PSO's holding-cost gap |
| B | Interactive Brokers' published tiered commissions, as `NON_US_EQUITY_TIERED` and the US constants already carry them (the venue's own word, not a measurement) | The fee legs, read from the table and not re-typed |
| C | Swiss broker-comparison blogs (several) | That IBKR charges no Swiss stamp duty, because it is not a Swiss securities dealer. **Not relied on.** The row keeps F82's declared gap |
| C | Asia Business Daily / Trading Economics won reports, Nov 2025 to Jun 2026 | USDKRW closes of 1,443 to 1,525. Used only to choose the minimum's conversion in the over-stating direction |

## 4. The bound's own coverage: measured, not argued (simulation, grade D)

**Pre-registered** in the gate's docstring before the first run. The worlds are calibrated to each
name's own window, with these moments derived from data:

| name | closes | bars/day | 15m sd (bps) | overnight sd (bps) |
|---|---|---|---|---|
| MCK.US | 6,582 | 26.2 | 27.09 | 134.66 |
| PSO.US | 6,491 | 25.9 | 19.45 | 134.64 |
| ABBN.SW | 8,399 | 33.6 | 23.89 | 145.37 |
| 009150.KO | 5,881 | 24.2 | 83.71 | 449.17 |
| DPLM.LSE | 8,397 | 33.2 | 24.63 | 133.73 |

The generator is the estate's own calibrated SV-plus-jumps from `scripts/mc_roll_identification.py`.
On top of it sit an overnight return per day, AR(1) momentum φ on the efficient intraday return,
and a planted full spread S of 2, 5 or 10 bps, or each name's own live bound. The gate ran
`scripts/mc_cl504_bound_coverage.py`, seed 20261104: 100 cells, 1,000 reps on each of the 40 gated
cells and 150 on the 60 report-only ones, 49,000 worlds.

| | φ = −0.05 | φ = 0 | φ = +0.02 | φ = +0.05 | φ = +0.10 |
|---|---|---|---|---|---|
| reps a cell | 150 | 1,000 | 1,000 | 150 | 150 |
| coverage, lowest cell | 1.000 | **0.987** | **0.920** | 0.427 | 0.020 |
| coverage, highest cell | 1.000 | 0.995 | 0.966 | 0.827 | 0.373 |
| coverage, mean | 1.000 | 0.991 | 0.942 | 0.654 | 0.101 |

- **I1, the bound's own 99% claim at φ = 0: GREEN** (min 0.987 ≥ 0.97, mean 0.991). The iid standard
  error in `roll_identification` does not, at these volatilities, break the bound.
- **I2, φ = +0.02 ≥ 0.90: GREEN** (min 0.920). By name, the lowest cell is ABBN.SW 0.920, DPLM.LSE
  0.924, MCK.US 0.928, 009150.KO 0.944, PSO.US 0.950.
- **THE FIRST RUN READ RED AND IS KEPT HERE.** At 150 reps a cell, I2 read **RED at 0.893** (ABBN.SW
  at S = 5, DPLM.LSE at S = 2; I1 min 0.980). The noise at 150 reps is ±0.024 across 20 cells, so the
  every-cell clause fails by chance at a true coverage near 0.93, and my pre-registration carried no
  materiality test. Pre-registration amendment 1, in the gate's docstring and fixed before the run it
  governs, raised the precision of the gated cells and moved neither floor. A re-run after a RED is
  a forking path even so, so the reader should weigh it: the 1,000-rep minimum (0.920) clears the
  floor by about 2.3 of its own standard errors (0.009), and 150-rep cells near 0.89 are what
  a 0.92–0.94 truth produces. Had it read RED again, it would have gone to Hussain as an accepted-RED
  ruling with the floor unmoved.
- **Why momentum is the threat.** The worked normal approximation gives coverage
  Φ(z − φσ²/se), independent of S. On each name's live se that is 0.958 to 0.98 at +0.02, higher than
  the simulated 0.92–0.966, so the approximation is optimistic: volatility clustering and jumps cost
  a further 1 to 4 points. The table's shape agrees: at φ = +0.10, coverage collapses for every S.
- **Plants:** z-small fires RED on I1, momentum-realistic fires RED on I2.

**By the decision rule fixed with the invariants:** register at the bound as ruled, and put the
measured coverage on every row's stated gaps (`CL504_COVERAGE_GAP`).

**What φ actually is on these names, measured from the committed fixtures after the gate ran.** The
literature's negative sign (Chordia et al., A; Baule et al., B) is on US stocks only, and it does not
carry over cleanly. Within-session lag-1 autocorrelation of each name's own closes:

| name | 15m ρ (z) | 30m ρ (z) | 60m ρ (z) |
|---|---|---|---|
| MCK.US | +0.012 (+0.59) | +0.013 (+0.46) | −0.034 (−0.85) |
| PSO.US | +0.003 (+0.09) | +0.004 (+0.13) | −0.049 (−1.46) |
| ABBN.SW | +0.005 (+0.30) | −0.008 (−0.34) | −0.096 (−2.76) |
| DPLM.LSE | −0.078 (−2.40) | −0.063 (−1.58) | −0.036 (−0.82) |
| 009150.KO | −0.002 (−0.08) | −0.008 (−0.27) | −0.005 (−0.11) |

These include the bounce, which only pushes them down, so the efficient φ is at or above each
reading. **Four of the five read zero within noise at 15 minutes and do not exclude +0.02.** So
φ = +0.02 is a live case and not a remote stress case, and an earlier draft of this section saying
"the realistic φ is negative" was wrong for these names.

**How much the miss costs, in size.** The frequency above is not the harm. Allowing for φ in the
bound gives the ceiling 2 sqrt(z·se − γ̂ + φσ²), with σ² the within-session variance, derived from
data:

| name | plain bound | at φ = +0.02 | moves by | at φ = +0.05 | moves by |
|---|---|---|---|---|---|
| MCK.US | 18.93 | 20.42 | 1.49 | 22.48 | 3.55 |
| PSO.US | 18.86 | 19.64 | 0.79 | 20.77 | 1.91 |
| ABBN.SW | 12.22 | 13.96 | 1.74 | 16.23 | 4.01 |
| DPLM.LSE | 23.28 | 24.30 | 1.02 | 25.75 | 2.48 |
| 009150.KO | 52.99 | 58.04 | 5.05 | 64.88 | 11.89 |

Against the T2 cost margins in §5 (+84 bps and up, ABBN unmeasured), none of these moves a decision.
This ceiling is **not** charged: the ruling fixes the plain 99% bound, and a φ allowance would be a
new number in T2's path resting on a φ nobody can measure here. It is on the row as a stated size.

**A candidate improvement, measured and dropped:** `intraday-only`. It drops every cross-product
touching an overnight return, which is 5–6× the 15-minute sd. It was expected to tighten the bound.
**Measured:** at φ = 0 its median is 1–2 bps tighter on four names and about 5 on 009150, and it
covers WORSE under momentum (0.857 to 0.917 at φ = +0.02, against the registry form's 0.92 to 0.966). It is not honest at the stress case, so it is dropped and was never proposed.

## 5. The figures (R1, in the same breath)

| instrument | spread point (bps) | band | basis | fee leg | tax | dial at USD 5,000 (bps) |
|---|---|---|---|---|---|---|
| MCK.US | 18.93 | 2.97 | derived from data: Roll-15m 99% bound, UNIDENTIFIED z −0.76 | IBKR US tiered per share, live tick floor | SEC 31 + TAF on sale | 19.27 |
| PSO.US | 18.86 | 4.62 | same, z −1.57 | same | same | 26.92 |
| ABBN.SW | 12.22 | 5.42 | same, z +0.37 | 5 bps, min CHF 1.50 = USD 1.85 | none charged (stamp duty a gap) | 22.22 |
| DPLM.LSE | 23.28 | 4.91 | same, z −1.03 | 5.285 bps (ISUS v3), min GBP 1.00 = USD 1.35 | SDRT 50 on buy | 83.85 |
| 009150.KO | 52.99 | 13.46 | same, z +0.23 | 6 bps, min KRW 4,000 = USD 2.90 | STT 20 on sell | 84.99 |

Band = the sample sd of the bound over five year-stepped windows ending 2026-11-03 (derived from
data, F12's wider test). Each minimum is converted at the cached 2026-11-03 close, CHFUSD 1.2184
and GBPUSD 1.34145, and rounded up. KRW is chosen a priori at 1,400, stronger for the won than any
reported close, so the USD minimum is overstated.

**Break test, by hand.** prod-49 priced these at the ruling as 20.6 / 26.9 / 22.2 / 84 / 85. The
registry's dial agrees within 1.4 bps, and the difference is the bound's 0.03 move and rounding.

**What T2 will read (iii).** The F28 break-even minus the registered dial is +83.9 (MCK), +130.5
(PSO), +2,168.9 (DPLM) and +209.5 (009150). ABBN's pass row carries no F28 figure, a gap and not
a zero. **On cost, none of the five fails.** The full T2 verdict also needs paper shortfall
containment, which is read on the next tester cycle running a release that carries this code.

## 6. Differential

Against F12's SPY row, the same builder and footing. The differences:

- The **bound is measured to cover**, with its failure regime named.
- **Non-US names** sit on the minimum form. Their rate and taxes are read from the F82 table, and
  their minimums are converted with a stated rate.
- A new **seller-side tax** field.
- The **ADR holding-fee** gap is stated for PSO.

Against option (C), waiting for a quote: these numbers are known to overstate, in the conservative
direction, so a strategy that passes T2 on them would pass on a quote too.

## 7. Reconciliation

- **The code** shows T2 refuses on absence, correctly, and that the US sell-only levy cannot carry
  a tax on a notional row.
- **The vault** (CL-504's row, addendum 1044) rules option B and asks for that check first.
- **The research** shows Roll's assumption fails one way (momentum) and the literature's measured
  sign at 15 minutes is the safe one.

They disagree on *how* conservative the bound is. F12 argued it from the true spread's size, the
literature says reversal, and §4 measured zero within noise on these names. The likely reason is
scope, not error: the literature is a US cross-section on mid-quotes, and these are five single
names on vendor bars over one year. The reconciled picture is "covers at least 98.7% where the market
does not trend, about one time in seventeen short by a few bps at +0.02", and that is on every row.

## 8. Classification

A registry act, not a defect fix: class COST. One schema addition (`sell_transaction_tax_bps`).
No check changed. No existing schedule's resolved cost moves; the pins prove it.

## 9. Pre-mortem

How this goes wrong:

1. **φ > 0 holds on a name.** The bound could then sit below the true spread, by the sizes in §4.
   The row says so. For scale, 52.99 bps is about six KRW 1,000 ticks at KRW 1.1m; that tick is
   chosen a priori from memory of KRX's table and was not verified here, so nothing rests on it.
   *(An earlier draft of this item said "about 60 times": an arithmetic error, 1,000 / 1,100,000 is
   9.1 bps, found on rereading before anything landed.)*
2. **A foreign-holder exemption from Korea's STT.** That would be an over-charge, the safe side, and
   it is stated.
3. **Swiss stamp duty does apply.** That would be a 7.5 bps a side under-charge on ABBN. This is
   F82's declared gap, unchanged, and a quote or fill read closes it.
4. **Size terms in USD drift with FX.** They touch `at_notional` only, never the dial.
5. **The code is not live** until a release carrying it is adopted, which is Hussain's act. Until
   then the five still read REFUSED.

## 10. Leftovers (every line tagged)

- every registered spread is a one-sided 99% bound that overstates until a quote sample exists — LIMIT — interim, UNMEASURED, PROVISIONAL on the footing of addendum 772
- the bound's coverage under positive 15-minute momentum is 0.92 to 0.97 at +0.02 and 0.43 to 0.83 at +0.05, and +0.02 is not excluded on four of the five names — LIMIT — stated on every row with the size of the miss, 0.8 to 5.05 bps; measured by scripts/mc_cl504_bound_coverage.py
- PSO's ADR holding fee (up to USD 0.05 per ADS a year) is not charged — LIMIT — a holding cost, stated on the row
- Swiss transfer stamp duty on ABBN — LIMIT — F82's declared gap, unchanged
- KRW minimum converted at an a-priori 1,400 — LIMIT — over-states, at-notional only
- T2's verdict on the five is read on the next tester cycle running a release that carries this code — LIMIT — adoption is Hussain's act (F109)
- the 33 hold-route instruments in the same unpriced state — CL-503

**Agreement:** the legs agree that the bound meets its own claim at φ ≤ 0 (simulation, at least
0.987). They DISAGREE on φ: the graded sources read 15-minute autocorrelation negative on US stocks,
while our own measured series read it near zero on four of five names and cannot exclude +0.02,
where the simulation reads 0.92 to 0.966. The disagreement is carried on every row with its size (0.8
to 5.05 bps), which is below every measured T2 margin.
