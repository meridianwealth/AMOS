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

## 2. Step 2 — the sources, fetched and quoted from full text, graded (2026-12-22)

*How these were read.* A research leg briefed for full text only fetched each PDF on 2026-12-22 and
read the whole text. Session A8 then hashed the saved bytes (sha256, first 16 hex characters) and found
one quote from each in the pdftotext output of those bytes. The mirrors are named as such.

| Grade | Source (what it sells) | Fetched, sha256 | Quote (verbatim) | Bears on | Scope |
|---|---|---|---|---|---|
| A | Krishnamoorthy, K. & Thomson, J., "A more powerful test for comparing two Poisson means", J. Statistical Planning and Inference 119 (2004) 23-35 (sells nothing) | author page https://userweb.ucs.louisiana.edu/~kxk4695/JSPI-04.pdf, `5acf87353503228d` | *"The sizes of the C-test are always smaller than the nominal levels (for all the cases considered), which indicates that the C-test is too conservative."* and, of counts 0 against 3, *"Using the C-test, we computed the p-value as 0.2500. The E-test produced a p-value of 0.0884."* | O2's shape, a two-sample count test. Its power table gives n of about 12-14 per group for power 0.8 at a 3x rate ratio, and 89-95 at 0.8 against 0.5 | two-sample, pure Poisson, alpha 0.05; does not treat O1's one-sample shape (count against a fixed plan) |
| A | McLean, R. D. & Pontiff, J., "Does Academic Research Destroy Stock Return Predictability?", J. Finance 71(1), 2016, 5-32 (sells nothing) | mirror of the published version https://www.gwern.net/doc/economics/2016-mclean.pdf, `dda200d819c3091d` | *"The average predictor's long-short return declines by 26% out-of-sample."* and *"We find some evidence that portfolio returns to more persistent predictors decay less following publication, but the effect is not statistically significant."* | expected out-of-sample decay: a forward stage differs from its backtest without the strategy being broken | 97 US equity anomalies, returns and not trade counts; turnover is no significant predictor of decay |
| B | Wiecki, T., Campbell, A., Lent, J. & Stauth, J., "All that glitters is not gold", SSRN 2745220, 2016 (Quantopian sold a backtesting platform and allocated capital to the strategies it studied) | SSRN https://ssrn.com/abstract=2745220, read as the mirror carrying the SSRN footer https://c.mql5.com/forextsd/forum/208/All%20that%20Glitters%20Is%20Not%20Gold%20-%20Comparing%20Backtest%20and%20Out-of-Sample%20Performance%20on%20a%20Large%20Cohort%20o.pdf, `360e75f16124ccfd` | *"A multilinear regression of the logarithm of monthly turnover and the logarithm of user backtest days onto Sharpe ratio shortfall failed to reject the null-hypothesis for turnover (p=0.074)."* and *"it is possible that the weak correlation between IS and OOS mean returns we observe is due to a shifting market regime"* | **argues the other way:** a backtest-forward gap may be the regime; trading frequency did not significantly predict shortfall | 888 US-equity algorithms; one OOS regime; requires 6 months OOS by its own practice, not derived |
| A | Bacry, E., Mastromatteo, I. & Muzy, J.-F., "Hawkes processes in finance", arXiv:1502.04592v2, 2015, a review whose empirical claims are replicated across the studies it cites (sells nothing) | https://arxiv.org/pdf/1502.04592, `a4dd4a8e65c4491c` | *"The occurrence of correlated events implies an increase of the variance of NT with respect to its mean value (for a Poisson process, both quantities are equal so that one directly gets \|\|Φ\|\| = 0)."* and *"the trading activity (i.e., the market-order flow) seems to be long-range dependent"* | **argues the other way against a Poisson band:** clustered events are over-dispersed, so a Poisson band refuses correct processes too often | high-frequency market events; transfer to a daily rule's fills is untested |

**NOT USED** (abstract only, or not retrieved):
- Cameron & Trivedi 1990, J. Econometrics 46: abstract only, NOT USED.
- Bailey, Borwein, López de Prado & Zhu 2014: HTTP 403.
- Engle & Russell, ACD: HTTP 403.
- Cox & Lewis: a book, with no open copy.
- Harvey & Liu: not fetched.
- Yu et al. arXiv 2609.34510: saved, not read.

**What the full texts change against step 1.**
- **O1** (a family-plan Poisson band) has no source for its one-sample shape. Krishnamoorthy & Thomson
  bound its power: at our expected counts of 0.2 to 5 fills, only multi-fold departures can be detected.
  Bacry et al. say a Poisson band is too narrow if fills cluster. So both of O1's refusals in step 1 are
  as likely to be dispersion or a short span as a fault.
