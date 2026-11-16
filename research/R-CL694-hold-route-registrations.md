# R-CL694 — the 32 hold-route instruments T2 cannot price (F128, CL-694)

Session A4, 2026-11-16. RESEARCH ONLY: the row is ruling-blocked (its Needs-a-ruling cell
reads YES: each schedule puts a number in T2's decision path). Footing: R-CL504-1 (ledger
addendum 1044, option B) and its build, addendum 1077 and
`research/R-CL504-unpriced-t2-registrations.md`, whose method this note reuses and does not
restate. Derivation: `research/R-CL694-derive.py` (committed; CL-504's derivation lived outside
the repository).

## 1. Route (R4, in order)

1. **Our own cached data.** Every one of the 32 has a 15-minute close cache
   (`data/cache/<STEM>_15m.csv`), 5,342 to 8,847 closes in the window 2025-11-16..2026-11-16.
2. **The failing thing's own docstring.** `testing/cost_dial.py`: "ABSENCE IS A DECLARED
   OUTCOME ... No interim is accepted here". The refusal is correct; the unblock is a registration.
3. **Provenance and scope.** R-CL504-1 ruled the one-sided 99% Roll-15m bound for five names,
   all UNIDENTIFIED. Its scope did not include IDENTIFIED or CONTRADICTED windows, and this set
   has both (§3).
4. **Who consumes it.** `resolve_cost_dial` (T2) prices BUY and SELL_TO_CLOSE through
   `CostSchedule.price()`; `margin_bps(f28, dial)` subtracts it from the pass row's `f28`
   break-even. **No hold pass row carries an `f28` block** (measured: 34 HOLD rows in
   `data/loop_state/bg_passes.jsonl`, no key containing break/f28/cost/fee), so after
   registration T2's margin reads a GAP, not a zero, exactly as ABBN.SW did under CL-504.
5. **What happened.** `data/tester/t2_status.json`, as_of 2026-11-16, measured this session:
   HOLD-* rows {REFUSED "cost dial ABSENT: no cost schedule": 32, HOLDING_AT_T1: 2
   (BTC-USD.CC, DPLM.LSE)}. Unchanged since the row's 2026-11-11 measurement.
6. **The ledger.** Addenda 1044 (ruling), 1077 (build), R-CL282-1 (addendum 821: the
   non-US fee table is grade-A primary).
7. **External research.** None new needed for the method; see §4 for the one source against.

## 2. Gap

**Missing:** a dated cost schedule for 22 US names (AAPL ADI AVGO AZO CAH CAT COR COST CTAS
DE EXPD FAST GWW LIN LRCX MSFT ORLY RSG SCCO TJX TT WM), 4 Toronto (DOL IMO STN TIH),
2 ASX (BHP PME), and 005930.KO, 1308.HK, AI.PA, ASML.AS.

**What the system does today:** T2 refuses all 32; they accrue T1 paper evidence that can never
reach a sized verdict. 32 of the 34 hold-route passes, which are 34 of the creation loop's 57.

**A second gap the build must close, found here:** `cost_registry.cl504_non_us_ibkr_interim`
raises `CostRegistryMisuse` on an exchange whose `NON_US_EQUITY_TIERED` row carries a per-share
rate, a maximum or a levy. **TO** carries CAD 0.008/share with a 0.5% maximum and **HK** carries
0.85 bps of levies a side, so 5 of the 32 cannot register through the existing builder.
- HK: the levies are pure rates with no minimum; carried on `transaction_tax_bps` and
  `sell_transaction_tax_bps` beside the stamp duty (10 + 0.85 each side) they price exactly.
  No new field.
- TO: a per-share form with a minimum and a fractional maximum is what the US builder already
  carries (`us_equity_ibkr_tiered` over the venue fee adapter). The build either reuses that form
  in CAD with a listing-currency conversion or adds a TO form; decided at build, with its own pin.

## 3. Measured on our stores (derived from data, `R-CL694-derive.py`, end 2026-11-16)

Bound = `spread_estimate.roll_upper_bound_bps` at the registry's z over the last year; band =
sd of the bound over five year-stepped windows (COR.US has four). Dial = round trip at USD 5,000
through the registry's own `price()` (US builder; CL-504 non-US builder with the minimums
below); TO and HK by hand because the builder refuses them (§2).

