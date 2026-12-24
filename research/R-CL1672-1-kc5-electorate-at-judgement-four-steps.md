# R-CL1672-1 — which electorate is KC5 handed at judgement? Four steps

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

**Four-step: step 3 of 4**

F01-JUDGE-VALIDATION-SET / CL-1672 (K03), session A12, worktree wt-A12, 2026-12-24. Residual of CL-1294
(addendum 2006): `judge_survivor`'s validation block records KC5 as a stated absence
(`research/validation_shadow.kc5_reading`), so a crypto cell is judged without the question KC5 asks.

## The question

* **What is ruled:**
  * KC5's METHOD is ruled: `research/cross_asset_validation.evaluate`, a majority of the effective electorate
    (R-KILL-6, ratified 2026-08-27).
  * Its UNIVERSE is not. R-KILL-6's own text: *"It does NOT repair SS8's universe qualifier, which stays open
    as a SS46.3/SS51 act."*
  * The module carries the qualifier's defect in its own words: *"§8 qualifies assets as 'top-10 coins by
    HISTORY LENGTH', and maximum drawdown is monotonically non-decreasing in history length — so the qualifier
    systematically penalises the longest-history assets on the very metric KC1 measures."*
* **A contradiction between two owners (R4 (a)), and it is a finding:** `validation_shadow.kc5_reading` calls
  the electorate *"KC5's ruled electorate (R-KILL-6; §8 Phase 2, top-10 coins by history length)"*. The ruling
  says the qualifier is NOT ruled.
* **Ruling R-CL1672-1:** which set of other series is a judged crypto cell's KC5 electorate in the loop, and
  over which span is each member's KC1 vote taken?
* **What does not change:** the block stays recorded only (`gates` False). No door reads it.

## 1. Step 1 — each option broken alone on the stores

### The options

* **O1 — the literal qualifier:** the ten cached crypto daily series with the longest history.
* **O2 — the qualifier inside the screen:** the ten longest-history series among the section 8 spot-route
  assets (`crypto_screening.group_of` = A, the ten of the Approval Pack plus the forty of addendum 134).
* **O3 — the Approval Pack's own ten:** `GROUP_A_SPOT_ROUTE` (BTC ETH XRP SOL ADA LINK AVAX DOT ATOM XLM), a
  list cited to a primary source and fixed before any KC5 result.
