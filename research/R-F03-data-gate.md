# R-F03 — station 1 gates: the data gate, the seam repair, the depth cap, the remedy routes

*2026-10-12, session -86. Fault rows CL-39, CL-40, CL-41, CL-54, all RULED
under ledger addendum 665 (sub-rulings 1–7 of CL-39 and the data-requirement
key; CL-40's five-step repair and its two sub-rulings; CL-41 (i) and (ii); the
CL-54 routes amended by sub-rulings 3 and 4). No ruling was asked. The gate is
`scripts/mc_f03_data_gate.py`, artifact `artifacts/f03_data_gate_2026-10-12/`.*

Grades: **A** peer-reviewed and replicated · **B** practitioner- or
vendor-measured, self-published by someone selling something (named) · **C**
marketing or anecdote · **D** our own measurement or simulation · **E** chosen
a priori / worth pre-registering. Decided on A; B shaped; C used for nothing.

---

## 1. Station 1 — the rows re-measured

| Row | What the row says | What was measured on 2026-10-12 |
|---|---|---|
| CL-39 | the gate gates nothing; `tradeable` is a class constant | Confirmed: `bg_data_gate.json` (264 records) — `ohlc_fields` waived 264 of 264, 26 hard `tradeable` fails all `research_only`, 191 records with every regime cell CANNOT-TEST; every record carries `"use": "recorded, gates nothing here"`. **Wider than written:** the fabric's hand-off reader looked records up as `SYM` / `SYM@bar` while the store keys `SYM@interval@vendor` (CP-VENDOR-4), so **1,289 of 2,980** hand-off rows read "gate: unmeasured" |
| CL-40 | 53 seam waivers judged anyway | The store keeps the latest sweep only (addendum 496); today 0 seam waivers in it. On the cache, 78 series carry a seam (break-test scan: 85 of 3,364 including 4h/8h/ohlcv) |
| CL-41 | flat 504 floor; MinBTL absent | Confirmed: `grep -ri minbtl` finds it only in research scripts. Per instrument, median 26, q90 275, max 960 trial cells (`bg_progress.jsonl`) |
| CL-54 | the routes are a string tuple nothing walks | Confirmed: two consumers copy `remedy_routes` into a record; the progress store holds 15,414 `infeasible window ex ante` and 60,418 `gate: N bars <` rows (re-reads included) and nothing consulted them |

**Two of the rulings' own figures restated.** (1) CL-40's "29 of 85 repaired"
came from `revised_pipeline` in `scripts/mc_cl40_attribution_breaktest.py`,
whose step 1 ALTERS a reverting print; 18 of its 29 repairs were that step
alone. The ruled step 1 is watch-only, so under the ruled design **4 of 78**
repair, 73 are refused as unexplained and 1 for resolution; it also never runs
the unruled `edge_first` trim. (2) The tiered-park break-test counted 10
tier-1 near-misses reading "no other door FAILED"; its pre-registration says
"every other gate door PASSED", which the production reads strictly, and with
the void evidence excluded the live count is **9**.

## 2. Reconciling the three sources

**The code** recorded and did not gate; its real refusals were the loop's
inline literals. **The vault** (addendum 665) ruled gating one check at a
time under three conditions, a fifth route for defects, the bar-size route
narrowed, per-cell data requirements, a record-driven repair, a MinBTL cap on
the holdout span, a tiered park line and one open item per missing input.
**The research** (§3) says screens are necessary (Ince & Porter), that
cleaning over-scrubs if not shadowed first (Verousis & ap Gwilym), and that
the number of tries must scale with the calendar (Bailey et al.). They
disagree in one place and the disagreement is resolved by the ruling's own
mechanism: the literature's cleaning filters ALTER data, the ruling keeps
every altering step watch-only until measured (sub-ruling 6), so the build
does not import the literature's repair of one-off prints.

## 3. Graded sources

