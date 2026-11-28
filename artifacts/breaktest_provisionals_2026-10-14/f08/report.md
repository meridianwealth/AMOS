# Break test of R-F08-2 (cross-rule KC4 door: GATE vs RECORD) — 2026-10-14

Prereg: prereg.md (sha1s in prereg_sha1.txt; one dated change, made before the decision-scale runs: 20,000 cells
per world instead of 2,000, for power). Code: sim.py, calib_pi.py. Results: results_seed*.json, log_*.txt.
Nothing in the repo or the vault was written.

## Parity (run is valid)
The vectorised arithmetic equals `hansen_spa.spa_test` (KC4) and `cross_rule_door.evaluate` (door) exactly, on the
same draws, at interior p-values (0.295/0.335/0.205; door 0.915, 0.555, 0.095), on both seeds.

## Downstream: is RECORD protected later? No.
- `promotion_judge.t2_promotion_gate` has five conditions (parity, trade count, cost containment, cost CI, live
  route). None is a returns test and none controls multiplicity (T-R11: "it does NOT re-verify edge").
- Forward retirement: stop-out, or an anytime-valid edge-ABSENT bound (the forward judge's own doc: about 0.034
  of dead edges caught). Paper fills: 0-2 per strategy in 3-6 weeks (t2_status.json, 2026-10-14); the T2 floor
  is 30 fills, so more than a year to adjudicate anything.
- No T1 slot cap was found (loop_tester admits every verified pass, and T-R15 runs T0+T1 permanently). So what
  an extra admission costs is not forward observations. It is a candidate for a live slot that no later stage
  checks for returns. The creation judge's `final` is the last returns filter.

## Simulation (MinTRL g1 from the estate; 199 resamples; 20,000 cells per world; seed 314159)
R = true edges GATE refuses per false pass it removes. The CI is a bootstrap over cells.

| World | TP REC/GATE | FP REC/GATE | R [95% CI] | power lost | FP removed |
|---|---|---|---|---|---|
| CENTRAL (pi .05, SR 1, rho .45) | 1292/559 | 381/76 | **2.40 [2.09, 2.77]** | 57% | 80% |
| central, fresh seed 27182818 | 1312/567 | 352/56 | 2.52 [2.18, 2.93] | 57% | 84% |
| pi .02 | 547/238 | 386/73 | **0.99 [0.84, 1.16]** | 56% | 81% |
| pi .10 | 2645/1124 | 367/68 | 5.09 [4.45, 5.82] | 58% | 81% |
| pi .25 | 6625/2919 | 268/44 | 16.5 [14.4, 19.2] | 56% | 84% |
| SR .5 | 259/79 | 363/55 | **0.58 [0.48, 0.70]** | 69% | 85% |
| SR 1.5 | 3456/2288 | 380/67 | 3.73 [3.28, 4.27] | 34% | 82% |
| rho .2 / rho .8 | — | — | 2.58 [2.27, 2.95] / 1.95 [1.62, 2.40] | 59% / 45% | 85% / 70% |
| g1 strict (t>2.33) | 553/245 | 76/6 | 4.40 [3.42, 5.85] | 56% | 92% |
| A1 DRIFT (all rules SR .6 drift) | 3929/2780 | 0/0 | inf; drift-only passes 7049 -> 2144 | 29% | — |
| A2 near-duplicates (rho .95) | 1194/904 | 400/197 | 1.43 [1.10, 1.99] | 24% | 51% |
| A3 30 prior looks (Bonferroni) | 1341/334 | 352/15 | 2.99 [2.63, 3.41] | **75%** | 96% |
| B1 22 null rules | 0/0 | 1183/82 | 0 | — | 93% |

## Decision under the prereg
The central world's R lower bound is 2.09, above 1, so the result is **REFUTED**. The fresh seed agrees (2.18).

## What qualifies it (exploratory, NOT pre-registered; calib_pi.txt, seed 4242)
The real judged rows pass KC4 on their own grid at 18.2%. The simulated screen-selected NULL population gives
17.5-17.7%; pi .02 gives 19.7%; pi .05 gives 21.7% (SR 1). So the estate's judged population looks near-null
(pi of 0.02 or less). That is the world where R is about 1, and in pure-null or search-heavy cells GATE clearly
wins (B1). The central pi .05 was an a-priori choice and is probably richer than the estate is. So the honest
reading is that **the choice turns on the base rate of edge and on the size of the edges, and the stated basis
does not decide it.** "CL-11 (4) requires looks to count, and a recorded-only door meets no bar" says the bar
must exist. It says nothing about what GATE costs: about 56% of true-edge passes in every world. The research
note's own §4 measured that cost and §7 carries it as open, but the ruling does not.

Two specific limits, from the adversarial worlds:
- **A3:** the weighted-Bonferroni term for prior looks treats correlated earlier looks (the same family on the
  same instrument) as independent. At 30 looks GATE loses 75% of true edges. The real replayed cells carry
  prior_looks 0, but the estate records 3-6 on some cells (lead_lag ETH 6, aux_extreme GLD 6).
- **A1:** in a drift world, GATE refuses 70% of rules whose only edge is the drift and 29% of rules with real
  edge. That is the shape of the two real refusals.

## Replay on real cells
The 2 refused cells are AMD breakout (p_cand 0.104, pool 17) and AMD ma_cross (0.23-0.26). Under RECORD they
stay admitted (they already are). Forward record: 24 informative steps each, mean t of about +1.25 and +1.64
(t^2 1.57 and 2.69). AMD buy-and-hold over the same window, 2026-08-28 to 2026-10-13, was +30.1% with t 1.50.
The forward record therefore matches drift beta and cannot separate rule edge from drift for years (1-2 fills
each so far, against a 30-fill floor). Whether drift is "edge" is the governance question here: KC4's benchmark
is zero, and BH-ISUS-001 is itself in the book. The 5 cells GATE keeps show forward t of -0.6, +1.3 (n=5),
-1.2, +0.4 (n=5), n=0, and one corrupt mean. That is no evidence either way.

## Could not measure
The real base rate of edge (only inferred from the KC4 pass rate); the real g1's edge-dependent strictness
beyond MinTRL; the real between-rule correlation (varied 0.2-0.95 instead); real window lengths; the cost of a
missed edge against a false admission (no record states it); and whether a T1 slot cap exists beyond what I read.

## Proposed wording
"R-F08-2: the cross-rule door GATES, PROVISIONAL, as a stated cost choice and not as a consequence of CL-11 (4).
GATE refuses about 56% of true-edge passes. In exchange it removes about 80% of false passes. At the estate's
measured near-null population (KC4 own-grid pass 18%, which matches the simulated null) that trades about one
true edge per false pass, and 2-17 per false pass if 5-25% of judged rules carry SR 1 edges. Two limits: (i) the
prior-looks Bonferroni share does not gate until it is weighted by the looks' effective breadth (at 30 correlated
looks it costs 75% of true edges); (ii) a refusal where the instrument's buy-and-hold explains the candidate is
recorded as DRIFT-REFUSED, so the forward record can test the refusals. RECORD in one word remains. Re-open if
the KC4 own-grid pass rate on judged rows rises above 0.22 (the simulated pi .05 rate)."