* **O4 — leave it absent:** keep the stated absence until a §46.3 act settles the qualifier (today's state).
* **Span, for O1-O3 (S1 and S2):**
  * **S1:** each member's KC1 vote on its own full history, as `run_specifications` does offline.
  * **S2:** each member's vote over the CANDIDATE's development window, the same dates the cell was fitted on.
    A member that does not cover that window is excluded and named.

### The measurement

Derived from data. The stores are `data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl` and
`data/cache/*-USD_CC_daily.csv` under `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`. Script
`research/cl1672/measure_cl1672.py` (read-only), output `research/cl1672/measure_2026-12-24.json`:

* **Judged crypto rows by month:** 2026-09 1,937; 10 86; 11 67; 12 13. Four carry an inputs manifest. KC5's
  cost in the loop is therefore small at today's rate (about 13 cells a month), and the question matters for
  volume only if creation turns back to crypto.
* **355 crypto daily caches. The ten longest:**

  | Asset | Bars | §8 group |
  |---|---|---|
  | BTC | 6,008 | A |
  | LTC | 5,550 | A |
  | XRP | 4,888 | A |
  | DOGE | 4,741 | **B** |
  | DASH | 4,694 | A |
  | XMR | 4,582 | **unscreened** |
  | OMNI | 4,575 | **unscreened** |
  | XLM | 4,522 | A |
  | USDT | 4,313 | **unscreened, a stablecoin** |
  | ETH | 4,157 | A |

  Next come ARB 4,147 (A), TX, SC and DCR, the last three unscreened.
* **ARB's cache begins 2015-05-21.** Arbitrum's token dates from 2023, so the cached `ARB-USD` is either
  another asset under the same ticker or a vendor error. A history-length rank would admit it on the wrong
  series. This is noted as a data finding, not this row's.
* **The Approval Pack's ten, by history:**

  | Asset | Bars | First bar |
  |---|---|---|
  | BTC | 6,008 | 2010 |
  | XRP | 4,888 | 2013 |
  | XLM | 4,522 | 2014 |
  | ETH | 4,157 | 2015 |
  | LINK | 3,381 | 2017 |
  | ADA | 3,369 | 2017 |
  | ATOM | 2,825 | 2019 |
  | SOL | 2,447 | 2020 |
  | DOT | 2,315 | 2020 |
  | AVAX | 2,314 | 2020 |

### Each option broken

* **O1 breaks.**
  * Five of its ten are not spot-route assets: DOGE is research-only, and XMR, OMNI, USDT and the next three
    are unscreened.
  * A stablecoin has no buy-and-hold return to beat. KC1's ratio needs `r_b > 0`, so USDT casts a structural
    FALSE, and the electorate is padded with a guaranteed no.
  * It inherits the length defect in full.
  * And a rank on cache length admits a ticker collision (ARB above).
* **O2 breaks on two counts.**
  * The rank still runs on cache length, so it admits ARB's 2015 series.
  * It still carries the length defect under S1.
* **O3 holds on the stores.**
  * Every member is screened, cited and fixed in advance, and all ten caches are present and current.
  * It is not "by history length", so it departs from §8's qualifier. Adopting it IS the §46.3 act the ruling
    left open, which is why this is an ask.
* **O4 holds and is the default.** It costs the question itself: every crypto cell stays unasked.
* **S1 breaks:** this is the defect the module names, with members' spans running from 2,314 to 6,008 bars.
* **S2 holds:**
  * every member's vote is on the same dates as the candidate's fit, so the length bias does not arise;
  * the holdout is not read (R-CL1294 pre-mortem 3);
  * the members not covering the window are excluded and named.
* **S2's cost:** a cell whose development window starts before 2020 votes on fewer than ten members. Under
  O3 a window from 2017 leaves seven and one from 2015 leaves four. `MIN_ASSETS = 3` refuses fewer than
  three.

### Classification

* The electorate is the universe of a kill criterion: R-KILL-6 leaves it as a §46.3/§51 act. **STOP: an ask.**
  Nothing is built on it until it is ruled.
* The block stays recorded only, so no decision path moves either way.

### Left open for the sources

* Does the cross-asset replication literature choose its universe by history, by a fixed list, or by
  liquidity?
* Does it take votes over a common window or over each asset's own span?

## 2. Step 2 — graded sources, full text, at each break

Read in full by a research leg on 2026-12-24. Quotes are as the fetch returned them.

| Grade | Source | Read from | At which break | Scope |
|---|---|---|---|---|
| A (published J. Finance 77(2), 2022; **read: the April 2019 working paper**) | Liu, Tsyvinski & Wu, *Common Risk Factors in Cryptocurrency* | https://cowles.yale.edu/sites/default/files/2022-10/LiuTsyvinskiWu2019%20COMMON%20RISK%20FACTORS.pdf , full text | O1/O2 against O3: how the universe is chosen | cross-sectional factor portfolios, not a single-asset rule replicated; no Sharia screen |
| A (two authors at AQR, which sells trend funds) | Moskowitz, Ooi & Pedersen, *Time series momentum*, JFE 104, 2012 | https://fairmodel.econ.yale.edu/ec439/jpde.pdf , full text; doi:10.1016/j.jfineco.2011.11.003 | O3 and S2: a fixed liquid list over a common window. **It also argues the other way** (a pooled panel, not a vote) | futures, not crypto |
| B (Lund WP 2025:9, not peer-reviewed; both authors at Hilbert Group, which sells investment management) | Bermin & Holm, *Limiting Distribution of the Maximum Drawdown for Brownian Motion with Positive Drift* | https://lup.lub.lu.se/search/files/232813145/WP25_9.pdf , full text | S1 against S2: the length defect | arithmetic Brownian motion, constant drift and volatility |

**NOT USED** (full text not obtained): Hudson & Urquhart, Ann. Oper. Res. 297 (2021); Hsu, Taylor & Wang, J.
Int. Econ. 102 (2016); Magdon-Ismail et al., J. Appl. Prob. 41 (2004), abstract only.

### At the breaks of O1 and O2: does any source rank its universe by history length?

* **No source read does.**
* Liu, Tsyvinski & Wu use a size threshold that includes dead coins: *"We consider all of the coins with market
  capitalizations above one million dollars"* and *"Coinmarketcap lists both active and defunct
  cryptocurrencies, thus alleviating concerns about survivorship bias."*
* Moskowitz, Ooi & Pedersen use a fixed list: *"These instruments are among the most liquid futures contracts
  in the world"* (s2.1, Appendix A).
* Liu et al. also show the universe moves the answer: *"the long-short momentum strategy in the below median
  size group only generates 0.6 percent weekly returns which is not statistically significant"* (s5.2). So the
  choice of universe is a choice about results, and it must be fixed before them.
* That supports O3's form: a list fixed in advance. It does not support O3's particular ten. Neither source
  screens for Sharia, and the ten are §8's.

### At the break of S1: is the length defect real?

* **Yes, in the stated model.** Bermin & Holm (B), quoting Magdon-Ismail et al. (2004, NOT USED): *"E[D̄(T)] ∼
  σ²/2μ (ln μ²T/2σ² + C)"*, where expected maximum drawdown grows with the horizon.
* Their worked example puts the 90% quantile at about 52.3% at ten years and about 70.5% at a hundred years.
* So on unequal spans (S1), members with equal drift and volatility cast different KC1 votes. This corroborates
  the module's own statement.
* A common window (S2) removes the span term. It does not remove differences in drift or volatility, and it
  should not: those are what the vote is about.
* **Scope:** this holds in Brownian motion with Gaussian increments. Crypto's fat tails are outside it, so the
  grade is B, and it shapes the choice but does not decide it.

### The other way

* Moskowitz, Ooi & Pedersen's headline is pooled: *"Stacking all futures contracts and dates, we run a pooled
  panel regression"* (s3.1). Each instrument also enters with whatever months it has inside the common window
  (*"each available month from January 1985 to December 2009"*, s4.1).
* That argues against a strict S2, which drops a member that does not cover the whole window. It argues for
  "a common outer window, members entering as their data allows".
* It also argues that a per-asset vote is not the only form of cross-asset evidence. The vote form, though, is
  R-KILL-6's ruled METHOD and is not re-opened here.

### By option

* **O1:** no source supports it, and the length defect applies.
* **O2:** the same rank-by-length objection applies.
* **O3:** the form (a fixed, pre-declared list) is supported by Moskowitz et al. and by Liu et al.'s finding
  that the universe moves results. The membership is §8's.
* **O4:** no source speaks to it. It leaves the question unasked.
* **S2:** supported by both A sources' common window. Moskowitz et al. let members enter as data allows, which
  is S2's partial-coverage cost (step 1) recast as a refinement for step 3.

## 3. Step 3 — refine, and the recommendation

### Dropped, with the step that dropped them

* **O1** is dropped at step 1, and step 2 gives it no support:
  * five non-spot-route members;
  * a stablecoin that casts a structural no;
  * a ticker collision;
  * the length defect.
* **O2** is dropped at step 1 (it ranks on cache length and so admits the ARB collision). No source ranks by
  history (step 2).
* **S1** is dropped at step 2: the length defect is corroborated (Bermin & Holm, B), and the module already
  states it.

### Refining S2: the cost measured, and a refinement

* **The measurement.** Derived from data: `data/loop_state/bg_failures.jsonl`, the 80 crypto rows judged
  2026-10 to 2026-12 that carry a consumed span. Output `research/cl1672/dev_window_starts_2026-12-24.txt`.
  * The first bar of the series handed to the judge falls in these years: 2010 1; 2011 1; 2013 1; 2014 7;
    2015 3; 2016 5; 2017 13; 2018 13; 2019 15; 2020 15; 2021 4; 2022 2.
* **Under strict S2** (a member votes only if it covers the whole development window):
  * the 10 cells whose window starts in 2014 or earlier have fewer than three O3 members, and
    `MIN_ASSETS = 3` refuses them;
  * a 2017 window has four members, and only a window from 2021 has all ten.
  * So strict S2 discards most of the electorate on most cells.
* **S2′ (the refinement): the common window.**
  * The vote is taken over the intersection of the candidate's development window with every member's
    history. For O3 that starts 2020-08-21, DOT's first bar.
  * All ten members, and the candidate on its own asset where it is a member, vote on the SAME dates. The
    span term of the length defect is absent by construction, and every cell keeps ten votes.
  * An intersection shorter than 60 bars is reported as unevaluable with its length. The 60 is
    `run_specifications`' own per-asset floor (`if len(d) < 60: continue`), reused, not chosen here.
* **The cost of S2′** is that it reads only the shared part of the window, about five years on today's
  data. The candidate's early span is not re-voted. KC5 asks whether the rule holds ELSEWHERE, not whether it
  held early, so the cost falls on a question KC5 does not ask.
* **Against Moskowitz et al.** (step 2, the other way): their members enter as data allows. That is the
  partial-coverage form, and it puts unequal spans back, which is the defect. It is kept as the named
  alternative S2″ and not recommended.

### The recommendation

* **RECOMMENDATION O3 + S2′:**
  * the judged crypto cell's KC5 electorate is the Approval Pack's ten (`crypto_screening.GROUP_A_SPOT_ROUTE`,
    cited to §8 row 1);
  * each member's KC1 vote is taken over the intersection of the candidate's development window and every
    member's history, at least 60 bars or unevaluable;
  * the vote is weighted by R-KILL-6's ruled method, unchanged;
  * the candidate's own asset votes only if it is one of the ten;
  * it is recorded in the validation block, `gates` False;
  * no door reads it; it is never computed on the holdout.
* **For other classes,** the stated absence stays (no ruled electorate). For the record, the ruling would fix
  §8's qualifier for the loop's use.
* **Option O4 (keep the absence) is what holds until it is ruled. It is the default.**

### Break-test before adopting (addendum 411's seven), on O3 + S2′

1. **Reused holdout:** none. The window is the development window, and the holdout is read by the judge
   only.
2. **Hindsight labels:** the list was fixed by the Approval Pack before any KC5 result, and its basis is the
   screen, not performance.
3. **Small N per cell:** ten votes on a few blocs (crypto co-moves). The effective electorate may be two or
   three, so the bar is one to one and a half votes. This is stated in the record (`effective_electorate`)
   and not hidden, and it is a property of the ruled method, not of this choice.
4. **Uncounted trials:** KC5 runs once per judged row, after the verdict. It is not a selection step, so it
   adds no trial to the family.
5. **Cost differences:** each member's KC1 is charged the member's own registry cost. An unregistered member
   raises `CostScheduleAbsent` and is excluded and named, never charged zero (the registry's no-silent-zero
   rule).
6. **A settled ruling it re-opens:**
   * R-KILL-6 leaves the qualifier open, so this is the open act, not a re-opening.
   * It departs from §8's literal "top-10 by history length". **That departure is exactly what is asked.**
7. **An existing module it duplicates:** none. It calls `cross_asset_validation.evaluate` and
   `run_specifications`' KC1 ratio rule (`r_s / r_b >= KC1_MULTIPLE`). The build would lift that rule into a
   shared function rather than copy it.

**Ask R-CL1672-1, on this recommendation, to Hussain via amos-assistant.** Until it is ruled, nothing is
built and the absence stands.

## 4. Step 4 — pre-registration

* **When:** written and committed BEFORE the gate exists.
* **The gate:** `scripts/mc_rcl1672_1_kc5_span.py`, committed alone after this section. It prints to stdout and
  writes no file. Where the gate must differ from this section, the results say so and why.
* **The question it settles:** S2′ rests on the length defect. The module states it for maximum drawdown, and
  Bermin & Holm (B) derive it for maximum drawdown. KC1, though, votes on a RATIO: the strategy's
  return-over-max-drawdown against buy-and-hold's on the same span (`run_specifications.rpm`,
  `KC1_MULTIPLE` 1.25). Length grows the drawdown on both sides, so whether it moves the VOTE is unmeasured.
  The gate measures it.

