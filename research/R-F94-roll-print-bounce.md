# R-F94 — Roll reads the vendor's Copenhagen bars' error as a spread (CL-331)

Session A9, worktree wt-A9, 2026-11-13. Cluster F94-ROLL-READS-PRINT-BOUNCE,
row CL-331. **Research complete; the build is PARKED FOR A RULING** (§6).
Scratch scripts and their output: the session scratchpad `f94/` (survey,
monthly, Brownlees-Gallo, simulation); every figure below is re-runnable
from the live cache named beside it.

## §1 Route (R4)

The claim, with its file and quote: the register row CL-331 (vault
`05-build/open-items.md`) — *"Roll on the vendor's 15-minute closes
IDENTIFIES print bounce as spread on a large cap: GMAB.CO reads 87.6 bps"*;
the code charged: `adaptive_apex/research/cell_cost.py`
`derive_non_us_equity`, *"THIN_ROLL where Roll (1984) on its own 15-minute
closes is IDENTIFIED: fees + that spread at its one-sided 99% upper bound"*.

1. Own cached data — **answered the mechanism** (§5). 2. The docstring of
`roll_identification` says IDENTIFIED means *"gamma1 is significantly
negative; the bounce is visible"*; it names serial dependence of the
efficient price as its stated gap and **does not name measurement error in
the series** — so step 2 does not explain the value (clause (b)). 3–4. The
consumer is `derive_non_us_equity` (and `derive_us_equity`, same rule); it
reads the figure as a quoted spread. 5–6. Record: F82's note §5 Agreement
logged it as its own fault. 7. Research, §3. **The defect claim SURVIVES**,
with a narrower cause than the row's wording (§2).

## §2 Differential

| Candidate | Evidence | Verdict |
|---|---|---|
| A. A few bad or auction prints | 268 reversal pairs > 1% carry **34%** of gamma1; the 20 most negative cross-products carry **6%**; 239 of 268 are intraday-to-intraday, not at the open or close. Brownlees & Gallo (2006) filter, k = 20/40/60, gamma 0 and 5 bps: GMAB 87.5 → 85.6..86.4 bps, NOVO-B 87.2 → 84.8..86.5, rho1 unmoved | **REFUTED** — cleaning cannot fix it |
| B. Pervasive per-bar error in the vendor's Copenhagen bars | Both CO names, every month since the vendor's 2020-10 start: rho1 −0.25..−0.51 (GMAB), −0.05..−0.49 (NOVO-B, one month +0.05). 1h reads the same spread (90.6, 81.6 bps): frequency-invariant, as a per-bar error must be. On 2025-11-03, GMAB's 15m closes 1830.754 and 1828.341 lie **below the exchange's official low 1834.5** (daily ohlcv) — not trade prices of that session. No other exchange shows it: median rho1 AS +0.002, XETRA −0.005, PA −0.006, SW −0.021, LSE −0.036, US −0.014 | **SUPPORTED** |
| C. A genuine 87 bps quoted spread | NOVO-B is among Europe's most traded names and reads the same 87 bps; a genuine spread of that size on two C25 large caps is not credible (C-grade prior, no in-session source) | not credible; not measured (no quote record for any non-US name) |
| D. Roll's test is wrong | The test is right about the series. Simulation (§5.3): a planted 87 bps bounce and a 5 bps spread + 43 bps iid per-bar error read **identically** | **the test cannot be repaired from within the series** |

## §3 Research, graded (A peer-reviewed/replicated · B practitioner, seller named · C anecdote · E pre-register)

Cited from the literature as known; **not re-read in this session** — the
load-bearing claim (D) is also shown by our own simulation (§5.3).

