# R-F115 — a basket hold's paper route, and the pooled conventions it needs (CL-401)

Session A10, worktree wt-A10, 2026-11-16. Cluster F115-BASKET-PAPER-ROUTE,
dispatched RESEARCH ONLY to station 3 (ruling-blocked). **Nothing is built.**
This note carries the drill's sections 2-15 for the row, one own measurement,
one new fault (CL-744) found on the way, and the ruling the build waits on.

## Route (R4, step that answered)

**The defect claim, with its file and quote.** CL-401: *"A basket hold the
bucket verdict nominates and the hold doors PASS has no paper route"*.
`adaptive_apex/research/premium_stage.py`, module docstring: *"a basket pass
is RECORDED in `BUCKET_RECORD` with `final_pass` and never written to the
pass ledger"*.

1. Own cached data: the live `data/loop_state/bg_bucket_verdicts.jsonl` holds
   two rows, both `verdict` UNMEASURED, run 2026-10-29. **No basket has ever
   been judged**, so no live basket waits on this route today (ledger 1084's
   LEFTOVERS says the same: *"no basket has been judged yet"*).
2. The docstring declares the gap deliberately (a LIMIT), naming R-CL-27.
3. Provenance and scope: R-CL-27 (`adaptive_apex/governance/ruling_register.py`)
   reads *"A multi-instrument strategy is permitted only if the family
   mechanism == cross_sectional ... AND pooled conventions are ruled for this
   bucket version"*. **Answered here, by a contradiction (R4 clause (a)):**
   `family_mechanism.py` rules `"buy_and_hold": "time_series"`, so R-CL-27's
   FIRST condition refuses a basket hold outright, not only its second. The
   row and the cluster's mechanism name only the second. 533 R4 opened the
   bucket-verdict route whose only multi-member output is that basket. Two
   owners disagree; the contradiction is the finding, not a question of which
   is right.
4. Consumers: `testing/intake.py` `verify` admits pass-ledger rows only;
   `VerifiedStrategy.instruments` exists; `scripts/t1_paper_run.py` already
   steps a multi-leg row LEG BY LEG (`legs_of`, `leg_key`, R-CL-26 per-leg
   keys); `testing/multi_slots.py` (T-R21) and `testing/composition.py`
   (T-R19) already treat a multi at the scheduler and the composition test.
5. Store: as in 1.
6. Ledger: addendum 892 logged CL-401 with *"Needs a ruling YES (R-CL-27's
   pooled conventions for a basket hold)"*; 911-913 ratified R-F15-1/2/3 and
   none of them is this; CL-697's ruling (ledger note f5c169cc, *"basket of
   4"*) is a ONE-RULE-OVER-FOUR-INSTRUMENTS creation object, not a hold of a
   bucket, and does not answer it. **No disposition exists (R2 checked).**

## Differential (step 4)

* **G-a, the reader.** Only the hand-off is missing: copy a basket
  `final_pass` row into the pass ledger with `instruments` and the engine's
  per-leg stepping does the rest. *Evidence against:* the engine would trade
  each member as its own buy-and-hold leg: 1/N at inception, never
  rebalanced. That is not the object the judge scored (G-b).
* **G-b, the object.** The judged basket is not an investable object.
  `hold_route.hold_returns` returns LOG returns; `premium_stage` judges
  `basket = R.mean(0)`. The cross-member mean of log returns is the log
  return of a GEOMETRIC-average index (the Value Line Geometric shape), which
  no account holds. Every investable 1/N basket earns more than it by
  Jensen's inequality, about half the cross-sectional variance a bar.
  Measured below: 3.5 %/yr of log growth on the equity group, 16 %/yr on
  crypto.
* **G-c, the ruling.** R-CL-27 refuses the object by its first condition
  (time_series). With no ruling, no build is honest.

**What separates them:** G-a alone would trade an object the judge did not
score (the F102 principle, a pass trades its judged object, breaks). G-b is
real but is a design input to the build. G-c gates everything. **The gap is
G-c plus G-b; G-a is the build's easy part.**

## Gap (R3, step 5)

**Missing:** a ruled convention for a bucket-verdict basket hold. It needs
whether R-CL-27 governs the basket at all, the weights, the rebalance
cadence, what happens to a member that fails screening, the data gate or
listing, and that the judge scores the same object the paper engine trades.
After that, a paper route that trades it.
**What the system does today:** it judges a geometric index, records a pass
in the bucket record, and stops. On the live cut it never gets that far
(CL-744 below).

## Classification (step 6)

**STOP class, parked for the sitting.** A new creation and testing object
(a basket the paper engine trades), the universe (which members trade), a
NEW NUMBER in a decision path (the rebalance cadence; the judge's basket
object), and a settled ruling's reading (R-CL-27). Research only. The ask
goes to amos-assistant.

## Pre-mortem (step 7)

Assume the built route failed in a month. Why?
1. The judge and the paper engine scored different objects, so the forward
   test "failed" a basket the holdout passed (G-b unfixed).
2. A member delisted or was refused by the data gate mid-life and the basket
   silently became N-1 with no record, or got a replacement: survivorship
   re-entering by substitution (R-CL-27 forbids re-selection).
3. Crypto turnover at 80 bps/side ate the premium under a daily rebalance.
4. A single-name hold already in paper (34 admitted 2026-10-29, BTC-USD among
   them) and the basket held the same instrument twice. T-R21 exclusivity
   covers live slots only.
5. Nothing ever reached the route because the verdict never re-reads
   (CL-744).

## Research, graded (step 8)

