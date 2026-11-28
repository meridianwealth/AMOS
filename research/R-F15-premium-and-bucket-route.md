# R-F15 — the premium route, the bucket verdict, and the member detail (CL-74, CL-75, CL-46)

Session adaptive-apex-oneclick-prod-f7, 2026-10-26. Cluster `F15-PREMIUM-AND-BUCKET-ROUTE`.
Pre-registration: `artifacts/mc_f15_premium_bucket_route/preregistration.md` (three dated
amendments, each hashed before the run it governs). Gate: `scripts/mc_f15_premium_bucket_route.py`.
Literature report, quotes from source: kept beside the session and summarised in §2.

## 1. Station 1 — what the code, the vault and the store say, and where they disagree

| Claim (the row) | What is true (read, measured) | Why they differ |
|---|---|---|
| CL-74: the hold route is `run_specifications.py` BH-* (BATCH-006) | No BH- candidate is in `scripts/run_specifications.py`; BATCH-006 is `legacy/one_shot_scripts/loop_bh_batch.py`, and no module owned the hold doors | stale pointer: the one-shot moved to `legacy/` |
| CL-74: a premium the sweep finds is refused by KC1 | true, and KC1 reads the DEVELOPMENT window (`loop_background.py`, `series[:dev_end_i]`), so a dev-only nominator reuses no holdout | — |
| CL-46: "the richest thing Look produces" never crosses | 7,478 of 7,490 presence records are tier-1 RECUTS of creation's own screen outcomes (measured on `data/prospecting/presence_records.json`); the member detail is creation's own memory | the fabric's own screens are unwired (CL-76) |
| CL-75: the fabric hands creation buckets | the live P-R33 cut has TWO buckets: 184 members (84 crypto, 80 US equity, 18 fx, 2 LSE) and 1; 707 uncomparable | P-R33 groups by which timing families are present, not by what a hold earns |
| CL-74 / CL-75 rulings: YES, owed | addendum 533 R4, ratified 2026-10-03 (*"taking your recommendation on all"*), opened both routes; the cells were never written (CL-307's shape). CL-75's 0.5 bar is NOT in R4 | transcribed by a dated note under 533; CL-74's cell recorded by `tools/record_ruling.py` (vault 7c18ab8457) |

## 2. The literature, graded (decide on A; B shapes; C never leans)

| Grade | Source | What it decides here |
|---|---|---|
| A | Bailey & López de Prado 2012 (PSR), quoted from the author PDF: "We evaluate the probability that an estimated Sharpe ratio exceeds a given threshold in presence of non-Normal returns"; IID or stationary-ergodic returns | PSR >= 0.95 at 0 on the development window is a correctly defined NOMINATION screen |
| A | Lo 2002, FAJ: Sharpe can be "overstated by as much as 65 percent because of the presence of serial correlation" | argues against raw PSR; built as the N1-LO arm and MEASURED (§3) |
| A | Bessembinder 2018, JFE: "The majority of common stocks … have lifetime buy-and-hold returns less than one-month Treasuries … the best-performing 4% … explain the net gain" | argues against single-name holds; measured as R-E (§3); the skewed-equity null world is owed (LIMIT) |
| A | Bailey & López de Prado 2014 (DSR); Harvey, Liu & Zhu 2016, RFS ("t-statistic greater than 3.0") | every hold screen is a counted trial; the judge's g2 is deflated by EVERY hold screen in the pool |
| A | Israel & Moskowitz 2013, JFE: long positions carry most of size, 60% of value, half of momentum, "across four international equity markets and five asset classes" | long-only premia are real and live in diversified, per-asset-class portfolios — the basis of R-F15-3 |
| A | Gibbons, Ross & Shanken 1989; Pesaran & Yamagata (GRS exact only "if … errors are Gaussian and N < T"); Bai & Saranadasa 1996 (non-exact tests out-power Hotelling as N/T grows) | Hotelling needs n > N; the trace-type remedy never inverts the covariance — built as the `dispersion` test and MEASURED against Hotelling (§3) |
| A | Ledoit & Wolf 2008, JEF: a "studentized time series bootstrap confidence interval for the difference of the Sharpe ratios" | the principled replacement for a fixed LOO cutoff; NOT built (LIMIT, §6) |
| A | Frazier, Powell & Dayanik 2008, SIAM J. Control Optim.: KG optimal for one look; "the equal-allocation policy which distributes its measurements in a round-robin fashion … asymptotically optimal" | round-robin (FEWEST) is a defensible quota policy |
| A | Russo et al. 2018 (Thompson tutorial): TS "may also be a poor choice for problems that do not require exploitation"; Russo & Van Roy 2018 (IDS) | the quota is pure exploration: Thompson argued against |
| A | Locatelli, Gutzeit & Carpentier 2016, ICML (APT, the thresholding bandit), proven optimal for "finding the set of arms whose means are above a given threshold" | the literature's recommended quota rule — MEASURED and REFUTED here (§3) |
| C | W. P. Carey brochure on Bessembinder; a portfolio-optimiser vendor blog on ENB instability | context only; nothing leans on them |

Not read from source (CITED AND NOT QUOTED, shape nothing): Efron & Stein 1981 / Efron 1982 (jackknife),
Meucci 2009 (ENB — the estate's own `family_collinearity` implementation is called), Cochrane on fine splits.
No source gives a principled 0.5 leave-one-out cutoff: the 0.5 is **chosen a priori** (CL-75's own words,
"the rest carry at least half") and then measured.

## 3. The simulation — `scripts/mc_f15_premium_bucket_route.py`

Three Monte Carlos, rules fixed before the run (pre-registration), plants that must go RED. MC-1 measures
`adaptive_apex/research/bucket_verdict.py` itself on addendum 461's world (circular-block bootstraps of real
daily tails, rho 0.3), extended to N 40 and 184 and a QUARTER class; MC-2 the hold nominator end to end against
the hold route's doors; MC-3 the quota look in a 20-member bucket over 400 worlds.

**Run history (all kept).** Run 1 (seed 20261026, 120 reps): R-A hotelling, R-B 0.5, R-D N1-LO, R-F FEWEST,
**R-C MISSED** (single-name at n 250 read SINGLE_NAME 44–52%, every miss into MIXED; null baskets passed the
doors 8–9%). Amendment 2 answered with the MECHANISM: a declared domain (n >= 750) and the basket screened by
the hold nominator. Run 2 found **a defect in the gate** (the "N1" arm silently ran N1-LO once the module's
default changed: R-D void) and that **this pre-registration had no materiality standard** (seed 7's "misses"
were 55/65 against 0.85 and 9/120 against 0.07, one-sided p 0.52 and 0.47). Amendment 3 fixed both — every
clause decided by an exact binomial or two-proportion test at 5%, an unmet comparison resolving to the default
arm, 400 / 1,200 reps, both fixed seeds required to agree. **Run 3 decides.**

| Rule | Run 3, seed 20261026 | Run 3, seed 7 | Decision |
|---|---|---|---|
| R-A equal-means test | hotelling | hotelling | Hotelling where defined (n - N + 1 >= 30), dispersion only where it is not |
| R-B LOO bar | 0.5 | 0.5 | 0.5 (no bar raised single-name power by 0.10 significantly) |
| R-C validity on the domain | no failure | no failure | holds: WIDE -> BUCKET_WIDE, ONE -> SINGLE_NAME, QUARTER not wide, NULL passes, each not significantly short of its bar |
| R-D nominator | N1 | N1-LO | seeds split -> the default N1 (plain PSR) |
| R-E single-name retention | singles lose 12%, basket 32% | 13% vs 32% | no single-name caveat triggered |
| R-F quota policy | FEWEST, +3.85 members vs SWEEP | FEWEST, +3.59 | FEWEST (paired test, margin > 1.0 significant) |

**Run 4 — the final configuration, the records in the gate's artifacts folder.** With the module carrying
run 3's decisions (Hotelling, 0.5, N1, FEWEST, MIN_BARS 750) the gate reads GREEN 7/7 on seeds 20261026, 7
and the fresh seed 1026; each plant reads RED on exactly its own invariant (random-loo I2, holdout-nominate I4,
sweep-quota I5). I1 and I4 carry amendment 3's default logic (a seed whose rule prefers the alternative does
not overturn the default; the default must still hold its own clause) — the fresh seed's FIRST run, under the
earlier I1, read RED on I1 alone (its R-A preferred dispersion) and is kept beside the records as
`fresh_seed1026_first_run_old_I1.json`.