| instrument | closes | verdict (z) | raw Roll | bound | band | dial @ USD 5k |
|---|---|---|---|---|---|---|
| 005930.KO | 6,003 | UNIDENTIFIED (−1.50) | — | 49.52 | 13.03 | 81.52 (STT 20 on sale) |
| 1308.HK | 5,342 | **IDENTIFIED (−4.16)** | 29.53 | 36.87 | 6.17 | 68.57 (stamp 10 + levies 0.85, each side) |
| AAPL.US | 6,458 | UNIDENTIFIED (+0.14) | — | 13.07 | 5.18 | 14.65 |
| ADI.US | 6,458 | **IDENTIFIED (−2.07)** | 18.85 | 27.47 | 9.60 | 29.03 |
| AI.PA | 8,846 | UNIDENTIFIED (−1.55) | — | 13.00 | 1.14 | 63.00 (FTT 40 on buy) |
| ASML.AS | 8,847 | UNIDENTIFIED (−1.11) | — | 20.75 | 6.37 | 30.75 |
| AVGO.US | 6,476 | UNIDENTIFIED (−0.66) | — | 28.60 | 10.21 | 30.18 |
| AZO.US | 6,459 | UNIDENTIFIED (−0.60) | — | 19.39 | 3.63 | 20.81 |
| BHP.AU | 6,023 | UNIDENTIFIED (+0.63) | — | 11.34 | 3.46 | 27.34 |
| CAH.US | 6,459 | UNIDENTIFIED (−1.34) | — | 26.70 | 9.26 | 28.33 |
| CAT.US | 6,476 | UNIDENTIFIED (−0.82) | — | 29.14 | 6.47 | 30.65 |
| COR.US | 6,459 | UNIDENTIFIED (+0.50) | — | 21.26 | 4.77 | 22.84 |
| COST.US | 6,458 | UNIDENTIFIED (−0.25) | — | 11.61 | 4.68 | 13.07 |
| CTAS.US | 6,458 | UNIDENTIFIED (−0.05) | — | 15.72 | 12.72 | 17.40 |
| DE.US | 6,459 | UNIDENTIFIED (+1.01) | — | 11.87 | 6.30 | 13.37 |
| DOL.TO | 6,486 | **IDENTIFIED (−1.94)** | 12.18 | 18.06 | 3.18 | 20.86 |
| EXPD.US | 6,476 | UNIDENTIFIED (+1.14) | — | 18.85 | 2.37 | 20.58 |
| **FAST.US** | 6,476 | **CONTRADICTED (+2.08)** | — | 4.98 → **19.72** (§5) | 5.68 | 22.28 at 19.72 |
| GWW.US | 6,407 | UNIDENTIFIED (−1.30) | — | 16.52 | 4.75 | 17.96 |
| IMO.TO | 6,468 | **IDENTIFIED (−1.90)** | 14.83 | 22.13 | 2.87 | 24.93 |
| LIN.US | 6,458 | UNIDENTIFIED (−0.51) | — | 10.64 | 2.98 | 12.16 |
| LRCX.US | 6,458 | **IDENTIFIED (−2.07)** | 35.11 | 51.15 | 19.16 | 52.83 |
| MSFT.US | 6,476 | UNIDENTIFIED (+1.03) | — | 12.52 | 3.73 | 14.04 |
| ORLY.US | 6,478 | UNIDENTIFIED (+0.12) | — | 14.81 | 7.27 | 16.92 |
| PME.AU | 6,035 | **IDENTIFIED (−1.72)** | 29.22 | 44.80 | 12.42 | 60.80 |
| RSG.US | 6,461 | UNIDENTIFIED (−0.43) | — | 13.65 | 1.80 | 15.31 |
| SCCO.US | 6,478 | UNIDENTIFIED (+0.61) | — | 26.66 | 3.59 | 28.44 |
| STN.TO | 6,352 | **IDENTIFIED (−2.24)** | 18.12 | 25.86 | 4.73 | 28.66 |
| TIH.TO | 6,022 | UNIDENTIFIED (−0.74) | — | 24.16 | 5.31 | 26.96 |
| TJX.US | 6,459 | UNIDENTIFIED (−0.75) | — | 12.55 | 3.64 | 14.43 |
| TT.US | 6,434 | UNIDENTIFIED (+0.56) | — | 14.86 | 6.47 | 16.41 |
| WM.US | 6,435 | UNIDENTIFIED (−0.22) | — | 13.24 | 2.37 | 14.91 |

Fee legs and taxes are read from `NON_US_EQUITY_TIERED` and the US constants, never re-typed:
KO STT 20 on sale (005930 is a share, not an ETF); HK stamp 10 both sides (1308 is a share);
PA FTT 40 on buy (Air Liquide is a French issuer above EUR 1bn); AS, AU, TO no tax.