| Source | Grade | What it says (quoted where read) | Use here |
|---|---|---|---|
| DeMiguel, Garlappi & Uppal (2009), *Review of Financial Studies* 22(5), "Optimal versus naive diversification" | A | 1/N, rebalanced, is not beaten out of sample by 14 optimising models across seven datasets | Weights: 1/N is the defensible default; already cited by R-CL-28 |
| Plyakha, Uppal & Vilkov (2012 working paper; published in a 2021 Springer volume, ch. 9 per the publisher link), "Why does an equal-weighted portfolio outperform value- and price-weighted portfolios?" | A (peer-reviewed volume; the working-paper figures read, the published version's not checked) | The abstract (read from the EDHEC page): *"the equal-weighted portfolio with monthly rebalancing outperforms the value- and price-weighted portfolios"*. Summaries of the paper report alpha falling from 175 to 117 to 80 bps/yr at 1-, 6- and 12-month rebalancing, attributed to the contrarian rebalance | The rebalance is part of the object. A convention that drops it is a different strategy |
| Chambers & Zdanowicz (2014), "The Limitations of Diversification Return" (read from the working paper of 2014-03-04, HEC Montréal copy; the *Journal of Portfolio Management* version not checked) | A, **argues the other way** | *"We demonstrate that diversification return is not a source of increased expected value. However, portfolio rebalancing can be an effective mean-reverting strategy. Any enhanced expected value from rebalancing emanates from mean-reversion rather than from diversification or variance reduction."* | Paying for a FASTER rebalance buys expected value only where members mean-revert. So daily rebalancing is not owed, and its cost is real |
| Bessembinder (2018), *JFE* (already in the estate, addendum 1022) | A | The premium is a portfolio property; most single stocks underperform bills | Why a basket, not its members, is the object; why members are never re-selected |
| Elton, Gruber & Blake (1996), *RFS*, survivorship bias in mutual fund performance | A (cited, not re-read here) | Dropping dead members biases returns up | A member that leaves realises its last return. It is never dropped retroactively or replaced |
| Chen & Cai (2025), arXiv 2501.12841, 1/N vs optimised in crypto with costs | B (preprint, not peer-reviewed; sells nothing found) | Under daily and weekly rebalancing with costs, 1/N's net mean is negative in its sample | Shapes: crypto rebalance cost is first-order |

Decided on A. B shapes the crypto cost point only. No C source used.

## Reconciliation (step 9)

* **Code against vault.** The vault (R-CL-27, R-CL-28, T-R19, T-R21) wrote
  its multi rules for a SPAWNED rule run over a set. The code's only
  multi-member creation output is the bucket-verdict basket, which 533 R4
  opened later. **Why they disagree: unbuilt intent meets a later route.**
  R-CL-27 predates 533 R4 and never contemplated a basket hold. Under
  R-CL-28 a basket hold IS BH_B, so "M beats BH_B" compares it with itself.
  Under R-CL-29 all of it is `passive` and the router credits it nothing.
* **Code against research.** The code's basket object (mean of log returns)
  is neither the literature's rebalanced 1/N nor a buy-and-hold 1/N. **Why:**
  `hold_returns` was built for one instrument, where log returns sum
  correctly over time; averaging them ACROSS instruments is the step that
  changes the object. A single-name assumption carried into a cross-section.
* **Vault against research.** R-CL-27's *"membership frozen at spawn ... a
  decayed member dropped from sizing, never re-selected"* agrees with Elton,
  Gruber & Blake and Bessembinder. The membership half of the conventions is
  in effect ALREADY ruled, for spawns.

## Own measurement (step 10) — derived from data

`scripts/measure_cl401_basket_conventions.py`, run 2026-11-16 on the live
cut `ebkt-2026-10-01` (`data/prospecting/bucket_cut_v1.json`), the live
daily cache, and the loop's own data gate of 2026-11-16
(`data/loop_state/bg_data_gate.json`, `ready` members only). **Development
window only** (the stage's own `boundary_for_dated` split), so no holdout is
read. Net of the paper engine's side cost (`SIDE_COST_BY_CLASS`: equity 5.51
bps, crypto 80 bps). Record: `artifacts/cl401_basket_conventions/measure_2026-11-16.json`.

| group | members | dev window | J (judged) | BH (1/N, held) | M21 (1/N, every 21 bars) | D1 (1/N, every bar) |
|---|---|---|---|---|---|---|
| equity | 70 (12 refused by the gate) | 2022-01-10 .. 2025-09-10, 852 bars | Sharpe 0.71, log growth 10.7 %/yr | 0.92, 14.2 % | 0.91, 14.1 %, cost 0.24 % total | 0.93, 14.4 %, cost 0.66 % |
| crypto | 41 (43 refused by the gate) | 2023-08-16 .. 2026-01-21, 890 bars | 0.19, −11.9 %/yr | 0.42, +4.3 % | 0.43, +5.1 %, cost 4.9 % | 0.39, +1.9 %, cost 15.7 % |

Tracking error of each candidate against J (annualised): equity BH 2.5 %, M21
0.5 %, D1 0.2 %; crypto BH 11.3 %, M21 3.3 %, D1 1.6 %. BH's largest member
weight at the window end: equity 5.8 %, crypto 11.7 % (1/N is 1.4 % and
2.4 %).

**Readings.**
(1) The judged object understates every investable basket: by about 0.21
Sharpe on equity and 0.22 on crypto. A basket the judge passes would pass
under any of the three. A real basket can FAIL the judge and pass as an
investable 1/N (G-b). The bias is conservative, but it is a bias.
(2) On equity the cadence does not matter (all three within 0.02 Sharpe).
On crypto, daily rebalancing pays 15.7 % in fees over 2.4 years and is the
worst of the three. Monthly and held are within 0.015 Sharpe.
(3) **One window per class: this ranks nothing between M21 and BH.** It
shows only that a monthly cadence's cost is not prohibitive and a daily one's
is on crypto.
(4) Before the gate filter, the raw cache gave crypto D1 a volatility of
581 %/yr. JUP-USD.CC carries a 686x one-day jump on 2025-06-03, a
wrong-asset file the gate already refuses (`splice_seam` 6.55, identity
1317x; addendum 226 named JUP). **A basket reader that does not take the
gate's members inherits it.**

**Stated limits:** members are filtered by TODAY's gate (hindsight for a
2023-2025 window; a live nomination uses the gate of its own day); the stage
also restricts to the labeller's dates, which the script does not; the cost
is the paper engine's flat side cost, not the registry's per-member
schedule.

## Simulation (step 13) — owed at the build, not run here