Measured detail (run 1, n 750, base world): bucket-wide read BUCKET_WIDE 91–100% at N 6, 12, 40, 184;
single-name read SINGLE_NAME 91–93%; QUARTER never BUCKET_WIDE; the holdout-nominate plant raised the
Sharpe-0 end-to-end pass 5.8–21x. MC-3: FEWEST 6.6 members decisive and correct per bucket against SWEEP 2.7,
MAXVAR 3.2, APT 2.4, THOMPSON 5.6.

## 4. The measurement on our own stores

Measured on this tree, 2026-10-26: `presence_records.json` holds 7,490 records over 893 instruments and 16
families (7,478 recut, 12 documented), 64% with a single attempt; every one of the 185 cut instruments has a
record, and the presence families are exactly the loop's `EFFECTS` names (the join the quota member needs).
The live bucket's 184 members split 84 crypto / 80 US equity / 18 fx / 2 LSE (`bucket_cut_v1.json`).
`bg_passes.jsonl` holds 23 passes; the tester's intake (`testing/intake.py` `verify`) admitted a
planted hold pass row unchanged (the stage test).

## 5. Reconciliation — where the three sources disagreed, and why

* **Hotelling vs a trace-type test.** The literature (Bai–Saranadasa, Pesaran–Yamagata) says non-exact tests
  out-power Hotelling as N/T grows. Measured at N 184, n 750: both caught HALF 100% and held WIDE at 0–1%;
  the trace-type `dispersion` test lost power at N 40 / n 250 (0.41 against 0.63). The literature's regime is
  N close to T; ours is N/T about 0.25 with a strong common factor, where Hotelling's exactness costs nothing.
  Decision on the measurement; the dispersion test is kept where Hotelling is undefined.
