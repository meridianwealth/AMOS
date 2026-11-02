# R-CL481 — a hold verdict chosen with hindsight, and what it may do (F15 / CL-481)

Session adaptive-apex-oneclick-prod-8a, 2026-11-02, cluster `F15-PREMIUM-AND-BUCKET-ROUTE`. The literature
pass and the backward measurement are session prod-49's, handed over when it stood down and credited here.
Records: `artifacts/cl481_pit_hold/` (both pre-registrations, their hashes, both runs) and
`artifacts/mc_cl481_hold_selection/` (the gate). Module: `adaptive_apex/research/hold_selection.py`.

## 1. Station 1 — the row re-verified (2026-11-02)

| The row says | Measured | Outcome |
|---|---|---|
| 34 `route: hold-premium` passes, 2026-10-29 | 34 in `data/loop_state/bg_passes.jsonl`: 33 equities, 1 crypto (`BTC-USD.CC`), all `run_on` 2026-10-29 | LIVE |
| 170 hold failures, all on MinTRL | 170 in `bg_failures.jsonl`, every one `sample_sufficiency: FAILED` (165 equity, 5 crypto) | LIVE |
| every pass is a name alive today | every one of the 34 is first recorded in the universe between 2026-09-01 and 2026-09-18; their holdouts began between 2017-10-03 and 2023-01-30 | LIVE, and SHARPER: every holdout began years before the name was selected |
| "the bias is survivor-only, not performance-picked" | **not established.** SPUS constituency requires current S&P 500 membership, which conditions on size and so on past performance (look-ahead in Banz and Breen's sense), and the 2026-08-30 screen postdates every holdout window (prod-49) | RESTATED |
| no row owns the question | the row's money path is LIVE: all 34 are in `data/tester/registry.jsonl` (`scorecard_status: passed`, 2026-10-29) and `data/tester/t1_state.jsonl` holds each with `pending: "enter"` | RESTATED, more urgent |
| the magnitude is UNMEASURED | measured below, on the only point-in-time roster the estate holds | CLOSED by measurement |

The forward stage does not read creation's scores (`grep` over `adaptive_apex/testing/`: no reader of
`dev_psr`, `g2_creation_score` or holdout Sharpe). So the contaminated object is creation's VERDICT and what it
SELECTS into paper. The forward evidence after admission is clean by construction.

## 2. The literature, graded (decide on A; B shapes; C never leans)

| Grade | Source | What it decides here |
|---|---|---|
| A | Bessembinder 2018, JFE 129(3), read from the accepted manuscript: *"just 42.6% of common stocks … have a buy-and-hold return … that exceeds the return to holding one-month Treasury bills"* (ms p.2); the median lifetime buy-and-hold return is *"–2.29%"* (ms p.18); Still Trading stocks beat bills 60.1% of the time (ms p.19); a decade's beat-bills rate rises *"from 47.8% with single-stock holdings to … 93.1% with 100 stocks"* (ms p.26) | survival alone lifts the base rate by 17.5 points in the same data, and the premium belongs to the portfolio, not the single name |
| A | Bessembinder, Chen, Choi & Wei 2023, FAJ 79(3), SSRN version: *"55.2% of U.S. stocks and 57.4% of non-U.S. stocks, underperform one-month U.S. Treasury bills"*; *"Following Shumway (1997), we set the final return … to -30%"* | the pattern replicates across 64,000 global stocks, so it is not a US-only artefact |
| A | Shumway 1997, JF 52(1), full text: *"omitted delisting returns that average about -30 percent"* (p.340); and against: *"buy-and-hold calculations are less susceptible to the delisting bias than are CAR calculations"* (p.338) | a departed name's last trade is not its exit; δ = −0.30 is the decision variant, bounded at 0 and −1 |
| A | Brown, Goetzmann, Ibbotson & Ross 1992, RFS 5(4), abstract only: survivor truncation *"gives rise to the appearance of predictability"* | survivor truncation manufactures an apparent premium |
| A | Banz & Breen 1986, JF 41(4), abstract only: look-ahead and ex-post selection *"imply different conclusions"* | a database's admission rule can carry the result |
| **A, AGAINST** | Chan, Jegadeesh & Lakonishok 1995, JFE 38(3), abstract only: *"Selection bias on Compustat is not a severe problem"* for top-quintile NYSE-Amex portfolios | the bias is small for LARGE, DIVERSIFIED, point-in-time portfolios. It says nothing for one name chosen today, and is why a BASKET is recorded and not held here |
| **A, AGAINST in direction** | Siegel 2006, FAJ 62(1), abstract only: the original 1957 S&P 500, held with every later death, beat the updated index | the clean design: fix the list FIRST and hold every name. That is a point-in-time selection, which is what this module requires |
| B (not peer-reviewed; the authors sell nothing) | Breen & Korajczyk 1995, abstract only: *"The postulated selection bias does not seem to be important for samples restricted to NYSE/AMEX firms"* | as Chan et al.; shapes the basket LIMIT only |
| C | a QuantConnect forum figure of "roughly 1.5–2% per year" S&P survivorship inflation | sets nothing but the forward measurement's materiality floor, said so in its pre-registration |
| E | a skewed-equity null world for the hold route (`research/R-F15-premium-and-bucket-route.md` §5: *"was not planted: LIMIT, owed as a pre-registered experiment"*) | run here on REAL point-in-time data instead of a planted world (§3) |