| Grade | Source | What it says, and what it shaped |
|---|---|---|
| A | Bailey, Borwein, López de Prado & Zhu (2014), "Pseudo-mathematics and financial charlatanism", *Notices of the AMS* 61(5), read in the paper | Theorem 3.1, quoted in `research/required_depth.py`: MinBTL ≈ (((1−γ)Z⁻¹[1−1/N] + γZ⁻¹[1−1/(Ne)]) / E[maxN])²; "if only 5 years of data are available, no more than 45 independent model configurations should be tried". **Reproduced:** `minbtl_cap(5.0, 1.0) == 45`. **Against itself:** "Proposition 2.1 assumed the N trials to be independent, which leads to a quite conservative estimate" — the cap counts NOMINAL variants by ruling, the conservative side |
| A | Ince & Porter (2006), "Individual equity return data from Thomson Datastream: Handle with care!", *Journal of Financial Research* 29(4) | naive use of vendor data changes inferences; after screening, inferences match CRSP — the case FOR defect screens at all (abstract read; the sentinel already cites it) |
| A | Verousis & ap Gwilym (2010), "An improved algorithm for cleaning ultra high-frequency data", *J. Derivatives & Hedge Funds* 15(4) | **the source that argues the other way:** filters that address only the return distribution "may tend to 'overscrub' a data set". Shaped: every new check ships SHADOW, and a check gates only after its would-refusals on the live passes are judged one by one — measured here, not assumed (abstract read; CITED AND NOT QUOTED beyond the abstract) |
| A | Bailey & López de Prado (2012), MinTRL; addendum 614 (MinTRL is calendar) | the bar-size route cannot cure a calendar gap — the basis of sub-ruling 4, built as `remedy_routes.walk` never offering route 3 for HISTORY, DEPTH or VARIANT_CAP |
| A | Lo (2002), the variance of a Sharpe estimate under serial correlation | κ = (1+ρ)/(1−ρ); the park line is the door's power at κ = 1, as the judge runs it; a κ > 1 parks more and is a stated limit, not applied |

## 4. What was measured (own stores, D)

- **Live passes (sub-ruling 1, condition ii)** — `scripts/mc_f03_data_gate.py`
  I2, each of the 23 pass rows' series cut at its own run date through the
  production `gate_instrument` and `gate_cell`: the GATING checks refuse
  MXNZAR.FOREX's two cells (both VOID) and nothing else; frozen-feed would
  refuse MXNZAR only; no live pass is parked by the park line or the cap, as
  a re-ask or as a new variant; every live pass is screened PASS.
- **Real daily cache, 1,291 series of at least 504 bars:** frozen-feed parks
  68, quantised 32, the park line 132; missing-bars staleness trips 17 that
  the 30-day rule does not (thin ADRs and two daily equities a week behind),
  so it stays SHADOW.
- **Universe screening:** PASS 761, UNREVIEWED_ADMITTED 422,
  NEEDS_LOOKTHROUGH 74, FAIL 13, NO_RECORD 6.
- **The live loop's first sweep on the new code** (it was restarted onto the
  working tree by the scheduled ensure): 84 instruments decided, 0 context
  errors, 122 parks — the same refusals the inline checks made before (118
  duration floor, 4 stale), now recorded with their routes.

## 5. The simulation (D) — `scripts/mc_f03_data_gate.py`

GREEN, 8 of 8 invariants on fixed seeds 20261012 and 39, two runs one digest.
Planted in copies of real clean daily series, production detectors: x1000
seam 12 of 12, frozen tail 12 of 12, quantised 12 of 12, clean twins 0 of 12
breached. **Blind spots, measured not claimed:** an unadjusted x4 split 0 of
12 and a single x1.5 bad print 0 of 12 at the gating lines (the neighbour rule
sees the print, watch-only by ruling). Repair: right record 22 of 24 exact,
**2 refused fail-closed** where a real move on the event bar hid the ratio
(ZIG-USD's +31.8%); a record 5 bars off refused 24 of 24; no record refused 24
of 24; **a wrong-ratio (x1.5) record accepted 1 of 24** — the ruled 25%
tolerance's gap (the break-test's own "ratio x1.2 accepted"), shown on a real
volatile series. Five plants each go RED on exactly the invariant they break.

**Three of the gate's own checks were false and found by running it:** I3
first demanded a repair from a right record (false: the guard correctly
refuses when the data cannot confirm the ratio); the fold counted re-read rows
as cells (1,218 vs 766); and I3's watch-only claim had no assertion until the
altering-step plant was added and went GREEN.

**Agreement:** the three legs agree that station 1 must gate defects, shadow
first, and must not let the number of tries outrun the calendar; they
disagree on altering repairs, which the ruling settles watch-only. The one
place the evidence cuts against the build is the record tolerance, which
admits a wrong ratio masked by a real move (1 of 24); it is provisional by
ruling and stated as a limit.

## 6. Self-resolved readings (PROVISIONAL until Hussain's confirm)

- **R-F03-1** — `edge_first` (drop bar 0 when the first seam is at index 1) is
  not one of the five ruled steps and is not built; such a series is refused.
- **R-F03-2** — the near-miss reads the pre-registration strictly: every other
  door PASSED (a CANNOT_EVALUATE door is not a pass).
- **R-F03-3** — the park Sharpe and the MinBTL bar are both 1.5, the run whose
  count ("about 600 more parked") was put to him.
- **R-F03-4** — re-asks add to the variant count only where the holdout
  discipline ALLOWED and counted them (addendum 643), so the count is the
  ruled one and not the break-test's upper bound.
- **R-F03-5** — a ratio record applies at the bar within +-3 closest to the
  predicted jump (any bar, the break-test's rule), not only at a seam bar; a
  stricter seam-bar-only reading would refuse sub-seam split records the
  registry may later carry.