* **APT vs round-robin.** The literature's proven-optimal thresholding rule LOST to round-robin (2.4 against
  6.6). Why: APT assumes every arm's mean can be separated from the threshold; a member whose presence is truly
  0.5 never settles and keeps drawing APT's (and MAXVAR's) look. A coverage quota is classification under
  unresolvable arms, where Frazier et al.'s round-robin result is the one that applies. Decision on the
  measurement: FEWEST.
* **Lo's correction.** Theory (A) says serial correlation biases PSR; at lag-1 autocorrelation 0.2 the two
  arms' null passes did not differ significantly, and the seeds split. The default stands; stated as a LIMIT.
* **Bessembinder.** Argues against single-name holds. In the measured world single names nominated by the
  bucket verdict retained MORE than baskets — because that world's carriers are persistent. A skewed-equity
  null world (Bessembinder's own) was not planted: LIMIT, owed as a pre-registered experiment (grade E).

**Agreement:** the three legs agree that the hold premium must be nominated on the development window and
judged on the holdout with every screen counted (A sources, the measured dev-window KC1, MC-2's reuse plant at
5.8–21x); that the bucket verdict is valid on n >= 750 at every N measured, with Hotelling and a 0.5 LOO ratio
(MC-1, inside the A sources' T > N condition); and that the quota look belongs on the least-looked undecided
member (Frazier's round-robin, MC-3). They DISAGREE on two points — the literature's trace-type test and its
APT rule — and the measurement decides both, for the reasons above.

## 6. Self-resolved provisionals (Hussain's in-session instruction, 2026-10-26; routed to amos-assistant)

* **R-F15-1 — the LOO bar is 0.5** (CL-75's open ruling). Break test: MC-1 rule R-B, both seeds — no bar in
  {0.3, 0.4, 0.6, 0.7} raised single-name power by 0.10 significantly without raising bucket-wide flags.
* **R-F15-2 — spot fx is refused by the hold route.** A spot hold earns drift; the premium for holding a
  currency is carry, which the spot series does not contain and 533 R1 put out of mandate. Break test: no
  fx hold appears in any A source as a premium; reverting is one constant (`HOLD_ASSET_CLASSES`).
* **R-F15-3 — a bucket is read per asset class.** Premia are asset-class properties (Israel–Moskowitz;
  Asness–Moskowitz–Pedersen 2013, CITED AND NOT QUOTED) and a basket must be holdable on one calendar;
  the live bucket mixes four classes. Reverting is `CUT_BY_CLASS = False`.

## 7. Limits, stated

The basket hold has no paper route (R-CL-27's pooled conventions are unruled for a basket hold) — a basket
pass is recorded, never written to the pass ledger. The Ledoit–Wolf per-member difference test is not built.
The skewed-equity null world is not planted. The SPA against the instrument's swept timing pool is not run
for a hold (BATCH-006 ran it; it needs the sweep's pool). Meucci's conditional ENB is not built (the
unconditional form is a reading only).