## 3. The measurements — pre-registered, hashed before each run, on our own stores

Both read `artifacts/breadth_pit_cache` (EODHD adjusted closes 2010-01-01..2026-08-21, departed names included)
and membership reconstructed by `adaptive_apex/data_vendors/index_membership.py`. Both drive the estate's own
`hold_returns`, `boundary_for_dated`, `nominate_hold` and `judge_hold`. Nothing is registered in the live pool.

**Backward (prod-49, archived at `artifacts/cl481_pit_hold/pit_hold/measure_cl481_pit_hold.py`):** T0 = 2011-01-03; PIT = the roster then, SURV = its
survivors, NOW = today's roster applied backwards (the estate's own construction).

| Arm | Screened | Nominated | Final pass | Mean ann. log return | Share negative |
|---|---|---|---|---|---|
| PIT | 502 | 27.5% | 4.78% (24) | 6.1% | 15.3% |
| SURV | 295 | 40.0% | 6.44% (19) | 12.7% | 2.7% |
| NOW | 499 | 42.5% | 6.01% (30) | 13.9% | 2.4% |

NOW − PIT: nomination **+15.0 points, 95% CI [+9.0, +20.6]**; final pass +1.2 points, CI [−1.4, +4.0], under the
pre-registered 5-point floor: **NOT MATERIAL** on the primary statistic. The MinTRL door absorbs most of the
bias at this N (which is why 170 hold failures all fail it). 41% of the 2011 roster had left the index by 2026.

**Forward (this session, archived at `artifacts/cl481_pit_hold/forward/measure_cl481_forward.py`):** at T ∈ {2014-01-02, 2016-01-04, 2018-01-02,
2020-01-02}, the route on data up to T only, then each name's 5-year forward return against the equal-weight
buy-and-hold of the same roster; a departed name exits at last price × (1 + δ).

| δ | PIT passes' pooled 5-year excess (n = 90) | 95% CI | NOW passes vs the PIT benchmark | Inflation (NOW − PIT) |
|---|---|---|---|---|
| 0 | +0.119 | [−0.020, +0.264] | +0.276 | +0.158 [−0.064, +0.375] |
| **−0.30 (decision)** | **+0.111** | **[−0.035, +0.260]** | **+0.306** | **+0.195 [−0.024, +0.413]** |
| −1.0 | +0.092 | [−0.074, +0.260] | +0.374 | +0.281 [+0.045, +0.523] |

Per T at δ = −0.30, the PIT passes' mean excess is −0.180, −0.219, +0.302 and +0.144: the sign flips. **H1 reads
NOT INFORMATIVE by the pre-registered rule.** A point-in-time pass does not reliably pick a better single name.
The estate's construction makes the passes read about 20 points better over five years, significant once
departures are priced at a total loss.

**What NOT INFORMATIVE means here, and its power.** The pooled standard error is about 0.075, so the test
detects a true 5-year excess of about 0.21 (about 4%/yr) with 80% power. A smaller real edge is not excluded.
The decision rests on that plus the conservative default the pre-registration fixed, the per-date sign
instability, and the A literature: it is "not shown", not "shown absent".

## 4. The simulation — `scripts/mc_cl481_hold_selection.py`