The cadence is a policy, and a pre-registered simulation is owed before the
build adopts one. Its shape: planted 1/N worlds with and without
cross-sectional mean reversion (Chambers & Zdanowicz's condition), at equity
and crypto cost, N 6 to 80. Compare BH, M21 and D1 on (i) net Sharpe and (ii)
tracking error to the object the verdict judged. Plants: a no-reversion world
where D1 must not beat BH net, and a judge-object plant where J must read
below M21 by about half the cross-sectional variance. Not run at station 3
because the ruling may remove the object entirely (option (a) below).

## Break-test of the recommendation (step 14)

* **Reused holdout:** the measurement reads the development window only.
  HOLDS.
* **Hindsight labels:** membership by today's gate. Stated. The convention
  asked for uses the gate at nomination. HOLDS as stated.
* **Small N per cell:** one window per class. It cannot rank M21 against BH,
  and the recommendation does not claim to. It rests on A sources and the
  object's identity, not on this table. HOLDS.
* **Uncounted trials:** the four conventions were computed on development
  data but none is CHOSEN by its result (the choice below is a priori: the
  literature's convention, and that the verdict claimed an equal-weight
  bucket). No convention is a judged trial. HOLDS, provided the build does
  not choose by these numbers.
* **Cost differences:** flat side cost against the registry's per-member
  schedule. Crypto is Kraken taker at 80 bps for every member. A build must
  use the registry. Stated.
* **A settled ruling it re-opens:** R-CL-27's membership clause is kept
  whole. Its mechanism clause is NOT re-opened by me. It is put to Hussain
  as a contradiction with 533 R4. 533 R4 itself stands.
* **An existing module it duplicates:** none if built on the existing
  per-leg stepping (`t1_paper_run`), `averaged_position.rebalance`, T-R21's
  footprint and exclusivity (`multi_slots.py`) and the stage's judge. A new
  multi-leg engine would duplicate them.

## The ruling owed (for Hussain, via amos-assistant)

**R-CL401-1. Does R-CL-27 govern a basket the bucket verdict nominates, and
if a basket may trade, on what conventions?**

* **(a) No paper route.** R-CL-27 refuses it (buy_and_hold is time_series).
  The bucket verdict stays a reading. A BUCKET_WIDE pass is recorded and
  closes CL-401 as WON'T BUILD. Cheapest. It discards the bucket premium 459
  found (both planted premium buckets passed only as baskets).
* **(b) RECOMMENDED. A bucket-verdict basket is not a spawn.** R-CL-27's
  mechanism clause does not reach it, and its membership clause does. The
  pooled conventions are:
  * (1) equal weight 1/N of the members frozen at nomination (A:
    DeMiguel-Garlappi-Uppal);
  * (2) rebalanced to 1/N every 21 bars (the convention the A sources test;
    chosen a priori; the daily cadence refused on cost, measured above);
  * (3) a member the data gate refuses, or that is delisted or fails
    screening, realises its last return and leaves. Its weight is spread
    over the rest at the next rebalance. It is never replaced (R-CL-27's own
    clause; Elton-Gruber-Blake). The basket retires below 3 members (the
    stage's existing `MIN_BUCKET_MEMBERS`, not a new number);
  * (4) the judge scores THIS object: simple-return 1/N rebalanced every 21
    bars, turnover charged on the registry. It replaces the geometric
    `R.mean(0)`, so the paper twin trades what was judged;
  * (5) R-CL-28's comparison is vacuous for it (M = BH_B) and is recorded
    as such; R-CL-29 reads it all as `passive`;
  * (6) T-R21 exclusivity extends to PAPER for a basket and a single-name
    hold on the same instrument. Its twin's (T-R19) singles basket is the
    members' own holds.
* **(c) As (b) but held, never rebalanced.** Cheapest to build (the engine
  steps it today). The object drifts away from equal weight (crypto's top
  member at 11.7 % against 2.4 % after 2.4 years), so it stops being the
  bucket-wide object the verdict claimed.

**Recommendation: (b).** Basis: A sources for (1) to (3); (2)'s 21 bars is
chosen a priori, with the cost measured (derived from data, above). (4)
follows from the estate's own F102 rule. **Untested part:** the simulation
above is not run, and (b)(2) against (c) is not separable on our one window.
**Harm if wrong:** a paper slot holding a basket. Paper holds no capital,
and the live order stays the operator's act.

## Agreement (step 15)

**Agreement:** code, vault and research agree that a bucket-wide premium is
a PORTFOLIO property (Bessembinder; 459's planted buckets; the verdict's
design), that members are frozen and never re-selected (R-CL-27; Elton et
al.), and that 1/N is the weight (DeMiguel et al.; R-CL-28's BH_B). They
DISAGREE in two places, each with its cause: R-CL-27's mechanism clause
against 533 R4's route (a ruling written before the route existed: unbuilt
intent), and the judge's geometric object against every investable basket
(a single-instrument convention carried into a cross-section). Our
measurement adds what neither document had: the size of the judge's bias,
and that daily rebalancing is unaffordable on crypto.

## Found on the way, logged through the door

* **CL-744** (F15-PREMIUM-AND-BUCKET-ROUTE, K01). A bucket verdict read
  below its 750-bar domain spends the bucket's once-per-cut screen, so the
  live groups, UNMEASURED on 2026-10-29, are never re-read although the
  measurement above finds 852 and 890 development bars now. Upstream of
  CL-401: without it no basket can arise on the live cut.

## Station

Research complete to station 3. CL-401 is ruling-blocked on R-CL401-1.
Build, simulation and fold follow the ruling.

---

## Dated addition, 2026-11-17 — the cadence through the four steps (session A10)

Hussain's method for every ask, relayed by amos-assistant on 2026-11-17: break-test each option, research
at the breaks, refine, then simulate the refined set. "Simulation (step 13)" above was owed and not run,
and (b)(2) against (c) could not be separated on our one window. So R-CL401-1 was not ready. This addition
runs the four steps on the cadence. Membership, removal, the judge object and R-CL-27's reading are
unchanged.

### Step 1 — break-test each cadence

- **BH, held (option (c)).**
  - It drifts from the object the verdict claimed. Measured above: crypto's top member reached 11.7%
    against 1/N of 2.4%.
  - A buy-and-hold basket becomes a bet on its winners, not a bucket-wide one.
  - It also forgoes any rebalancing return where members mean-revert across the cross-section.
- **M21, every 21 bars (option (b)(2)).**
  - **Break 1, timing luck:** the result depends on which of the 21 days is the rebalance day, a choice
    nothing justifies.
  - **Break 2, cost:** it pays turnover on a calendar, whether or not the weights have drifted.
- **D1, every bar.**
  - **Break: cost.** It pays 15.7% in fees over 2.4 years on crypto (measured above).

### Step 2 — research at the breaks

- **Timing luck.** Hoffstein, Sibears and Faber (2020), *Rebalance Timing Luck*: grade B (Newfound
  Research and Cambria sell tranche-rebalanced funds). They show the dispersion that the choice of
  rebalance day causes, and that splitting the book into tranches rebalanced on staggered days removes
  it without changing the cadence. That conclusion is arithmetic: an average of the 21 phases.
- **Calendar against drift.**
  - Leland (1999) and Donohue and Yip (2003), grade A: under proportional cost, the optimal policy is a
    no-trade BAND around the target, not a calendar.
  - Arguing the other way: the band's width is itself a parameter, and the optimum depends on volatility
    and cost, which differ between equity and crypto by about 3x and 15x.
- **Whether rebalancing pays at all.** Chambers and Zdanowicz (2014), grade A (cited above): only under
  cross-sectional mean reversion; otherwise it trades away the winners' compounding.

### Step 3 — refine

Two refinements join the three cadences:

- **BAND25:** trade a member back to 1/N only when it is outside 1/N x (1 ± 0.25), checked every bar.
  0.25 is chosen a priori.
- **TR21:** M21 split into 21 tranches, each rebalanced on its own day of the 21.

### Step 4 — simulate the refined set

`research/R-F115-cadence-sim.py`, the shape pre-registered in "Simulation (step 13)":

- planted worlds of N members (6, 20, 80);
- with and without cross-sectional reversion (idiosyncratic OU, phi 1 against 0.995);
- equity and crypto volatility and side cost (5.51 and 80 bps);
- 1,000 bars, 400 worlds a cell, seeds 20261117 and 20261118, which agree.

The judged object J is `bucket_verdict`'s mean of member log returns.

**A correction of my own, made before any reading.** On the first run TR21 read a Sharpe of 54. A
(W, 1) tranche broadcast into every member. Fixed, and the comment marks it in the script.

Seed 20261117, mean net Sharpe, with in brackets the share of worlds beating BH and the largest weight
at the end as a multiple of 1/N:

| Cell | BH | M21 | D1 | BAND25 | **TR21** |
|---|---|---|---|---|---|
| equity, no reversion, N 80 | 0.751 (—, 2.9x) | 0.751 (53%, 1.1x) | 0.735 (27%) | 0.752 (56%) | **0.753 (58%, 1.1x)** |
| equity, reversion, N 80 | 0.596 (—, 1.4x) | 0.739 (100%) | 0.732 (100%) | 0.732 (100%) | **0.741 (100%)** |
| crypto, no reversion, N 6 | 0.679 (—, 2.9x) | 0.685 (57%) | 0.517 (11%) | 0.681 (57%) | **0.708 (63%, 1.1x)** |
| crypto, no reversion, N 80 | **0.822** (—, **10.6x**) | 0.784 (32%) | 0.576 (0%) | 0.733 (9%) | 0.812 (51%, 1.3x) |
| crypto, reversion, N 20 | 0.473 (—, 2.0x) | 0.745 (100%) | 0.568 (100%) | 0.730 (100%) | **0.772 (100%)** |
| crypto, reversion, N 80 | 0.467 | 0.762 (100%) | 0.574 (100%) | 0.726 (100%) | **0.789 (100%)** |

**The plants.**
- **P1 holds.** With no reversion at crypto cost, D1 beats BH in at most 11% of worlds (0% at N 80).
- **P2 holds.** J's log growth reads below every rebalanced basket's by about half the cross-sectional
  variance. M21 is 6.8 against 7.9 bps a day on crypto at N 80, and 1.08 against 1.11 on equity. So the
  judge understating every investable basket (reading (1) above) is the variance drag.

**What it shows.**
- **TR21 is the best or within 0.01 of the best in every cell but one.**
  - In that one, crypto with no reversion at large N, BH leads by 0.01-0.02 Sharpe. It gets there by
    letting one member reach 10.6x its 1/N weight, which is no longer the bucket the verdict judged.
  - TR21 keeps the largest weight within 1.3x.
- **M21 is TR21 less 0.00-0.04 Sharpe:** the cost of the timing luck.
- **The band refinement fails on crypto:** at 0.25 the band trips too often at crypto volatility (0.733
  against 0.784 for M21 at N 80, no reversion). Dropped. A width per class would be a new fitted number.
- **D1 is refused on crypto** as before.
- **Under reversion, every rebalanced cadence beats BH in 100% of worlds.**

### The refined ask, R-CL401-1 (b), with (2) restated

**(b)(2), restated: rebalance to 1/N every 21 bars in 21 staggered tranches**, each tranche on its own
day.
- It is the cadence the A sources test, without the arbitrary choice of a rebalance day.
- It is the best or near-best on every planted world, and it holds the basket near the object the verdict
  judged (largest weight 1.3x 1/N).
- The rest of (b) is unchanged.
- **Build cost:** 21 sub-books per basket in the paper engine's state.

**Alternatives.**
- Plain M21: simpler, 0.00-0.04 Sharpe lower in simulation.
- (c) BH: ahead only on crypto without reversion, at a 10x concentration.
- (a): no paper route.

**Break-test of the restated recommendation.**
- **Reused holdout:** none. Planted worlds only, and the development-window measurement above is not
  re-read.
- **Small N per cell:** 400 worlds a cell.
- **Uncounted trials:** five cadences were simulated and TR21 is chosen. It is chosen on dominance across
  all 12 cells (up to the one BH cell), not on one cell's best, and the band arm is reported as dropped.
- **Cost differences:** the flat side cost here; a build uses the registry's per-member schedule (stated
  above).
- **A settled ruling it re-opens:** none.
- **An existing module it duplicates:** `averaged_position.rebalance` is reused per tranche; TR21 adds
  state, not a new engine.

**Still untested:** the real cross-sectional reversion of our buckets. Our one development window cannot
estimate phi. That is the build's first measurement, and it decides only how large TR21's advantage over
BH is, not its sign under reversion.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | DeMiguel, Garlappi & Uppal (2009), *Review of Financial Studies* 22(5), "Optimal versus naive diversification" (line 104) |
| A | Plyakha, Uppal & Vilkov (2012 working paper; published in a 2021 Springer volume, ch. 9 per the publisher link), "Why does an equal-weighted portfolio outperform value- and price-weighted portfolios?" (line 105) |
| A | Bessembinder (2018), *JFE* (already in the estate, addendum 1022) (line 107) |
| A | Elton, Gruber & Blake (1996), *RFS*, survivorship bias in mutual fund performance (line 108) |
| B | Chen & Cai (2025), arXiv 2501.12841, 1/N vs optimised in crypto with costs (line 109) |

---

## Step 1 — break each option of R-CL401-1 alone on our stores (session A1, 2026-12-03)

*Why this runs again.* The dated addition of 2026-11-17 above landed its steps 1, 2 and 3 in one commit
(7516c3fb), and its simulation ran before any pre-registration, so `tools/ask_readiness.py` cannot read it
READY (O3, G1). Its content stands. These four steps run again, each in its own commit, and add what that
addition named as untested: *"the real cross-sectional reversion of our buckets"*. The options are A10's:
**(a)** no paper route; **(b)** the pooled conventions (1)-(6), with (2) as plain M21 or as TR21; **(c)** as (b)
but held, never rebalanced.

**Measured on this tree, derived from data:** `research/measure_cl401_step1_breaks.py`, run 2026-12-03 on the
live stores (cut `ebkt-2026-10-01`, the daily cache, `bg_data_gate.json` of 2026-12-03,
`bg_bucket_verdicts.jsonl`). Record: `artifacts/cl401_step1_breaks/measure_2026-12-03.json`. The groups are
those of `scripts/measure_cl401_basket_conventions.py` (its loaders are imported, not copied). Development
window only, so no holdout is read: crypto 41 members, 903 bars (2023-08-16 to 2026-02-03); equity 70
members, 861 bars (2022-01-10 to 2025-09-23). Cost is the paper engine's flat side cost (crypto 80 bps,
equity 5.51 bps).