- **O2** (the spec's own backtest rate) has the right test shape: two-sample, exact (E-test). But it needs
  the in-sample count, which no store holds (step 1, G1).
- McLean & Pontiff and Wiecki et al. both treat a forward-backtest gap as expected, and neither finds
  trading frequency a significant predictor of shortfall.
- **No source gives a threshold for a promotion gate on trade count.** Any band or span floor would be
  a new number with no source basis.

## 3. Step 3 — the recommendation, stated before any pre-registration (2026-12-22)

**Recommendation: O4r. (b) stops reading MET and is recorded honestly. It gates nothing until the spec's
own in-sample rate is stored. The ruling asked is whether that holds.**

1. As BUILT by this recommendation (today it does not): `t2_promotion_gate`'s condition (b) would take the count in a stated UNIT (`fills`, legs) and an
   expected rate with its source. Where no expected rate exists, (b) reads **NOT CHECKED**, never MET,
   and it does not count toward `promote`. Until now an unchecked (b) passed as MET, and that stops.
   - A strategy is not refused for an unchecked (b). Refusing would be a new criterion with no source
     basis (step 2: no source gives a threshold).
   - It is not passed silently either.
2. The record carries what step 1 measured, as information read by no gate:
   - the fill count and the paper span;
   - the family plan's expected fills (2 x N x years, `sesoi.N`, its provenance named);
   - the ratio;
   - the exact one-sample Poisson tail probabilities.

   The 2 of 10 departures (S-BG-0239, S-BG-15164) then show in the status, not in a scratch census.
3. `t2_live_run` stops passing `(1, 10 ** 6)`. It passes the family-plan expectation as the
   INFORMATION above, and no range.

**Why, against each option.**
- **O1 (a family-plan Poisson band as a gate):** dropped. Its shape has no source (step 2). At 0.2-5
  expected fills a Poisson test detects only multi-fold departures (Krishnamoorthy & Thomson). A Poisson
  band is too narrow for clustered events (Bacry et al.). One of its two refusals rests on a 6-day span.
  Both would need new numbers, a band and a span floor, with no basis.
- **O2 (the spec's own in-sample rate, two-sample exact test):** the right shape. It is not buildable
  today, because no store holds the in-sample count. Kept as the successor: once T0 or the judge records
  the spec's development-window fill count, (b) can be an E-test. That is a later row and a later
  ruling, not this build.
- **O3 (a replay on the same window):** dropped. It duplicates T0 parity and cannot refuse.
- **O4 as first stated:** refined into O4r by stating the unit and making NOT CHECKED distinct from MET.

**What the mechanism does that the check does not require (R3).** The row asks that (b) stop being
unenforced. O4r also makes the gate's record truthful about every condition it did not check. It carries
the unit, and it carries the departure evidence where the owner can read it. Today none of these exists.

**What this asks Hussain.** Whether (b) may read NOT CHECKED and gate nothing until a spec's in-sample
rate is stored (O4r, recommended), or whether he wants a family-plan band now (O1, with a band and a span
floor he would set).

## 4. Step 4a — pre-registration (2026-12-22; committed before the gate script exists)

**Gate:** `scripts/mc_cl1171_b_not_checked.py`. It is committed alone, after this section and before any
results. It simulates the O4r rule as written in step 3 and does not import any build of it: there is
none yet.

**Worlds.**
- **(W-live)** The live census, read-only through the shared-read door: `data/tester/t2_status.json` and
  `data/forward/telemetry.jsonl`, exactly as `research/measure_cl1171_trade_rate.py` reads them.
- **(W-sim)** 2,000 random strategies per seed:
  - expected rate N uniform in [0.1, 12] round trips a year;
  - paper span uniform in [3, 180] days;
  - an in-sample rate present for half of them;
  - fill counts drawn from a Poisson at 2N x span for half, and from a negative binomial with the same
    mean and dispersion k = 1 for the other half (Bacry et al.: clustered events are over-dispersed; k =
    1 chosen a priori as strong clustering);
  - every other T2 condition drawn true or false at random, independently.

**Invariants (each exact: one violation in any world fails it; materiality is categorical, because the
claim is that (b) never MISREPORTS, not that it is right on average).**
- **I1.** (b) reads MET only where an expected in-sample rate is supplied. With none, it reads NOT
  CHECKED.
- **I2.** `promote` is identical whether (b) reads NOT CHECKED or is removed: an unchecked (b) neither
  passes nor refuses a strategy.
- **I3.** On W-live, the information fields reproduce the census to rounding: S-BG-0239 ratio 4.23 with
  P(X >= 9) = 0.00037, S-BG-15164 ratio 17.88, and the measurable count of 10 of 49.
- **I4 (report, not pass/fail).** The share of W-sim strategies a family-plan 99% Poisson band (O1)
  would refuse, split by Poisson and negative binomial worlds, and among spans under 30 days.

**Plants (each must turn its invariant RED).**
- `--plant-head-range`: (b) is `lo <= count <= hi` with (1, 10 ** 6), today's call. Turns I1 RED.
- `--plant-refuse-unchecked`: an unchecked (b) refuses. Turns I2 RED.
- `--plant-o1-band`: (b) is O1's 99% band on the family plan, counted toward promote. Turns I2 RED.

**Seeds:** fixed 1171 and 20261222; fresh by `--seed`. Figures reproduce exactly on a repeat.

**The results record** goes to `artifacts/mc_cl1171_b_not_checked/`. The results section cites this
pre-registration's commit.

**Scenario check after results:** the sources' scenarios are short spans (Wiecki: 6 months), clustering
(Bacry) and small-count power (Krishnamoorthy & Thomson). Each one maps to a W-sim axis above, and the
results say whether any is missed.

## 5. Step 4 — results, against the pre-registration 52c449aa, gate dd3624d2 (2026-12-22)

The gate was committed alone at dd3624d2, after the pre-registration 52c449aa, and run ONCE as committed.
There was no development run. Records are in `artifacts/mc_cl1171_b_not_checked/`.

| Run | Verdict | I1 violations | I2 violations | I3 (W-live) |
|---|---|---|---|---|
| O4r, seeds 1171 and 20261222, with W-live (`o4r_seeds_1171_20261222.json`) | **GREEN** | 0, 0 | 0, 0 | **True**: 10 of 49 measurable, S-BG-0239 ratio 4.23 and P(X >= 9) = 0.00037, S-BG-15164 ratio 17.88 |
| O4r, fresh seed 96412 (`o4r_seeds_96412.json`) | **GREEN** | 0 | 0 | not run |
| plant head-range | **RED** | 683, 686 | 298, 296 | not run |
| plant refuse-unchecked | **RED** | 0, 0 | 491, 501 | not run |
| plant o1-band | **RED** | 942, 931 | 56, 41 | not run |

**I4, reported (not pass/fail):** the share of CORRECT strategies a family-plan 99% Poisson band (O1)
would refuse. The counts are drawn from the plan itself, so every refusal is false.

| Worlds | Seed 1171 | Seed 20261222 | Seed 96412 |
|---|---|---|---|
| Poisson | 0.0% | 0.3% | 0.1% |
| Negative binomial, k = 1 | 10.1% | 8.7% | 9.0% |
| Spans under 30 days | 0.6% | 0.9% | 0.9% |

Under clustered fills, O1 refuses about ten times its nominal 1% of strategies that are working as
planned. That measures Bacry et al.'s caution, and it is why O1 stays dropped.

**Scenario check** (against the sources' scenarios, as pre-registered):
- **Short spans (Wiecki):** covered by W-sim's 3-180 days. Under 30 days the band rarely refuses at
  all, because it has no power (Krishnamoorthy & Thomson).
- **Clustering (Bacry):** covered by the negative binomial half.
- **Small-count power:** covered, with expected counts from 0.002 to 11.8.
- **Missed:** regime shift as a cause (McLean & Pontiff, Wiecki). No world models it, and O4r refuses
  nothing, so it cannot be refused wrongly. It is stated, not measured.

**Agreement:**
- **The legs agree:** code (`(1, 10 ** 6)` reads MET on every filled strategy, as the head-range plant
  shows), sources (no threshold has a basis; small counts have no power; clustering widens dispersion)
  and our simulation (O1 refuses about 10% falsely under clustering).
- **They disagree on one point:** the census shows 2 of 10 departures that may be real. O4r keeps them
  visible as information, and does not let a gate decide on a test the sources and the simulation say
  cannot be trusted at these counts.

**Dated note, 2026-12-22 (session A8, under the standing rule of ledger addendum 1833: a source counts only on its FULL text).** The R1 checker (`R-CL1171-1-trade-range-four-steps.refetch.json`) read S01-S03 as UNFETCHABLE and S04 as SUMMARY-ONLY. Its web tool returned the PDFs as binary or as a summary. So session A8 fetched each source raw with curl on 2026-12-22, turned it to text with pdftotext, and searched every section-2 quote, normalised for case, punctuation and line-break hyphens, in the text of the source it cites.

| Source | Bytes | sha256 (16) | Words | Quotes found |
|---|---|---|---|---|
| Krishnamoorthy & Thomson 2004 | 443,294 | `5acf87353503228d` | 4,815 | 2 of 2. The p-value sentence runs across a page break, with a figure caption between *"The E-test"* and *"produced a p-value of 0.0884."* |
| McLean & Pontiff 2016 (mirror) | 527,718 | `dda200d819c3091d` | 11,838 | 2 of 2 |
| Wiecki et al. 2016 (SSRN mirror) | 538,589 | `360e75f16124ccfd` | 5,975 | 2 of 2 |
| Bacry, Mastromatteo & Muzy 2015 | 917,995 | `a4dd4a8e65c4491c` | 20,864 | 2 of 2 |

Each hash equals the hash of the bytes the research leg read (section 2), so the leg and A8 read the same documents. The V1 record (`.verify.json`) verifies every figure claim of the results against the artifacts. Its UNVERIFIABLE lines are about code that O4r has not built yet (promotion_judge, t2_live_run). Those are what this note recommends, not claims about the present code.

**Simulation leg:** scripts/mc_cl1171_b_not_checked.py (R24 literal; results section 5, against the pre-registration 52c449aa). Declared 2026-12-22 by session A8 after verify_citations reported the line missing; the gate and its results are unchanged.