**THE PATH (same in both arms, R-24):**
* `run_specifications`' own `rpm` and the KC1 rule `r_s and r_b and r_b > 0 and r_s / r_b >= KC1_MULTIPLE`,
  imported, not copied.
* **RED arm (S1):** each asset votes on its own full span.
* **GREEN arm (S2′):** every asset votes on the trailing common window, the last `L_min` bars, which is the
  shortest asset's span.

**THE WORLD (grade E: drawn, not the estate's):**
* Each asset's daily log returns are i.i.d. normal, σ = 0.04, μ = 0.0005. These are a priori, crypto-like
  daily figures, and nothing decides on their size.
* **Spans:** L ∈ {2,314, 3,369, 4,522, 6,008} bars, the O3 caches' own lengths for AVAX, ADA, XLM and BTC
  (step 1). There are 500 assets per span per seed.
* **The strategy:**
  * in the market (s_t = 1) or out (s_t = 0), with the state drawn each day;
  * with probability `p` it equals 1[r_t > 0], and otherwise it is a fair coin;
  * the strategy's return is s_t · r_t;
  * **EDGE** is p = 0.06 (a small timing edge). **NULL** is p = 0.
* **Truth, fixed by the world:** every asset of one world has the same edge, so the vote rate should not
  depend on span.

**SEEDS:** fixed 1672 and 20261224, plus one fresh seed per run from `--seed N`. The gate refuses a fixed seed
there, and prints the fresh one.

**CRITERIA, fixed now.** The band is 0.04, chosen a priori: about 2.5 binomial standard errors of a
difference of two rates at n = 500 each, near 0.5 (√(2 · 0.25 / 500) ≈ 0.032, rounded up).
* **M1 (the defect is material on the vote):** under S1 in EDGE, the vote rate at L = 6,008 minus the rate at
  L = 2,314 has absolute value ≥ 0.10, in every seed.
* **M2 (S2′ removes it):** under S2′ in EDGE, every pair of spans' vote rates differs by ≤ 0.04, in every
  seed.
* **M3 (the twin, NULL):** under S2′ in NULL, every pair differs by ≤ 0.04, in every seed.
* **M4 (the arm sees the edge):** under S2′, the EDGE vote rate exceeds the NULL rate by ≥ 0.10, in every
  seed. Otherwise the common window is too short to see the edge, and that is the finding.

**THE DECISION RULE:**
* **M1 to M4 hold on all three seeds:** O3 + S2′ stands as the recommendation, for Hussain, unbuilt.
* **M1 fails** (the defect is immaterial on KC1's ratio): S2′'s motivation fails. The recommendation becomes
  O3 + S1, which keeps each member's full span and costs nothing, and the module's own warning is recorded as
  immaterial for the vote.
* **M2 or M3 fails:** S2′ does not do what it claims, and it is dropped.
* **M4 fails:** the window is too short. S2″ (members enter as their data allows, Moskowitz et al.) is then
  re-examined, with its unequal spans measured by M1.
* Whichever way it goes, it is recorded under section 5 as found.

## 5. Step 4 results — run 1, recorded as found

* **The run:** `py -3.14 scripts/mc_rcl1672_1_kc5_span.py --seed 917403` on 2026-12-24, 40 s.
  * The gate is d853c2dc7, committed alone after the pre-registration 55d5636bf.
  * Output: `research/cl1672/gate_run_2026-12-24.txt`.
  * The fresh seed was 917403.

| Criterion | 1672 | 20261224 | 917403 (fresh) |
|---|---|---|---|
| M1, S1 EDGE: rate(6008) − rate(2314), needs ≥ 0.10 | +0.182 HOLDS | +0.274 HOLDS | +0.190 HOLDS |
| M2, S2′ EDGE: widest pair, needs ≤ 0.04 | 0.028 HOLDS | **0.068 FAILS** | **0.058 FAILS** |
| M3, S2′ NULL: widest pair, needs ≤ 0.04 | 0.014 HOLDS | 0.022 HOLDS | 0.026 HOLDS |
| M4, S2′: EDGE − NULL, needs ≥ 0.10 | +0.466 HOLDS | +0.454 HOLDS | +0.450 HOLDS |

**What was found:**
1. **The length defect is material on KC1's VOTE (M1), and its sign is the OPPOSITE of the module's statement.**
   * With an edge, the pass rate rises with span: 0.58–0.63 at 2,314 bars and 0.80–0.85 at 6,008.
   * In NULL it falls slightly (0.12–0.16 to 0.12–0.13).
   * So under S1 a long-history member is MORE likely to pass on the same edge. The cause is that the edge
     compounds against a drawdown that grows only logarithmically.
   * `cross_asset_validation`'s docstring says the qualifier *"systematically penalises the longest-history
     assets"*. That holds of maximum drawdown alone, not of KC1's ratio. **A contradiction between the module
     and the measurement (R4 (a)), recorded as a finding.**
   * Its practical reading: under S1, an electorate ranked by history length (O1, O2) favours passing. That is
     one more break of those options.
2. **M2 FAILS on two of three seeds. By the pre-registered rule, S2′ is DROPPED as recommended.**
   * The criterion is not changed (R3).
   * What the failure shows: under S2′ the four span buckets are drawn from ONE distribution by construction
     (every asset votes on its last 2,314 bars of i.i.d. returns). So the spread is sampling.
   * The band of 0.04 was sized from ONE pair's standard error, √(2 · 0.25 / 500) ≈ 0.032. The criterion,
     though, takes the WIDEST of six pairs among four rates.
   * That reading is made after the result and is NOT used to decide: the band is the pre-registration's.
3. **M3 and M4 hold.** S2′ shows no span pattern in NULL, and it sees the edge.

**What follows:**
* By section 4's rule, S2′ is not recommended on this run, and the ask is **not** presented on O3 + S2′.
* The next act is a SECOND registration, written and committed before its gate runs. Its band comes from the
  distribution of the widest pair under the null of equal rates, chosen a priori. It uses new fixed seeds, and
  it is counted as the second trial of this question.
* S1 stays dropped (M1).
* O3 stands: nothing in run 1 touches the choice of members.

**Four-step: step 4 results run 1 recorded; re-registration owed before READY.**

## 6. Step 4 — second registration (trial 2 of this question)

* **When and where:** written and committed BEFORE the gate takes it. The gate is the same file, with
  `--registration 2`. Registration 1's constants are kept unchanged, so run 1 reproduces as it was.
* **Unchanged from section 4:** the path, the world, the spans, μ and σ, EDGE and NULL, and M1 and M4 with their
  thresholds.
* **Changed, each with its basis:**
  * **n = 2,000 assets per span** (was 500). Chosen a priori to narrow the sampling spread, and fixed before
    any run of registration 2.
  * **The band for M2 and M3 is 0.05.**
    * Derived: under equal true rates, the widest pairwise gap among four independent rates is the RANGE of
      four normals.
    * Its 99% point is 4.406 standard deviations, computed by simulation in this session (200,000 draws, seed
      5). The tabled studentized-range value for k = 4 with infinite degrees of freedom is about 4.40.
    * The standard deviation of one rate at the worst case p = 0.5 is √(0.25 / 2,000) = 0.0112.
    * 4.406 × 0.0112 = 0.049, rounded up to 0.05.
    * So a correct S2′ fails a seed with chance at most about 1%, and fails one of three seeds with chance at
      most about 3%.
  * **Seeds:** fixed 16722 and 20261225, plus one fresh seed. Registration 1's seeds are refused.
* **The decision rule is section 4's,** read against these criteria.
* **Trials counted:** this is the second registration of the question. Both runs are reported, and whichever
  way run 2 goes, run 1's M2 failure stays on the record beside it.

## 7. Step 4 results — run 2 (registration 2), and the recommendation it leaves

* **The run:** `py -3.14 scripts/mc_rcl1672_1_kc5_span.py --registration 2 --seed 448219` on 2026-12-24.
  * The gate is 4c52df21f, committed after registration 2 (a9f6406a2, amending the pre-registration 55d5636b) and
    before this run.
  * Output: `research/cl1672/gate_run2_2026-12-24.txt`.

| Criterion | 16722 | 20261225 | 448219 (fresh) |
|---|---|---|---|
| M1, S1 EDGE: rate(6008) − rate(2314), needs ≥ 0.10 | +0.182 HOLDS | +0.189 HOLDS | +0.227 HOLDS |
| M2, S2′ EDGE: widest pair, needs ≤ 0.05 | 0.033 HOLDS | 0.046 HOLDS | 0.034 HOLDS |
| M3, S2′ NULL: widest pair, needs ≤ 0.05 | 0.006 HOLDS | 0.016 HOLDS | 0.013 HOLDS |
| M4, S2′: EDGE − NULL, needs ≥ 0.10 | +0.462 HOLDS | +0.443 HOLDS | +0.462 HOLDS |

**Both trials, read together:**
* **Across six seeds and two registrations, M1 holds every time (+0.18 to +0.27).** A member's own span
  moves its KC1 vote materially, and in the direction of PASSING on longer history.
* Under the second registration's band, S2′ shows no span pattern (M2, M3), and it still sees the edge
  (M4, about +0.45).
* **Run 1's M2 failures stay on the record.** They are consistent with registration 1's band being one pair's
  standard error against a widest-of-six criterion. That reading is not proof, and the record carries it as a
  reading.
* The second registration was written before its run, and it is counted as trial 2.

**The recommendation of section 3 stands: O3 + S2′.**
* The electorate is the Approval Pack's ten spot-route coins.
* Each member's KC1 vote is taken over the intersection of the candidate's development window and every
  member's history, at least 60 bars.
* It is recorded only, `gates` False, and R-KILL-6's method is unchanged.

**The findings that go with it:**
* (a) `validation_shadow.kc5_reading` calls the qualifier ruled, and R-KILL-6 says it is not.
* (b) `cross_asset_validation`'s docstring gives the length defect the wrong sign for KC1's vote: it holds of
  drawdown alone.
* (c) The cached `ARB-USD` begins in 2015, years before Arbitrum's token existed.

**Scope of the gate:** i.i.d. normal returns with one timing-edge model (grade E). Crypto's fat tails,
volatility clustering and co-movement are outside it. It settles the SPAN question only, not the choice of
members.

**Four-step: step 4 of 4**
