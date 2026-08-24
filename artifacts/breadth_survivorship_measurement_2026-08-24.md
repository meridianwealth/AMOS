# Breadth survivorship bias — measured, not argued

**Date:** 2026-08-24
**Question:** does the S&P 500 breadth series' survivorship bias change S023's signal?
**Answer:** the bias is real and directional. It does not change the signal.

---

## What was wrong

`data/backtests/s023/sp500_breadth_daily.csv` is built from *"all 503 tickers
in the CURRENT (2026) S&P 500 constituent list"*, applied backwards across
2015–2026. The builder's README called that out honestly — *"a
survivorship-bias-style approximation, not a measurement"* — and recorded
point-in-time constituents as *"confirmed unavailable from both EODHD and
IBKR"*.

**Both statements were true and the conclusion drawn from them was not.** No
vendor sells us the constituent history, but the membership CHANGES are
published. Current roster + dated change log reconstructs membership at any
past date. That route was never tried.

Three things made the defect survivable:

1. **The caveat lived only in prose.** The provenance sidecar — the thing a
   consumer actually reads — said nothing about it. That is how the bias
   reached a scored result.
2. **The tell reads as a quality signal.** `breadth_build_summary.json`
   records *503 of 503 tickers succeeding, zero failures*. A survivorship-free
   build of the same window fails on ~5 of 726, because delisted names
   genuinely stop reporting. Zero failures is the fingerprint, not the
   assurance.
3. **The daily total drifts and nobody read it as evidence.** 458 mean over
   the first 250 days, 499.6 over the last — today's members that had not yet
   listed in 2015, not index turnover.

**233 companies** were S&P 500 members during the window and are absent from
the biased build entirely.

---

## How it was measured

Membership reconstructed by `adaptive_apex/data_vendors/index_membership.py`
from Wikipedia's roster plus its 407-row dated change log. Prices from EODHD
for **726 tickers** — 502 current plus 233 departed — of which 721 returned
data, 4 were empty and 1 failed.

**Fetching the departed names needed a guard change.** `eodhd_adapter`'s
truncation check refuses a short series and cannot distinguish a page cap from
an acquisition, so it was blocking exactly the collection that removes the
bias. `fetch_ohlcv` gained `expect_delisting=True`. Verified against known
acquisition dates: AGN→2020-05-08, BHI→2017-07-03, CBS→2019-12-04,
AET→2018-11-28, ANTM→2022-06-27.

Three breadth series computed over the same 2,922 comparable days, differing
only in which names are members on each date.

| definition | mean ratio | stdev |
|---|---|---|
| current roster applied backwards (biased) | 0.5258 | 0.2336 |
| Wikipedia point-in-time | **0.5226** | 0.2344 |
| hanshof 2015 snapshot | 0.5220 | 0.2346 |

| comparison | mean difference | max abs | rho |
|---|---|---|---|
| biased vs Wikipedia PIT | **+0.00320** | 0.0824 | 0.99673 |
| biased vs hanshof | +0.00382 | 0.1114 | 0.98977 |

### The signal itself

Zweig breadth thrust — 10-day EMA travelling from below 0.40 to above 0.615
within 10 trading days — is what S023 actually trades:

| definition | thrusts, 2015–2026 |
|---|---|
| current (biased) | 14 |
| Wikipedia PIT | 14 |
| hanshof | 15 |

---

## Reading

**The bias is real and it points the way survivorship predicts.** The biased
series reads high by 0.32 percentage points, consistently, against both
independent reconstructions. Names leave the index for underperforming;
dropping them inflates the advance/decline ratio. Direction confirmed.

**It is far too small to move the signal.** rho 0.9967, and the thrust count
is unchanged. Breadth is a ratio over ~490 names, and the correction adds and
removes a handful of names per date whose net effect largely cancels.

**The two independent reconstructions agree with each other more closely than
either agrees with the biased build** — 0.5226 vs 0.5220, against 0.5258.
That is the check on the reconstruction: two differently-sourced membership
histories converging is evidence the reconstruction works, not just that it
runs.

**So the correction is adopted because it is correct and free, NOT because it
changed a verdict.** Under R3, where a build does not move the verdict, that
is the finding. S023's breadth signal was not inflated in any way that
mattered, and this is now measured rather than assumed in either direction.

---

## What was built and what still limits it

Emitted: `data/backtests/s023/sp500_breadth_daily_pit.csv` (2,922 rows,
2015-01-05 → 2026-08-21) with a sidecar carrying `RECONSTRUCTION_CAVEAT`,
`supersedes`, and per-date membership counts (490–502). The biased file is
**retained as evidence** and its sidecar amended in place to record the bias,
per the append-only discipline: overwriting it would leave the repo looking
correct and destroy the record that it once was not.

**The reconstruction's horizon is measured, not assumed.** The log's oldest
row is dated 1976-07-01, and returning that as the horizon would let
`members_on("1980-01-01")` answer confidently with something close to today's
roster — the bias reappearing through the very property meant to bound it.
Density is measured instead: every completed year from 2011 carries 16–30
changes, every year before it 13 or fewer, and 1977–1993 are absent entirely.
The horizon computes to **2011-01-01** and moves on its own if Wikipedia's
history improves.

*A first draft set the density threshold at 10 and was wrong in the direction
that matters: it admitted 2009 and 2010 on 13 and 11 recorded changes against
a real index turnover of ~20–25 names a year — years the log has heard of and
does not cover. 15 is about two thirds of true turnover.*

### Stated gaps

- **Membership is reconstructed, not licensed.** Wikipedia's change history is
  community-maintained; a change it omits leaves a name wrongly in or out.
- **Rename drift is unresolved.** FISV→FI, BNY→BK, MRSH→MMC. A handful of
  names on a handful of dates.
- **Agreement with hanshof degrades going back** — 97.2% in 2025, 81.9% in
  2015. Both reconstructions are weakest exactly where the window is oldest.
- **hanshof is a 2015 snapshot held fixed**, not a full PIT series, so its
  column is a sanity check on the others rather than a third measurement.

Pinned by `tests/test_index_membership.py` (23 tests), including the
regression guard for the parse failure that produced a "reconstructed" S&P 500
with 172 members and looked like a result.

---

## Decline register

`fred_adapter.py` and `index_membership.py` entering the surface fired
`test_decline_staleness`. All 31 declines re-read and cross-checked
mechanically against the quantities these modules supply: **0 hits of 31**.
Neither is a runtime mechanism; every remaining decline is blocked on a
concept Apex does not declare or an oracle limb needing an order Apex never
sends. Recorded at `VERIFIED_ON = "2026-08-24"`.

One thing changed that is not a verdict: C1/C4 assert Apex declares no market
regime, and a regime declaration needs an input to declare from. That build
was blocked on data nobody had; it is now blocked on a build.

**Suite: 2,879 collected, 2,873 passed, 6 skipped.**
