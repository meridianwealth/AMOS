# R-CL1312 — a capacity reading: the notional at which a strategy's measured edge is eaten by its own market impact (F304 / CL-1312, session A15, 2026-12-25)

Base: 8a427af06 (master, synced 2026-12-25 ~00:40Z). `scripts/fix_loop.py take CL-1312` refused (*"not a live row
in the queue (state absent); only the checker opens rows"*): a door row, as CL-1304 was (addendum 2076).

## 1. Route (R4)

**The claim** (vault `05-build/open-items.md`, row CL-1312): *"No capacity test exists: nothing sweeps a
strategy's notional against measured market impact to find the size at which its edge is consumed"*. FILE
`adaptive_apex/testing/budget_estimator.py`; QUOTE *"**Ceiling — capacity.** 1% participation of median daily
dollar volume (the SAME a-priori convention the fabric's P-R27 term uses — one number, two consumers)"*.

  * Step 1, our own cached data: `data/health/impact_measurements.jsonl` (34 rows, last 2026-10-02) carries a
    `capacity` field: `scripts/impact_measure.py` `capacity_usd` bisects the size at which walking the visible
    BOOK costs `CAPACITY_BUDGET_BPS = 5.0` (*"A priori, UNRULED"*); for every equity row it reads *"capacity needs
    depth; the square-root law gives a bound, not a book"*. It is an impact budget, not a strategy's edge.
  * Step 2, the failing thing's own docstring: `budget_estimator.py` names its ceiling an a-priori 1% of ADV,
    the same for every strategy. `impact_estimate.py` prices impact at a notional and says nothing of an edge.
  * Step 3, provenance and scope: the 1% is a convention (grade E), its scope "the budget's ceiling"; the 5 bps is
    a priori and scoped to a book walk. Neither reads a strategy's evidence or turnover.
  * Step 4, who consumes: `t2_live_run._budget_for` writes `estimate_budget`'s range into every T2 status row's
    `budget`; no consumer reads any capacity figure tied to an edge.
  * Step 5, the store that records what happened: `data/tester/t2_status.json` as of 2026-12-24 (section 6).

The claim SURVIVES as stated (clause (b): the steps return no mechanism).

## 2. Check what exists

`tools/capability_inventory.py --check` for `capacity` (29 modules), `market impact` (4), `impact_estimate` (2),
`square root` (1), `breakeven` (7). Read: `execution/impact_estimate.py` (the methods and `zero_impact_ceiling_usd`),
`execution/cost_registry.py` `impact_beyond_touch_bps` (the measured-profile form; graded sources there are
carried, not re-fetched), `scripts/impact_measure.py` `capacity_usd`, `execution/auction_capacity.py` (an
order cap), `testing/budget_estimator.py` (the 1% ceiling, `median_daily_notional`, `ADV_WINDOW_BARS`),
`testing/evidence_sizing.py` (the mean and `edge_lower_95` over the informative steps). None sweeps notional
against an edge. The new module REUSES `impact_estimate.SQRT_LAW_Y`, `evidence_sizing`'s mean and bound and
`t2_live_run._adv_gbp`; it computes none of those again.

## 3. Differential

  * **G1 — a missing mechanism** (chosen): nothing solves, per strategy, the size at which impact consumes the
    measured edge; the 1% ceiling is blind to edge and turnover.
  * **G2 — a mis-set constant**: the 1% ceiling is merely too loose or too tight. Separating evidence: the
    measurement in section 6 — at one ADV and one ceiling, rows with the same 1% ceiling have breakevens from
    GBP 826 to past 10% of ADV, so no single constant can be right for all of them; the defect is the missing
    dependence on edge and turnover, not the constant's value.
  * **G3 — missing impact data**: no registry profile exists (0 of 61 schedules, measured), so the gap is data,
    not a mechanism. Separating evidence: the published forms (section 7) give a bounded answer without a
    profile, labelled by domain; the data gap bounds the precision, not the existence, of the reading.

## 4. Gap (R3)

Missing: a reading that says, for each strategy, at what notional its measured mean step return is eaten by
modelled impact at its own fill rate, and how sure that is. Today, in its absence: every strategy gets the same
a-priori 1%-of-ADV ceiling, so a strategy whose edge is consumed at GBP 826 (HOLD-TIH.TO, section 6) reads a
GBP 10,000 ceiling with nothing beside it to say the size ladder outruns the edge.

## 5. Classification

Record only. It writes a new key `capacity` on the T2 status row's budget record and changes no ceiling, size,
verdict or gate (`gates: False` on every reading). No money, venue order, universe or compliance; no §51/§46.3
amendment; no append-only rewrite; no external send; no NEW NUMBER IN A DECISION PATH. The two constants it
introduces are cited (`PHI_STAR`, `PHI_ESTABLISHED_TO`, from Bucci et al. 2019) or a priori and record-only
(`VOL_WINDOW_BARS = 20`, the ADV's ruled window). Making the reading DECIDE a ceiling would be a ruling (the row
says so: *"a ruling only if it is made to decide a verdict"*), and is not done.

## 6. Measurement on our stores

Measured on this tree against the live stores, read-only:
`research/data/R-CL1312/measure_live_capacity.py` → `research/data/R-CL1312/measure_live_capacity.txt`
(t2_status as of 2026-12-24, telemetry fills over the whole current series, the cache's ADV and daily series).

  * 46 budgeted rows: **24 NO_EDGE** (mean step return not positive), **5 UNMEASURED** (AI.PA, BHP.AU, DOL.TO,
    DPLM.LSE: no OHLCV cache; CHFZAR.FOREX: the cached fx volume reads 0), **17 MEASURED**.
  * **0 of 17 demonstrated**: no row's one-sided 95% lower bound on the mean is positive, so no capacity is
    demonstrated at the lower bound on today's evidence (38 to 88 informative steps).
  * Point readings: buy-and-hold rows (1 fill and 1 owed exit over ~38 steps) solve past 10% of ADV on most rows
    (AAPL's sqrt breakeven is 0.82 of a day's volume, AVGO's 12x), so the established capacity is the domain
    edge, not the extrapolated figure. **HOLD-TIH.TO** (mean 1.2e-05 a step): band GBP 826..67,194, consumed
    BELOW its GBP 10,000 ceiling. **S-BG-10696** (0.2 fills a step): band GBP 54,215..400,668. **S-BG-15164**:
    GBP 1.18m established.
  * The registry: 0 of 61 schedules carry `impact_profile` or `impact_coefficient` (measured 2026-12-25), so the
    paper path is charged no impact and the whole modelled impact is subtracted (pinned by a twin).

## 7. Research (graded)

Full texts read this session (copies in the job scratchpad; the reading-list files cited by path and sha256
prefix, never committed):

| Grade | Source | Supports | Scope |
|---|---|---|---|
| A | Toth, Lemperiere, Deremble, de Lataillade, Kockelkoren, Bouchaud 2011, Phys. Rev. X 1, 021006 (arXiv 1105.1694, full, sha256 02816232) | I = Y sigma sqrt(Q/V), Y of order one; "delta in the range 0.4 to 0.7" across studies; established "for Q/V ranging from a few 1e-4 to a few %" | metaorders, futures and stocks; not single small orders |
| A | Bucci, Benzaquen, Lillo, Bouchaud 2019, Phys. Rev. Lett. 122, 108302 (arXiv 1811.05230, full, sha256 ff593600) | **linear** below phi ~ 1e-3, sqrt for 1e-3..1e-1; above 1e-1 "prone to strong conditioning effects"; crossover eta* ~ 1e-3 | ANcerno US equity metaorders |
| A | Chen & Velikov, "Zeroing in on the Expected Returns of Anomalies" (reading list `ssrn-3073681.pdf`, full, sha256 8e2cee63) | **AGAINST optimism**: 204 anomalies, spread costs alone take the average to 4 bps a month post-2005, "These results omit additional trading costs such as price impact"; capacity is a cost question that a spread-only charge understates | US equity long-short anomalies; no capacity solve |
| B | Arnott, Harvey, Markowitz 2019, J. Financial Data Science (reading list `JFDS-Arnott.indd.pdf`, full, sha256 9d9849d3) | crowding and "moving asset prices and shrinking the efficacy of the models through our own collective trading" (the row's item 5b) | protocol, no figures; Research Affiliates sells smart-beta strategies (the B note: two authors are its partners) |
| A (carried) | Kyle 1985; Almgren et al. 2005; Bouchaud et al. 2018; Zarinelli et al. 2015 — graded in `cost_registry.impact_beyond_touch_bps`'s docstring | linear small-Q impact; exponent 0.6; spread-only inside the touch; a LOGARITHMIC form argues against any power law | carried, not re-read this session |
| NOT USED | Novy-Marx & Velikov, "A Taxonomy of Anomalies and their Trading Costs" (DOI 10.3386/w20721, checked on Crossref) | break-even trading costs per anomaly | not read: asked of amos-assistant (addendum 1833 rule) |
| NOT USED | Frazzini, Israel, Moskowitz, "Trading Costs" (DOI 10.2139/ssrn.3229719, checked) | the source that argues costs and impact are far smaller than academic estimates, so capacity is larger | not read: asked; AQR sells funds, so a B with the interest named once read |
| NOT USED | Korajczyk & Sadka, "Are Momentum Profits Robust to Trading Costs?" (DOI 10.2139/ssrn.305282, checked) | break-even fund size under price impact | not read: asked |

Decided on A: the sqrt-family form and its exponent range (Toth), the linear regime and the two domain edges
(Bucci). Let B shape: crowding is a reason to carry a capacity at all (Arnott). Chen-Velikov (A, against) is why
the reading subtracts impact on top of the registry's spread and fees rather than treating the registry's cost
as all of it. Never leaned on C.

## 8. Reconciliation

The **code** has impact at a notional (`impact_estimate`, the registry's profile form) and two a-priori caps
(1% ADV, 5 bps a book walk), none tied to an edge. The **vault** (row CL-1312) asks for a sweep of notional
against measured impact. The **research** gives a form only for metaorders in 1e-3..1e-1 of ADV, linear below.
They disagree on what "measured" impact can mean here, and the cause is an **unbuilt intent** (the registry's
measured-profile seam has 0 profiles) plus a **scope** gap (the literature's domain starts above most of our
sizes). The reconciled picture: solve the breakeven under every published form, label each figure by domain,
bound the answer at 1e-1 of ADV, carry the lower-bound reading because capacity is quadratic in a noisy mean, and
decide nothing on it. When a profile is registered the wiring refuses that leg rather than double-charging.

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1312_capacity_sweep.py (written before the fix, run on HEAD
8a427af06 and seen to fail: every node, `capacity_sweep` absent, `research/data/R-CL1312/plants_on_head_8a427af06.txt`;
19 of 19 after). No figure, threshold or policy moves in a decision path, so no `mc_` gate is owed (drill step 13
is conditioned on one). The RED plants: a planted sqrt-law world whose breakeven must zero the net step return
(half positive, double negative); every form at its own size; capacity quadratic in the edge; a non-positive
lower bound NOT DEMONSTRATED; no edge is not a size; the most illiquid leg binds; a breakeven past the domain is
not a capacity; an owed exit charged; a registry-priced impact refused; the domain and the ceiling on the
record; the T2 wiring (fills inside the path, an odd count an owed exit, the informative steps). The twins: the
inverses round-trip and the crossover is continuous; absent inputs said, never zero; misuse refused; every
reading gates nothing; the volatility window reads only to the as-of day; a failure in the wiring recorded and
never raised; no registered schedule prices impact today.

Scenario check against the research: Toth's "visible depth understates a metaorder's cost" is why no book walk
stands in for the model; Bucci's linear regime is covered by its own form and the LOWER-bound label;
Zarinelli's logarithm is NOT among the forms (stated LIMIT, section 12).

## 10. Break-test (the seven items)

  * Reused holdout: none; the reading uses the T2 forward evidence only, never a development span.
  * Hindsight labels: the ADV and volatility windows end at the as-of day (twin).
  * Small N per cell: 38-88 informative steps; that is why the lower bound is carried, and today it
    demonstrates nothing (section 6). Reported, never hidden.
  * Uncounted trials: one reading per row, four forms all reported; no form is selected.
  * Cost differences: the mean is net of the registry's charges, which carry no impact (measured), so impact is
    subtracted once; a schedule that prices impact is refused (plant).
  * A settled ruling it re-opens: R-CL1192-1 (the ADV window) is reused, not re-asked; the 1% ceiling (a priori,
    unruled) is left exactly as it is.
  * An existing module it duplicates: `capacity_usd` solves a book walk against a fixed bps budget, a
    different question (no edge, no turnover); `zero_impact_ceiling_usd` bounds the zero-impact size. Neither is
    re-implemented; `SQRT_LAW_Y` is imported.

## 11. Pre-mortem

Assume this failed in a month. (1) Someone read `breakeven_sqrt_gbp` as a capacity on a hold row: guarded by
`established_capacity` and the UNKNOWN words past 1e-1 of ADV. (2) A profile got registered and impact was
charged twice: the wiring refuses the leg; the twin fails loudly. (3) The fill count was wrong on an averaged
leg (partial `qty` fills): the parity rule counts fill steps, not quantities, so a partial exit reads as a full
one; stated here as a LIMIT. (4) The reading was wired into the ceiling without a ruling: `gates: False` and the
classification above say it must not be.

## 12. Triangulation

**Agreement:** code (no edge-tied capacity anywhere; `budget_estimator` names its 1% a priori), vault (row
CL-1312) and research (Toth, Bucci, Chen-Velikov) agree a size bound must depend on the edge and the impact
form; they DISAGREE on domain: the research's forms start at 1e-3 of ADV and our pilots sit far below, so most
figures are labelled LOWER bound or bounded at 1e-1. LIMITS: Zarinelli's logarithmic form is not computed;
partial fills are counted as whole fill steps; the volatility is close-to-close, not Bucci's range estimator; no
book-walk profile informs any equity row.

## 13. Built (session A15, 2026-12-25, base 8a427af06)

  * `adaptive_apex/testing/capacity_sweep.py` (new): `capacity_reading` (four forms, breakeven per leg, binding
    leg, band, domain, established capacity, lower-bound reading, sweep, beside the ceiling), `impact_fraction`,
    `domain_of`, `daily_vol_from_closes`.
  * `scripts/t2_live_run.py`: `_budget_for` writes `rec["capacity"]`; `_capacity_for` reads the fills inside the
    path, the owed exits, each leg's ruled ADV and 20-bar volatility, and the registry's impact pricing.
  * What it does that the check does not require: the lower-bound reading, the domain label and bound, the
    binding leg, the owed exit, and the refusal of a double charge.

## 14. Learn

No human-found fault here. Step skipped by nobody; the first measurement exposed the hold rows' out-of-domain
breakevens, which produced the established-capacity bound before landing.