**Minimums, USD (rounded up, the over-stating direction):** AUD 5.00 × AUDUSD 0.67787
(cached 2026-11-15) = **3.39**; EUR 1.25 × EURUSD 1.10216 (cached 2026-11-14) = **1.38**;
KRW 4,000 at KRW 1,400 chosen a priori (CL-504's, stronger won than any reported close) =
**2.90**; HKD 18 at HKD 7.75 chosen a priori (the strong edge of the HKMA peg band, so the USD
figure is overstated; no HKDUSD cache exists) = **2.33**; CAD 1.00 × CADUSD 0.7006 (cached
2026-11-16) = **0.71**. At USD 5,000 no minimum binds.

## 4. Sources, graded (new against R-CL504 only)

| Grade | Source | Use |
|---|---|---|
| A | Roll 1984; Chordia-Roll-Subrahmanyam 2005/2008; Heston-Korajczyk-Sadka 2010 | as R-CL504 §3: the estimator and why a negative lag-1 makes the bound conservative |
| A | Gao, Han, Li & Zhou, JFE 2018 | **THE OTHER WAY**, and here it is not hypothetical: FAST.US's newest window reads a significantly POSITIVE lag-1 (z +2.08), the momentum case R-CL504 §4 measured the bound to fail in (coverage 0.43–0.83 at φ = +0.05) |
| D | `tests/fixtures/ibkr_quote_spreads_us_2026-09-30.jsonl` (F81, our own) | the only quote record for liquid US names: AMD's p90 quoted width 9.14 bps against a one-tick 0.16. The bounds above (10.6–29 bps on liquid US names) sit ABOVE that, the conservative direction; a megacap's true quoted spread is probably smaller still |
| B | HKMA Linked Exchange Rate System, convertibility band 7.75–7.85 (the issuer of the currency; sells nothing, but a policy band, not a measurement) | the HKD conversion's a-priori edge |

## 5. Differential (two classes R-CL504-1 did not meet)

- **IDENTIFIED (7 names).** Candidates: (a) register the bound, as ruled; (b) register the raw
  Roll point. The bound is the point plus z·se, so (a) ≥ (b) by 6–16 bps. R-CL504-1 ruled the
  bound because the point was UNAVAILABLE; here it is available. (a) is the conservative and
  uniform choice and moves no promotion (no f28 margin to fail); (b) is the measurement F12's
  footing would use for an identified Roll. **Recommended: (a)**, with the raw point on the
  row's stated gaps — the bound's coverage was measured (R-CL504 §4) and the raw point's
  dispersion (`se_covers`) was not, for these names.
- **CONTRADICTED (FAST.US).** The newest window rejects Roll's own assumption, so its
  "bound" (4.98) is not a bound: it is shrunk by momentum, the measured failure case. The four
  earlier years are UNIDENTIFIED at 9.15 / 12.65 / 15.53 / 19.72; the 30m reading of the same
  window is UNIDENTIFIED at 22.47. Candidates: (a) **the largest 15m bound of the five
  year-stepped windows, 19.72** (chosen a priori: the largest the estate's own history
  supports at the registered horizon); (b) hold FAST.US back until one quote sample exists
  (behind the gateway login deferred 2026-09-23); (c) 4.98 — not honest, dropped.
  **Recommended: (a)**, with the CONTRADICTED reading on the row.

## 6. Classification

A NEW NUMBER in T2's decision path for each of 32 instruments: **STOP, ruling**. The row's own
ruling cell says so and the dispatch says research only to station 3. Nothing is built.

## 7. Pre-mortem

Assume the registrations failed in a month. (1) The megacap bounds overstate the true spread
by ~10×, and a later f28-carrying hold route reads a negative margin on cost that is the
bound's, not the venue's — mitigated: the row says BOUND, and one quote sample closes it.
(2) The TO form is built wrongly and Toronto names price the CAD minimum as USD — needs a pin
against the hand figures in §3. (3) A window's verdict flips between this derivation and the
build day (the cache grows daily) — the build freezes the window as committed fixtures, as
CL-504 did.

## 8. The ask (ONE, to amos-assistant for Hussain's confirm)

Register the 32 at the §3 bounds on the R-CL504-1 footing, each interim, UNMEASURED, a BOUND
not a measurement, with: IDENTIFIED rows at the bound (raw point on the row); FAST.US at 19.72
(the largest prior-year bound), its CONTRADICTED reading stated; minimums as §3; TO and HK
through a builder that carries their per-share and levy forms. Default if unruled: nothing is
registered (a blank bracket halts).

## 9. Leftovers

- `RULING — R-CL694-1: the 32 schedules, IDENTIFIED-at-bound and FAST.US at 19.72 (§8)`
- `LIMIT — the TO per-share form and the HK levies need builder support at build (§2)`
- `LIMIT — hold pass rows carry no f28 block, so T2's cost margin reads a gap for every hold (CL-503's reach)`