| Source | Grade | Finding used |
|---|---|---|
| Roll (1984), J. Finance 39(4) | A | gamma1 = −s²/4 under observed = efficient ± s/2, random-walk efficient price |
| Hasbrouck (2007), *Empirical Market Microstructure*, ch. 3, 5 | A | observed = efficient + u: Roll's moment identifies var(u), whatever u is |
| Hansen & Lunde (2006), JBES 24(2) | A | microstructure "noise" pools bounce, discreteness and recording error; second moments do not separate them |
| Aït-Sahalia, Mykland & Zhang (2005), RFS 18(2) | A | iid noise gives the same lag-1 signature at every sampling frequency |
| Brownlees & Gallo (2006), CSDA 51(4) | A | outlier deletion for isolated bad ticks — **argues the other way** (the cluster note's suggested route); measured here not to apply |
| Fong, Holden & Trzcinka (2017), Rev. Finance 21(4) | A | **argues the other way**: low-frequency proxies track spreads across global exchanges — but on exchange-sourced data, not a vendor's resampled bars |
| Jahan-Parvar & Zikes (2023) | A | already cited on `derive_us_equity`: low-frequency measures over-read liquid names |

## §4 Reconciliation

- **Code** (what runs): IDENTIFIED → charged as a quoted spread at its 99%
  bound, US and non-US alike.
- **Vault** (what was ruled): CL-224 / addendum 757 ruled Roll the thin-name
  estimator; CL-284 / addendum 765 ruled it applies *regardless of volume*.
- **Research**: Roll identifies the variance of whatever the series adds
  per bar. Each one is right about its own object. They disagree because
  the ruling assumed the vendor bar is a transaction price; for `.CO` that
  assumption is refuted on our own data (the 2025-11-03 bars outside the
  official range). **Cause: an assumption the data has since overturned**,
  scoped to one vendor and one exchange as far as measured.

## §5 Measured on this tree (derived from data)

Live cache `data/cache/` (read through `open_shared`), window
2025-10-19..2026-10-19 (F82's), 513 equity 15m series with ≥ 260 closes.

1. GMAB.CO: 7,842 closes, Roll 87.53 bps, z −28.6, rho1 −0.353 —
   reproduces the row. NOVO-B.CO 87.2 bps, rho1 −0.290.
2. The two CO names are the two most negative rho1 in the 513; the next
   are SPSK.US −0.212 and CHT.US −0.199.
3. **Simulation** (planted, seeds 11 and 12345, 7,842 bars, efficient sd
   40 bps a bar): bounce s = 87, no error → 87.0 / 88.0 bps, rho1
   −0.348 / −0.353; s = 5 + iid error sd 43.2 bps → 86.7 / 86.4 bps,
   rho1 −0.356 / −0.352; s = 5 alone → UNIDENTIFIED both seeds. **No
   statistic of the one series separates the first two worlds**, which is
   why a within-series fix (a cleaning filter, a tighter test, a shape
   statistic) would be building the check, not the gap.
4. Containment against the official daily range is a real fact but no gate
   number-free: 50% of the 513 have some 15m close outside their session's
   official range (median 0.05%), and US ADRs reach 100% from level
   mismatches. GMAB 10.1%, median excess 18.9 bps.
5. Daily EDGE (Ardia et al. 2024) is no witness for a large cap: MSFT 61.6,
   AAPL 18.4 bps.

## §6 Gap and Classification

**The gap (R3):** the system has **no independent witness of the quoted
spread for a non-US name**. In its absence it charges Roll's figure, which is
the series' per-bar error variance, as the spread; on vendor bars that carry
their own error that is an over-read of unbounded size (here ~101 bps a
round trip on GMAB and NOVO-B — every cell on both names is killed).

**Classification (drill step 6): STOP, PARK FOR THE SITTING.** Every route
that closes the gap is in the delegation interval:
- a quote witness for non-US names needs IBKR market-data entitlement for
  the exchange — **money**, and an extension of the account's quote sampler;
- a venue exclusion or a plausibility bound is **a new number or a new rule
  in a decision path**, it lowers a charge (the permissive direction), and a
  volume-based case **re-opens CL-284's settled ruling** (addendum 765).

Options for the ruling: (a) quote witness first (recommended); (b) declare
EODHD `.CO` intraday not a transaction series and charge FEES_OR_CONSTANT
there; (c) keep the over-charge and state it on the basis. Detail and break
tests in the ruling as sent to amos-assistant.

## §7 Pre-mortem

*Assume the fix failed in a month — why?* (a) a quote witness lands but
Nordic delayed quotes are sparse, so the quote case never reaches its minimum
sample count and the name stays on Roll; (b) a venue exclusion lowers CO to
the constant, a CO cell is promoted, and the real spread was wider than the
constant; (c) another vendor exchange starts carrying the same error and no
rule notices, because the exclusion was a list, not a measurement.

## §8 Break-test of the recommendation (seven items)

reused holdout — none, no figure fitted · hindsight labels — none · small
N — two names, stated: the finding is scoped to `.CO` · uncounted trials —
four filter settings and one simulation, all reported here · cost
differences — (a) costs a data entitlement, (b) lowers a charge on no
witness, (c) costs the two names' cells · settled ruling — (b) and any
volume rule touch addendum 765; (a) does not · existing module — the
quote sampler (CL-287) and `quote_record` exist; (a) extends them, it
duplicates nothing.

**Agreement:** code, ruling and research agree that Roll identifies
*something* on `.CO`; they disagree on what. Our data and the simulation
say per-bar vendor error, not a quote, and the literature says no
within-series statistic can settle it. Only an outside witness can.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Roll (1984), J. Finance 39(4) (line 44) |
| A | Hasbrouck (2007), *Empirical Market Microstructure*, ch. 3, 5 (line 45) |
| A | Hansen & Lunde (2006), JBES 24(2) (line 46) |
| A | Aït-Sahalia, Mykland & Zhang (2005), RFS 18(2) (line 47) |
| A | Brownlees & Gallo (2006), CSDA 51(4) (line 48) |
| A | Fong, Holden & Trzcinka (2017), Rev. Finance 21(4) (line 49) |
| A | Jahan-Parvar & Zikes (2023) (line 50) |