Planted worlds where the answer is known (pre-registration in the gate's artifacts folder, sha256 55b7956a…,
frozen 2026-11-02T13:32:14Z before the decisive runs). Decisive run on the live tree: 3 fixed seeds (20261102,
481, 7) plus the fresh seed 20261103 (the run day's spelling collides with fixed seed 20261102), 300 worlds
each, 7,430 to 7,782 pass rows per seed, 1,558 to 1,653 held by the oracle and 92 to 113 point-in-time hold rows
per seed as the twin. Every miss and false-hold count is 0, so I1–I6 hold. I5: on the live ledger (57 rows) the
module holds 34 and the oracle 34. I6: the real intake holds a planted 2017-holdout AAPL.US hold under the wait
and leaves its 2099 twin alone. Each of the four plants reads RED on its own invariant (admit-any I1,
absent-as-pit I1, hold-all I3, instrument-key-only I4). Record: `gate_seeds_20261102_481_7_20261103.json`. The
simulation proves the MECHANISM; §3 decides what it is FOR.

## 5. Reconciliation — where the three sources disagreed, and why

* **R-F15 §5 against this note.** R-F15's MC-2 world found single names nominated by the bucket verdict RETAINED
  more than baskets, *"because that world's carriers are persistent"*. Real point-in-time data (§3) show no
  reliable forward excess for a single-name pass. The disagreement is the world, not the code: a planted
  persistent carrier is exactly what the A literature says single names are not (skewness 154.8, median
  lifetime −2.29%). The real-data measurement decides.
* **The backward and forward measurements.** The final pass rate barely moves (backward), yet the passes'
  apparent quality is inflated (forward). Both are true: MinTRL screens on LENGTH and so filters roughly the
  same COUNT of names in either universe, but which names pass, and how good they look, is the survivor
  construction's.
* **R-F15-2 (provisional) cites the equity premium for single-name holds.** Israel & Moskowitz measure the
  premium in diversified portfolios, and Bessembinder shows it does not transfer to a single name. That
  contradiction between owners is the finding (R4 (a)). It is resolved here by the rule, not by editing
  R-F15-2: a single-name hold must be selected point-in-time, while a class basket (CL-401) carries the premium
  the citation actually supports.
* **The vault's intent against the code.** Addendum 533 R4 OPENED the hold route (CL-74). This note does not shut
  it: hindsight verdicts stand as records, the screen and the judge run unchanged, and a point-in-time selection
  nominates as before.

**Agreement:** the three legs agree that a single-name hold verdict over a universe chosen after its holdout
cannot stand as evidence for a paper slot. The A literature says survival and later admission inflate a single
stock's record and the premium is a portfolio property. Our own point-in-time data show no reliable forward
excess even for an honestly made pass, and roughly 20 points of inflation from our construction. The simulation
shows the rule holds exactly what it should and nothing else. They DISAGREE with R-F15's planted world, and the
real data decide. They do NOT settle the 34 already in paper, which is a ruling of a different kind (§6).

## 6. Rulings

**R-CL481-1 (self-resolved, PROVISIONAL, under Hussain's in-session delegation of 2026-11-02; IN FORCE,
AWAITING PRESENTATION).** The row's question (1): a hold verdict over a survivor-only universe STANDS as a
record and does NOT nominate. A single-name hold pass nominates only when its instrument entered the universe
on or before its holdout began. The module records the basis on every judged hold row, and the forward stage's
intake holds a HINDSIGHT pass by name. The row's question (2): the hold screen is NOT required to run on a
point-in-time roster built from the delisted list before it may pass anything. Point-in-time data exist only for
the S&P 500; even point-in-time passes measured NOT INFORMATIVE; and the forward-only rule is the point-in-time
condition stated on the estate's own dates. **Break test:** §3 (both measurements), §4 (all plants RED);
revert by one constant (`HINDSIGHT_NOMINATES`).

**RAISED for Hussain, NOT self-resolved — the 34 already in paper.** They were admitted before this rule. Their
forward record from 2026-10-29 is clean evidence (the forward stage reads no creation score). Removing them is
an act on the forward book, and the one mechanism for it, `config/void_evidence.yaml`, is pinned by
`scripts/mc_cl395_void_reach.py`'s live leg to exactly the two MXNZAR ids. A void here would turn that gate RED,
a §46.3 repair that may not ride with a build. Options: (A) keep them in paper as the forward test of exactly
this question; (B) void them after a §46.3 repair of that live leg. **Recommendation: (A).** Paper holds no
capital, the forward record is the one honest measurement of a hindsight pass, and no new hindsight pass can
join them.

## 7. Limits, stated

* S&P 500 large caps only: no point-in-time roster exists here for the non-US equities or crypto. Those classes
  are held by the same rule on their own dates, not by a measurement of their own.
* Membership is reconstructed from Wikipedia (`RECONSTRUCTION_CAVEAT`). Mergers are not separated from failures;
  δ = 0 bounds the merger case.
* The first universe record (2026-09-01) can postdate a 2026-08-30 admission. This errs toward HINDSIGHT, and
  every holdout began years earlier, so no verdict moves.
* A basket's selection basis is RECORDED, never gated. Baskets have no paper route (CL-401), and the A sources
  against put portfolio-level selection bias small. CL-401's build should carry it.
* A draft of this note said the forward stage judges a buy-and-hold with no benchmark, so a T2 pass could read
  market drift as edge, and that it would be logged as a fault. Routed before logging (R4, step 2), it does not
  survive: `adaptive_apex/testing/promotion_judge.py` `t2_promotion_gate` promotes on parity, trade count, cost
  containment and a live route, and its own docstring says *"No returns anywhere (T-R11)"*. No return figure
  reaches promotion, so there is no benchmark to be missing. Nothing was logged.