**(a) No paper route, broken alone.**
- On the store it costs nothing today. `bg_bucket_verdicts.jsonl` holds 100 rows: 98 `domain_wait`, 2
  `verdict`, and every one UNMEASURED. No basket has ever been judged.
- **Break: it is not a standing state.** The newest rows (2026-12-02) read 699 development bars against the
  verdict's 750-bar domain for crypto and 666 for equity. At one bar a calendar day, crypto reaches the domain
  in about 51 days (late January 2027); at one a trading day, equity in about 84 (April 2027). After that a
  passing basket is parked, the discard 459 measured (both planted premium buckets passed ONLY as baskets).

**(c) BH, held, broken alone.**
- **Break: it stops being the object the verdict judged.** The largest member's weight at the window end is
  **4.5x 1/N on crypto and 4.0x on equity**. The verdict claimed a bucket-wide premium; a held basket becomes
  a bet on its few winners.

**(b) with M21, broken alone.**
- **Break: timing luck, now measured on our stores.** M21's net Sharpe across the 21 possible rebalance days:
  **crypto 0.297 to 0.339 (a spread of 0.042), equity 0.951 to 0.966 (0.015).** On crypto the choice of a day
  nothing justifies moves the Sharpe by as much as A10's table moved it between cadences.

**(b) with TR21, broken alone.**
- Net Sharpe crypto 0.316, equity 0.958: inside the M21 range, as the average of the 21 phases must be. Cost
  over the window crypto 5.07 %, equity 0.24 % (the same turnover as M21, spread across days). Largest weight
  1.18x and 1.20x 1/N. Tracking error to the judged object J: 3.3 % and 0.45 % a year.
- **Break: it removes the dispersion, not the cost, and buys no expected Sharpe by itself.** Its case rests
  on removing luck, and on rebalancing paying at all, which depends on reversion (below). It also carries 21
  sub-books of state per basket.

**Every rebalanced option, broken on the reversion it assumes.**
- A10's planted reversion world is slow: idiosyncratic OU with phi 0.995 (half-life about 140 bars).
- **Measured on our buckets, the slow kind is NOT there.** The AR(1) phi of each member's log price relative
  to the group mean: median 0.9960 crypto, 0.9937 equity. Against a null with the bars shuffled jointly (200
  shuffles, seed 20261203, chosen a priori), the null medians are 0.9955 and 0.9946 and their 5 % points
  0.9943 and 0.9932. **Both observed medians sit inside the null.** A phi near 1 on a demeaned series is
  biased low in a finite sample, so the null, not 1, is the comparison.
- **A short-horizon kind IS there.** The variance ratio at 21 bars of that relative series (VR21, below 1 is
  reversion): median **0.873 crypto, 0.860 equity**, against null medians 0.966 and 0.966 and null 5 % points
  0.907 and 0.891. **Both observed medians sit below the null's 5 % point.** 61 % of crypto members and 86 %
  of equity members read below 1.
- **Break: the simulation's reversion cell does not represent our buckets.** Our relative prices give back a
  part of a move within about a month, not slowly over 140 bars. A10's ranking of TR21 over BH "in 100 % of
  worlds" under reversion was measured on a shape we do not have. Its no-reversion cells are not our shape
  either.

**(b)(3), the membership clause, broken alone.**
- Today's gate refuses 43 of the cut's 84 crypto members and 12 of its 82 equity members. A basket frozen at
  nomination must take the gate's members OF THAT DAY, and a member the gate later refuses must leave, or the
  basket carries the wrong-asset file the 2026-11-16 measurement found (JUP-USD.CC, a 686x jump).
- **Break: "fails screening" reaches section 8.** Of the 41 crypto members measured, 40 are in section 8's
  group A and 1 is not covered (`compliance/crypto_screening.py` `group_of`, a count, never a screening act).
  A member that leaves on a screening change is a Sharia screening event. This is why
  `provisional_build.kept_kinds` keeps CL-401 (its row reads *"member substitution when one fails
  screening"*): the clause is a kept kind, and Hussain's word is owed on it before any build, whatever the
  recommendation.

## Step 2 — research at the breaks step 1 found (session A1, 2026-12-03)

Two research legs searched on 2026-12-03, and I read the full texts they downloaded. A PDF that would not render
for a leg was text-extracted locally (pypdf) and read there. **Only full texts are used.** Every source read at
abstract depth is listed at the end and marked NOT USED.

**Break: is our short-horizon reversal real, and does the literature expect it?**

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| A | Lehmann (1990), "Fads, Martingales, and Market Efficiency", *QJE* 105(1); read as NBER Working Paper 2533 | full text | *"systematic tendencies for current 'winners' and 'losers' in one week to experience sizeable return reversals over the subsequent week"*; and on costs, *"These measured arbitrage profits persist after corrections for the mismeasurement of security returns because of thin trading and bid-ask spreads"* | Equity, for: short-horizon cross-sectional reversal is a published effect that survives spread corrections. Its horizon is a week, not our 21 bars |
| A, **argues the other way** | Liu, Tsyvinski & Wu (2022), "Common Risk Factors in Cryptocurrency", *Journal of Finance* 77(2); read as the working paper of 2019-04-15 (the published version not checked) | full text | *"2.7 percent for one-week momentum, 3.3 percent for two-week momentum, 4.1 percent for three-week momentum, and 2.5 percent for four-week momentum strategies"* | Crypto, against: at one to four weeks the cross-section shows MOMENTUM, the opposite sign to our crypto VR21 of 0.873. Their universe and period (coins above a size floor, to 2018) are not our 41 liquid coins of 2023-2026 |

*Reconciling the two with step 1:* on equity, our VR21 below the null agrees with Lehmann's direction. On crypto,
our reading and Liu-Tsyvinski-Wu disagree. Two candidate causes, not separable here: a different era and
universe (our 41 coins are large and current, theirs span a younger market), or a small sample (41 members, one
window). **So the crypto reversal is treated as uncertain: a cadence must not be chosen because it wins only
under reversal.** That is a design requirement for step 3, not a ruling.

**Break: timing luck, and whether tranching is the cure.**

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| B (Newfound Research sells managed strategies, some tranched) | Newfound Research blog, "The Dumb Timing Luck of Smart Beta" (2019-11), primary page read by the research leg | full text of the blog page | *"This solution is referred to either as "tranching" or "overlapping portfolios.""* | The remedy step 1's TR21 is: overlapping sub-portfolios on staggered days |
| B, **argues the other way** (same seller) | Newfound Research, "Tranching, Trend, and Mean Reversion" (2020-04-27) | the post's own summary text | *"Portfolio tranching is the optimal choice for avoiding rebalance timing luck but does not consider trading costs."* | Tranching is not free of cost; step 1 measured that it is not dearer than M21 in turnover, but its state is 21 books |

Both are B and only shape: our step 1 measured the timing luck directly (0.042 Sharpe on crypto), so the case
does not rest on them.

**Break: what happens to a member that fails the Sharia screen (clause (3), the kept kind).**

| Grade | Source | Read | Quote | Bears on |
|---|---|---|---|---|
| B (MSCI sells index licences) | MSCI Islamic Index Series Methodology, April 2025 (PDF, section 3) | full text | *"A new security added to the Parent Index (such as IPO and other early inclusions) will not be added to the Index."* And on a deletion by acquisition: *"cash proceeds will be invested across the Index"* | Supports clause (3)'s shape: no re-selection between reviews, and a leaver's value spread over the remaining members |
| B, **argues the other way** (FTSE Russell / LSEG sells index licences) | FTSE Yasaar Global Equity Shariah Index Series Ground Rules v4.6, February 2026, rule 5.3 | full text | *"A constant number of constituents will be maintained for the FTSE Japan 100 Shariah Index."* | A provider that REPLACES a leaver to keep N constant. R-CL-27 forbids re-selection (survivorship by substitution), so clause (3) keeps MSCI's shape, not FTSE's |

Neither methodology decides the Sharia question itself. Whether a basket member's screening exit is handled at once
or at the next rebalance, and whether a basket may hold a member section 8 does not cover (step 1: 1 of 41), is
Hussain's, a kept kind.

**Sources read at abstract depth only: NOT USED.** Jegadeesh (1990), *JF* 45(3), abstract only, NOT USED. de Groot,
Huij & Zhou (2012), *JBF* 36(2), abstract only, NOT USED. Lo & MacKinlay (1990), *RFS* 3(2), abstract only, NOT
USED. Zaremba et al. (2021), *IRFA* 78, abstract only, NOT USED. Dobrynskaya (2023), *JAI* 26(1), abstract only,
NOT USED. Jaapar, Mohd & Rasid (2020), *JMIFR* 17(2), abstract only, NOT USED. Kassim, Ramlee & Kassim (2017),
*IJEFI* 7(2), abstract only, NOT USED. Hoffstein, Sibears & Faber (2018) and Hoffstein, Faber & Braun (2020),
abstract only, NOT USED. S&P Shariah Indices Methodology: refused (HTTP 403), NOT USED.

## Step 3 — refine the options and recommend (session A1, 2026-12-03)

**What steps 1 and 2 change.**
- The cadence can no longer be chosen because it wins under reversion. Equity's short-horizon reversal agrees with
  the literature (Lehmann). Crypto's does not (Liu-Tsyvinski-Wu find momentum at one to four weeks). A cadence is
  therefore acceptable only if it is **not materially worse than BH where there is NO reversion**, and it is
  preferred where it removes a cost that exists whatever the reversion: timing luck, and drift away from the
  judged object.
- The simulation world must carry OUR shape, not A10's slow OU. **Derived from data:**
  `research/calibrate_cl401_world.py` (it reads the same groups as step 1, through `groups_for`, now hoisted
  out of `measure` with an unchanged result: the step-1 record was reproduced value for value), record
  `artifacts/cl401_step1_breaks/calibrate_2026-12-03.json`. Each member's relative log price is a random walk plus
  an AR(1) transitory part with persistence 0.9 (half-life about 6.6 bars, **chosen a priori** to sit inside the
  21-bar horizon where step 1 found the reversal and outside the level persistence it did not find). Its share of
  the relative variance is solved from the measured VR21:

  | class | factor sd/day | relative sd/day (median member) | VR21 measured | transitory share |
  |---|---|---|---|---|
  | crypto | 3.75 % | 2.97 % | 0.873 | 0.221 |
  | equity | 1.07 % | 1.53 % | 0.860 | 0.243 |

- **Materiality, derived from data: 0.02 Sharpe**, half the timing-luck spread step 1 measured on crypto
  (0.042). A difference smaller than that is smaller than the luck of picking a rebalance day, so it decides
  nothing.

**The refined options.**
- **(a) no paper route.** Unchanged. Step 1: a basket can reach the judge from late January 2027.
- **(b-TR21) RECOMMENDED.** A10's (b) (1)-(6) with (2) as 21 staggered tranches, and (3) sharpened:
  - (3') membership is the data gate's ready members **on the day of nomination**, frozen. A member the gate
    later refuses, or that is delisted, leaves at the next bar's close; its value is spread pro rata over the
    remaining members (MSCI's shape for a leaver's proceeds), and it is never replaced (R-CL-27; FTSE's
    constant-N replacement is refused as survivorship by substitution). The basket retires below
    `MIN_BUCKET_MEMBERS`.
  - (3'') **the section-8 part is a kept kind and is NOT recommended by me:** whether a crypto member section 8
    does not cover may be a member at nomination (step 1: 1 of 41), and whether a member that leaves group A
    exits at once or at the next tranche, are Hussain's. The default I would build is the strict one: excluded
    at nomination, and out at the next bar's close.
- **(b-M21)** as (b-TR21) with one rebalance day: simpler (one book), carries the measured timing luck.
- **(c) BH** held: cheapest, drifts to 4x concentration.

**Recommendation: (b-TR21)**, on two grounds that do not depend on reversion: it removes timing luck (measured
0.042 on crypto) and it holds the basket near the object the verdict judged (largest weight 1.2x 1/N against
BH's 4x). It is **conditional on step 4**: it is dropped for (b-M21) if tranching does not buy a material
reduction in timing luck on our shape, and for (c) in any class where it is materially worse than BH with no
reversion. Basis: A sources for 1/N (DeMiguel-Garlappi-Uppal) and for never re-selecting (Elton-Gruber-Blake);
B sources shape the tranching and the leaver; the cadence is decided by step 4's pre-registered simulation;
21 bars and the 0.9 persistence are chosen a priori; the shares and the materiality are derived from data.
**Harm if wrong:** a paper slot holding a basket on the wrong cadence. Paper holds no capital; the live order
stays the operator's act. **The Sharia part (3'') waits for Hussain whatever step 4 shows.**

## Step 4 — pre-registration of the cadence simulation (session A1, 2026-12-03)

Committed before any gate code. The gate is `scripts/mc_cl401_basket_cadence.py`, committed alone after this,
run once on the seeds below, and not edited before the results.

**World (per class, the step-3 calibration).** 300 worlds a cell, 900 bars (about our development windows).
Member log return = factor + change in relative log price. Factor: normal, sd 3.75 %/day crypto and 1.07 %
equity (derived from data, step 3), drift 0.03 %/day (A10's, chosen a priori; the measured crypto drift is
negative and would make every Sharpe compare losses). Relative log price: a random walk plus an AR(1) part with
persistence 0.9, total relative sd 2.97 % crypto and 1.53 % equity per day, the AR part's share of it set by the
cell:
- **calibrated**: share 0.221 crypto, 0.243 equity (step 3, derived from data);
- **no-reversion**: share 0 (the twin, the shape Liu-Tsyvinski-Wu would predict at best for crypto);
- **plant**: share 0.6 (strong reversion, chosen a priori so that rebalancing must pay).
N = 41 crypto and 70 equity, the step-1 member counts. Side cost 80 bps crypto and 5.51 bps equity, the paper
engine's flat cost. Policies, all from 1/N, members never replaced: **BH** held; **M21** rebalanced every 21
bars, run on each of the 21 phases; **TR21** 21 tranches on staggered days; **D1** every bar. The score is each
world's net annualised Sharpe (365 crypto, 252 equity).

**Seeds.** Fixed 401 and 20261203 (chosen a priori: the row and the day). Fresh: `int` of the first eight hex
characters of THIS pre-registration's commit, named in the results.

**Deciding inputs:** crypto_calibrated, crypto_no_reversion, equity_calibrated, equity_no_reversion

Each is counted as its number of simulated worlds, one decision each, read before any Sharpe is computed
(`prereg_feasibility.require_inputs` with `times_entry`, minimum 200 worlds, chosen a priori as half the
planned 300 so a short run is refused).

**Plants (R-24), on every seed; any failure makes the run VOID, nothing is read from it.**
- **RED, P1:** in the plant cell of each class, mean over worlds of (TR21 - BH) Sharpe >= +0.02.
- **GREEN twin, P2, the same path at share 0:** in the no-reversion cell of each class, mean (TR21 - BH) <
  +0.02 (rebalancing does not appear to pay where nothing reverts).
- **P3, construction:** in every cell, |mean TR21 - mean over the 21 phases of M21| <= 0.01.
- **P4, A10's cost plant:** in the crypto no-reversion cell, mean (D1 - BH) <= 0.

**Decision rules, materiality 0.02 Sharpe (step 3, derived from data).**
- **R1 (TR21 against BH), per class:** TR21 is admissible in a class if mean (TR21 - BH) >= -0.02 in BOTH its
  calibrated and its no-reversion cell. Not admissible in a class: (c) BH for that class.
- **R2 (TR21 against M21):** tranching earns its 21 books if, in the calibrated cell of at least one class, the
  mean over worlds of M21's phase spread (the largest minus the smallest of its 21 phase Sharpes) is >= 0.02.
  If not: (b-M21).
- **R3 (seeds):** the verdict of R1 and R2 must be the same on both fixed seeds and the fresh one. If they
  differ, the result is "seed-dependent" and the recommendation falls back to (b-M21), the simpler.
- Reported, never deciding: mean largest weight as a multiple of 1/N per policy, mean total cost.

**What would change the recommendation:** R1 failing in a class sends that class to (c); R2 failing sends both
to (b-M21); a VOID run is reported as VOID and the ask goes to Hussain as NOT READY.

## Step 4 — results against the pre-registration at 861198cb (session A1, 2026-12-03)

Gate `scripts/mc_cl401_basket_cadence.py`, committed alone at 5b85396c and not edited since; run once on the
pre-registered seeds 401, 20261203 and 2249300171 (`int("861198cb", 16)`). Record:
`artifacts/mc_cl401_basket_cadence/run1.json`. Feasibility read before scoring: FEASIBLE, 300 worlds in each of
the four deciding inputs (minimum 200). Before the scored run, one crash-only smoke at 4 worlds x 60 bars on seed
1, its outcomes not read.

**Plants: all held on every seed, so the run is not VOID.** P1 (plant cell, TR21 - BH): +0.038 to +0.041 in both
classes. P2 (no-reversion twin): -0.021 to +0.003, below +0.02. P3 (TR21 equals the mean of M21's phases): within
0.01 in every cell. P4 (crypto, no reversion, D1 - BH): -0.086 to -0.095.

**Mean net Sharpe, three seeds (the range across seeds):**

| cell | BH | TR21 | M21, phase 0 | TR21 - BH | M21 phase spread | largest weight x 1/N, BH / TR21 |
|---|---|---|---|---|---|---|
| crypto calibrated | 0.688-0.726 | 0.688-0.730 | 0.688-0.730 | +0.000 to +0.005 | 0.013 | 4.3-4.4 / 1.18 |
| crypto no reversion | 0.684-0.712 | 0.663-0.700 | 0.663-0.700 | **-0.012 to -0.021** | 0.014 | 5.0-5.1 / 1.19 |
| equity calibrated | 0.618-0.693 | 0.633-0.709 | 0.633-0.709 | +0.015 to +0.017 | 0.008 | 2.4-2.5 / 1.10 |
| equity no reversion | 0.677-0.702 | 0.677-0.703 | 0.677-0.704 | -0.000 to +0.003 | 0.008-0.009 | 2.7-2.8 / 1.10 |

**The rules, as pre-registered.**
- **R1 (TR21 against BH):** equity admissible on every seed. Crypto admissible on 401 (-0.012) and 20261203
  (-0.018), and **NOT admissible on the fresh seed (-0.021 against the -0.02 bound)**.
- **R2 (tranching against M21): FAILS on every seed.** The simulated timing-luck spread is 0.013 crypto and 0.008
  equity, below 0.02, so tranching does not earn its 21 books in this world.
- **R3 (seeds): the verdicts differ** (fresh seed: crypto BH, equity M21; fixed seeds: both M21). The result is
  **"seed-dependent", and the pre-registered fallback is (b-M21).**

**So the recommendation of step 3, (b-TR21), is DROPPED by its own condition. The recommendation is now (b-M21):**
A10's (b) with one rebalance day every 21 bars and clause (3') as sharpened in step 3. The Sharia part (3'') waits
for Hussain unchanged.

**What the run says beyond the rules (reported, not deciding).**
- **Crypto with no reversion is a near tie that leans to BH**, by about one materiality unit. That is the case
  Liu-Tsyvinski-Wu make likely. M21 holds the basket at 1.2x 1/N there, where BH drifts to 5x. M21 costs at most
  about 0.02 Sharpe to stay the object the verdict judged.
- **The simulated timing luck (0.013) is a third of the timing luck measured on our crypto stores (0.042, step
  1).** The world is Gaussian, with no volatility clustering or jumps, so it understates the luck. **R2 failing
  is a reading of this world, not of our stores.** If Hussain weighs the measured 0.042, TR21 is the alternative,
  at the price of 21 books.
- On equity, rebalancing pays a little under the calibrated reversion (+0.015 to +0.017, below materiality).

**Break-test of the recommendation (b-M21).**
- **Reused holdout:** none. Step 1 and the calibration read the development window only; the simulation is planted.
- **Hindsight labels:** membership is today's gate (stated in step 1); the convention takes the gate of the
  nomination day.
- **Small N per cell:** 300 worlds a cell, three seeds; one real window per class for the calibration (stated).
- **Uncounted trials:** four policies and three cells were pre-registered, and the decision was taken by the
  rules written before the run. The recommendation stated in step 3 lost under those rules and is reported as
  dropped.
- **Cost differences:** the flat side cost; a build charges the registry's per-member schedule.
- **A settled ruling it re-opens:** none. R-CL-27's membership clause is kept; its mechanism clause is put to
  Hussain as before.
- **An existing module it duplicates:** none if it is built on `averaged_position.rebalance` and the per-leg
  stepping in `scripts/t1_paper_run.py`, as A10's break-test said.

**Ask R-CL401-1 as it now stands:** (a) no paper route; **(b-M21) recommended**; (b-TR21) the alternative if the
measured timing luck is weighed over this world's; (c) BH. And **(3''), a kept kind:** the section-8 handling of
a basket member, with the strict default (a member section 8 does not cover is excluded at nomination, a leaver
exits at the next bar's close).

## Dated addition, 2026-12-03 — Hussain's condition: one requirement set per basket (session A1)

**The condition, relayed by amos-assistant on 2026-12-03 before he rules R-CL401-1:** at nomination, a basket
takes only members that share the same bar requirements on one platform: the same bar size, the same venue and
trading session or calendar, and compatible order rules such as minimum size and lot step. Two instruments with
different requirements cannot be traded in one basket on one platform. This section measures how often the
baskets the bucket verdict nominates today break that rule, and what each of his three options would do. It
changes no cadence finding above.

**Measured on this tree, derived from data:** `research/measure_cl401_requirements.py`, run 2026-12-03, record
`artifacts/cl401_step1_breaks/requirements_2026-12-03.json`. Each member's requirement key is read from the
estate's own owners:
- **bar size:** the bar sizes the loop's data gate holds READY (`bg_data_gate.json`);
- **venue:** `fill_convention.venue_of_symbol`;
- **session:** `series_clock.close_rule`;
- **exchange and quote currency:** the symbol's suffix;
- **order rules:** for crypto, Kraken's cached asset pairs (`data/cache/kraken_asset_pairs.json`, fetched
  2026-12-03, 1,437 pairs): an online USD pair, with its `ordermin` and `costmin`. For equity, **no per-instrument
  lot rule or minimum is stored anywhere in the estate** (`runtime/sizing.py` takes `lot_size` as an input), so
  one share is taken as the lot. That is chosen a priori, and it is the measurement's largest stated limit.

A first run read 7 crypto members as unlisted, because Kraken's `base` field carries a legacy prefix (LTC is
`XLTC`). The fixed reader uses the pair's `altname`. The 5 coins still unlisted were checked by hand in the same
file: CKB, EOS, IOTA and THETA have no Kraken pair at all, and XDC's USD pair is `reduce_only`, so a position can
be closed there but never opened.

**What the bucket verdict nominates today: one bucket (`ebkt-001`), judged per asset class.**

| group (gate-ready members) | members | requirement keys | how they differ |
|---|---|---|---|
| crypto | 41 | 2 | 36 have an online Kraken USD pair; 5 do not (CKB, EOS, IOTA, THETA, XDC). Every member shares the bar size (1d) and the session (the UTC day). |
| equity | 70 | 2 | 68 trade on the US session in USD; 2 (ISDE.LSE, ISDW.LSE) trade on the LSE session. Every member shares the bar size (1d). |
| fx (not judged as a basket by the stage today) | 18 | 1 | one key: the 17:00 New York fx day |

**Both live groups mix requirements today.** On the raw cut, before the data gate, the crypto group has 84
members and 3 keys, and the equity group 82 and 3. The gate already removes the third key's members (no 1d bar
ready), so the gate-ready groups above are what a nomination would face.

**The three options on the gate-ready groups.** The Sharpe is M21 at phase 0, net, development window only. It
is read for size and chooses nothing.

| option | crypto | equity |
|---|---|---|
| **REFUSE** a mixed basket | refused | refused |
| **SPLIT** by key, each at least `MIN_BUCKET_MEMBERS` (3) | 2 baskets: 36 Kraken (Sharpe 0.330) and **5 with no venue to open on** (0.054) | 1 basket: 68 US (0.963); the 2 LSE fall below 3 and are dropped |
| **LARGEST** same-key group | 36 Kraken (0.330); 5 dropped | 68 US (0.963); 2 dropped |
| whole group, as today, for scale | 41 (0.298); 5 cannot be traded | 70 (0.954) |

**Each option, broken alone.**
- **REFUSE.** Today it refuses every basket the stage can form, because one unlisted coin or two LSE funds refuse
  a 41- or 70-member bucket. It is option (a) in practice, decided by the cut's stragglers rather than by the
  premium.
- **SPLIT.** On crypto it forms a basket of 5 coins with no venue to open a position on, so split needs a
  tradeability condition as well. Every extra basket is an extra judged trial on the same holdout: the bucket
  verdict's trial count rises with the number of keys, which the stage does not count today. And a split
  fragment of 3 to 5 members is no longer the bucket-wide object the verdict was built to keep (459).
- **LARGEST.** It drops members, so the basket judged is not the cut's whole bucket. The drop is by a requirement
  read at nomination, never by a return, so it carries no hindsight. Crypto's Sharpe rises when the 5 untradeable
  coins leave (0.298 to 0.330), and that rise is a reason NOT to choose by Sharpe, which it is not. Where two keys
  tie for largest, it needs a rule.

**Recommendation: LARGEST, tightened and placed before the judge**, as (b)(7) of the ask:
- (7) At nomination, the basket is the bucket's gate-ready members whose requirement key is the bucket's largest
  that is **tradeable on its platform** (crypto: an online Kraken USD pair, not reduce-only; equity: one session
  calendar). The other members are excluded and recorded with their key.
- Fewer than `MIN_BUCKET_MEMBERS` in that group: no basket.
- A tie for largest is broken by the platform's primary session for the class (for equity, the US session), not
  by any return. That rule is chosen a priori.
- **The judge scores the same reduced group** (the F102 principle that underlies (4)), so the filter applies
  before the verdict, not after it.

Why LARGEST over the other two:
- REFUSE discards both live buckets on stragglers.
- SPLIT adds uncounted trials and an untradeable fragment.
- LARGEST keeps one bucket-wide basket per class (36 of 41 and 68 of 70) on requirements read before any return.

**Cost and limits, stated.**
- **The equity order rules are unmeasured** (one share assumed). At one whole share per member at 1/N, the US
  basket needs about USD 95,900 before every slice clears a share. That is the price of its highest-priced member
  times 68. Crypto needs about USD 187. Paper is unaffected. A live basket would need fractional shares or a
  per-member minimum rule, which is a live-money question and is not asked here.
- The quote currency is read from the symbol's suffix, not from a contract record.
- The requirement key reads today's gate and today's Kraken pairs. A nomination reads its own day's.

**R-CL401-1, the ask with the condition added.**
- (a) no paper route.
- **(b-M21) RECOMMENDED, now with (7) LARGEST tradeable same-requirement group at nomination.**
- (b-TR21) the alternative.
- (c) BH.
- Within (7), the alternatives are REFUSE and SPLIT.
- (3'') stays the kept kind, unchanged.

## Build — R-CL401-1 as RULED (session A1, 2026-12-03)

**The ruling built.** Hussain, *"yes to both"*, ledger addendum 1588: (b-M21) with (7) the largest tradeable
same-requirement group at nomination and (3'') strict, for DAILY bars only. Claimed at b3917f88 (the ruling on
record, a plain claim). Nothing in the check was changed to fit the build (R3).

**The gap (R3), restated for the build.** A BUCKET_WIDE basket was judged as the mean of its members' LOG
returns (a geometric index no account holds), recorded in the bucket record, and never written to the pass ledger:
no paper route. Nothing read whether its members could be traded together, and nothing said what a leaver does.

**What was built.**
- `adaptive_apex/research/basket_hold.py` (new): the ruled conventions in one module. `nominate` is (3'') then
  (7): a crypto member outside section 8 group A is excluded first; then members are grouped by requirement key
  (bar, venue, session, exchange, quote currency, order rule; read from `fill_convention.venue_of_symbol`,
  `series_clock.close_rule`, the suffix, and Kraken's cached pairs, online USD pairs by `altname`); the largest
  TRADEABLE group is kept; a tie goes to the class's primary session, then the key's own order (chosen a priori);
  below 3 there is no basket; every excluded member is recorded with its key. `rebalanced` is the one core for
  (1)-(4) and (3'): 1/N of simple returns, rebalanced at the close of every 21st bar (phase 0), turnover
  |drift| x each member's side fee; a member whose return is missing leaves at that bar's close at its last value,
  pays its side fee, its proceeds go pro rata to the rest, and it never re-enters; below 3 the basket retires.
  `judge_returns` (the judge's object) and `paper_path` (the paper twin's) both run it.
- `adaptive_apex/research/premium_stage.py`: with `requirements` given, a bucket is reduced BEFORE the verdict
  (`basket_requirements_refused` recorded where fewer than 3 remain; no look, no trial). The BUCKET_WIDE basket is
  judged on `basket_hold.judge_returns` (the struck `Rn.mean(0)` kept in place, struck). A basket's FINAL PASS is
  written to the pass ledger with `instruments` and `judged_object` (`basket_m21`). The struck LIMIT in the
  docstring is left struck with the ruling beside it.
- `scripts/t1_paper_run.py`: a multi-leg `buy_and_hold` row is a basket hold (`is_basket_hold`). Its score is
  `basket_score_record`: `basket_hold.paper_path` over each leg's own points, turnover at each leg's registry rate
  on the date (`paper_rate.registry_side_rate`; an unpriced date charges the class figure and is counted, never
  zero), scored by the same `score_from_path`. A basket member whose screening no longer allows testing is not
  stepped (it leaves, (3'')); the basket is held whole only when fewer than 3 would remain.
- `adaptive_apex/testing/multi_slots.py` `paper_exclusivity_check` and `scripts/loop_tester.py` intake: (6), T-R21's
  clause applied to admitted holds; a refused candidate WAITS and is re-asked every sweep.

**What it does that the check does not require.** Every excluded member and its key, every leaver and the
retirement, the turnover paid and the number of unpriced fee dates are on the record; the requirement key names
the store each part was read from; an unreadable Kraken cache makes no crypto member tradeable rather than all.

**Plants (step 12), `tests/test_cl401_basket_hold.py`, 20 tests.** On b3917f88 the file does not import (no
module). With `basket_hold.py` alone added to a HEAD export, the nine wiring plants fail (P1 judge object, P2
verdict reads the reduced group, P2 below-three refusal, P3 pass ledger, P5 exclusivity and its twin, the intake
call, P6 basket score and its twin); the module's own tests pass. With the build: 20 of 20.

**Tests changed deliberately, by function identity (S2), each pinned the struck behaviour.**
`tests/test_cl765_basket_member_cost.py::test_an_early_member_pays_its_entry_fee_on_the_common_window` (the
first and last bar of the struck geometric object; now the M21 object, the entry and exit halves still on those
bars), `tests/test_cl484_premium_data_block.py::test_a_basket_row_carries_every_members_block` ("a basket has no
paper route"), `tests/test_f15_premium_bucket_route.py::test_sweep_end_reads_a_bucket_per_asset_class_and_never_feeds_a_basket_to_the_tester`
(its pass-ledger clause). Collected before 47, after 47; passed 47.

**Simulation (step 13).** The cadence was decided by the pre-registered gate `scripts/mc_cl401_basket_cadence.py`
(results 9f82a9f6); the build adopts its fallback (b-M21) as ruled and moves no other figure. 21 and phase 0
are the ruled cadence; 3 is the stage's existing minimum. No new number enters a decision path.

**Measured on the live stores, 2026-12-03, read-only (derived from data).** `data/tester/registry.jsonl`: 49 rows,
0 multi-leg, 35 single-name holds admitted, among them BTC-USD.CC and US names (AAPL, MSFT, COST, LIN and others).
So under (6) as ruled, a crypto basket holding BTC and the US basket would both WAIT at intake while those holds
are admitted. That is the ruling working as written, reported, not changed.

**Found on the way, logged through the door.** CL-1058 (F16, K14): `forward_exposure._belongs` matches `sid|...`
but a multi-leg leg is keyed `sid::inst`, so a multi-leg strategy's R-CL-26 score reads no legs. Latent (0
multi-leg rows live). The basket score reads per leg key and does not stand on it.

**Not yet wired: the live requirements.** `scripts/loop_background.py` constructs the stage and is held whole by
A8 (F08) at the time of writing; the one argument `requirements=basket_hold.Requirements.from_cache()` is owed
there under this claim once it is free. Until it lands, the live stage reads no requirement (no basket can reach
the judge before late January 2027, step 1).

**Limits, stated.** Equity lot rules are not stored (one share assumed). The quote currency is read from the suffix.
A paper leg blocked for one run and back-filled later is no leaver in the recomputed path. A basket that fails is
recorded in the bucket record only, as before.

**Break-test (step 14).** Reused holdout: none, the judge's split is unchanged. Hindsight labels: the requirement
key and section 8 are read at nomination from the stage's own day. Small N: none chosen here. Uncounted trials:
the filter runs before the one look a cut takes; SPLIT (more trials) was not built. Cost differences: turnover at
each member's registry fee (judge: CL-765's N/B round trip; paper: the registry rate on the date). Settled ruling
re-opened: none (R-CL-27's membership clause kept; T-R21 applied as written). Existing module duplicated: none;
`kraken_listing_feed.parse_usd_spot_bases` reads no pair status, so a reduce-only pair would pass it.

**Agreement:** code, vault and research now agree on the object: the judge and the paper twin run one core, the
ruled 1/N every 21 bars; the remaining disagreement is (6) against the admitted single-name holds, which the
ruling resolves for the first admitted and which keeps both live baskets out of paper today.

## Re-close — session A12, 2026-12-23 (hand #6, batch B-2026-12-22c)

**Why the cluster came back.** A1's close F115-20261203T191334Z-461 was cancelled by amos-assistant at
2026-12-22T19:19:11Z in the stale-close sweep, its recorded reason *"the cluster has open rows, so this queued
close is certain to fail R"*. At 594283e9a `tools/handoff_check.py F115-BASKET-PAPER-ROUTE --no-tests` read
`ok R every row folded` and `ok B board DONE`, so that reading does not hold for F115.

**Route (R4) of the one defect found.** Claim: the basket members floor has two owners. FILE and QUOTE:
`adaptive_apex/research/basket_hold.py:66-67`, *"The stage's existing `MIN_BUCKET_MEMBERS` (R1, chosen a
priori there), not a new number: premium_stage imports it from here."*, against
`adaptive_apex/research/premium_stage.py:172` at 18692d3f, `MIN_BUCKET_MEMBERS = 3`. Answered at step 2 (the
failing thing's own docstring) and step 4 (consumers): the stage nominates and gates with its own constant
(`premium_stage.py:692`, `:706`, `:708`), T1 retires a paper basket with `basket_hold.MIN_MEMBERS`
(`scripts/t1_paper_run.py:241`, `:357`). Clause (a): the contradiction between two owners is the finding.
Both read 3, so nothing behaves differently today; a change to either would split nomination from retirement
silently.

**Gap (R3).** Missing: one owner of the floor. Today: two literals that agree by coincidence. **What the fix
does that the check does not require:** the number lives in one place, so a later ruling that moves it moves
nomination and paper retirement together. Classification: no new number (3 stands, R-CL401-1, addendum 1588),
no money, venue, universe or compliance act.

**Fix.** `premium_stage.MIN_BUCKET_MEMBERS = bh.MIN_MEMBERS`. Plant
`tests/test_f115_one_members_floor.py::test_plant_the_stage_floor_is_read_from_basket_hold_not_restated` RED
on 18692d3f, twin `test_twin_the_floor_is_three_in_both_places` GREEN before and after.

### Break test F115-BASKET-PAPER-ROUTE#1
- attack the check's own claim :: `research/data/R-F115/breaktest_reclose_a12.py` checks (3'') on a group-B coin and a coin in neither group, (7) on an off-Kraken member leaving 2 below 3, and the ruled constants EVERY 21, PHASE 0, BAR 1d
- include files I did not write :: `scripts/t1_paper_run.py:241` and `:357` (A1's and later peers' consumer) read in step 4 of the route above; the defect was found there
- vary the world size :: `research/data/R-F115/breaktest_reclose_a12.py` nominates 0, 1, 2, 3, 4, 50 and 400 members and a mixed 4 US / 5 LSE world
- try the obvious fix and show it is wrong :: the obvious fix, restating 3 in `basket_hold.py:68` beside the stage's literal, is the defect itself: `tests/test_f115_one_members_floor.py` plant fails on any literal
- run it where I did not write the tests :: `git diff --stat 0ba5bb7e HEAD` over the build files, printed by `research/data/R-F115/breaktest_reclose_a12.py`: basket_hold, premium_stage and multi_slots identical in the running release r20261207-0ba5bb7; t1_paper_run differs by later peers' commits (de7a5f438, 4f34b7039, 5f13c26ff, 41fe3db2f)
- reproduce on the unchanged code first :: the plant RED on 18692d3f (1 failed, 1 passed) before the edit to `adaptive_apex/research/premium_stage.py:172`
- walk it on the AST, not on a string :: `research/data/R-F115/breaktest_reclose_a12.py` walks `scripts/loop_background.py` main for `_basket_hold.Requirements` and premium_stage's module body for the MIN_BUCKET_MEMBERS assignment; the second walk found the literal

**Agreement:** code (basket_hold, premium_stage, t1_paper_run), the ruling of record (R-CL401-1, addendum 1588)
and the build's own note agree on 1/N every 21 daily bars, (7) and (3'') strict; the one disagreement, two
owners of the floor, is closed by the fix above without moving its value.
