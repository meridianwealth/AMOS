# R-F08-cross-rule-and-published — KC4's bar counted across the rules on one instrument (CL-219), and the UU finder's published-effect check (CL-249)

*Session prod-49, 2026-10-14. Cluster F08-HUNT-BY-SHAPE, its two open rows. CL-249's own research and ruling are
`research/R-UU-PUBLISHED-CHECK.md` (addendum 704); this note carries CL-219's research in full and CL-249's
build verification only.*

## 0. Provenance of the work — crash residue, verified in place

The build was begun by a session (`eb33a9`) that ended in a machine crash before committing. Hussain ruled in
session on 2026-10-14 that such work is **unverified residue**, and chose — between a literal restart from HEAD and
re-verification in place — **"Verify in place"**. Every line of the residue was therefore re-read against HEAD as
new code, its design simulation was re-run on a seed it had never seen under a new pre-registration written and
hashed first, and what was found wrong was fixed. §6 says which lines came from the residue and what verified each.

## 1. The gap (R3)

CL-219: *"Looks counted across RULES on one instrument reach no gate."* The creation judge's `final` is
`g1 PASSED and kc4`; KC4 is Hansen's SPA (R-KILL-1) at alpha 0.05 (R-KILL-4) over the candidate family's OWN grid.
Many rules are judged on one instrument and each is accepted on its own, so a theme's variants (addendum 533 R3,
*"each a counted trial"*) and the library's earlier looks (CL-11 (4), *"every earlier look counts toward the
multiple-testing bar"*) reach only `effective_trials`, which feeds g2, which gates nothing since addendum 621.
**What the estate does in the gap's absence:** F04's theme cap is the only cross-rule control.

Measured on this tree (2026-10-14, `data/loop_state/bg_passes.jsonl` and `bg_failures.jsonl`, every row carrying a
`kc4_spa_p`): 5,478 judged rows over 1,129 (instrument, interval) cells; up to **12** families judged on one cell,
median 2, 27 cells with 8 or more. The live sweep's `EFFECTS` holds **22** rules.

**What the mechanism does that the check does not require:** it counts looks the record cannot reproduce as series
(the library's earlier looks, an admitted rule whose returns fail) by a level split, names every rule it could not
see, and refuses a door it could not compute rather than waving the candidate through.

## 2. Graded sources

Scale: **A** peer-reviewed and replicated; **B** practitioner-measured, self-published by someone selling
something; **C** marketing or anecdote; **E** worth pre-registering as an experiment.

| Grade | Source | What it carries here |
|---|---|---|
| A | Hansen 2005, *J. Business & Economic Statistics* 23(4) — the SPA test | the consistent recentring the door keeps unchanged (R-KILL-1) |
| A | White 2000, *Econometrica* 68(5) — the Reality Check | the data-snooping frame: a maximum over the models compared |
| A | Romano & Wolf 2005, *Econometrica* 73(4) 1237-1282 — stepwise multiple testing | FWER control per model by comparing each studentised statistic with the bootstrapped maximum; the door is its first (single) step |
| A | Hsu, Hsu & Kuan 2010, *J. Empirical Finance* 17(3) 471-484 — the Step-SPA | the same step under Hansen's recentring; more powerful than the stepwise Reality Check |
| A | Holm 1979, *Scand. J. Statistics* 6(2) — weighted Bonferroni | the union bound that splits the level for looks that cannot be reproduced |
| A | Harvey & Liu 2020, *J. Finance* 75(5) 2503-2553 — **the other way** | strict multiple-testing control buys low power; missed discoveries are costly and should be weighed against false ones |
| A | Harvey, Liu & Zhu 2016, *RFS* 29(1) | every look counts; the factor zoo |

**What the other way changes.** Harvey & Liu do not argue that looks need not be counted; they argue that the
level should be chosen with the cost of a miss in view, and that FDR control is often the better trade. The estate
already ruled FDR (BHY) for the HUNT's vector of screen looks at phase end (CL-77, `shape_hunt.py`, unwired —
L22). KC4 is a different door: R-KILL-1/4 rule it a FWER-type SPA at 0.05 over *"every configuration compared in
the run"*. Changing its error rate would re-open a settled ruling; this build counts what the ruled door already
claims to count and states the power it costs (§4). Harvey & Liu's point is carried as the open question in §7.

## 3. Reconciliation — code, vault, research

- **The code** ran KC4 over the family's own grid only; `effective_trials` counted the rest into g2.
- **The vault** rules the pool (R-KILL-4: *"its own grid plus every other configuration the same act evaluated"*),
  counts every variant and earlier look (533 R3, CL-11 (4)), and rules FDR for the hunt phase (CL-77).
- **The research** says a GLOBAL test over a pool answers *"does any model beat the benchmark"* — sound for one
  rule's grid, unsound as a door for ONE rule once the pool holds other rules (a null rule rides another's edge).
- **Why they disagreed:** the judge read "the same act" as one judge call — an assumption the literature
  overturns once the pool is widened. Reconciled: widen the pool as ruled, and make the CANDIDATE clear the
  bootstrapped maximum (Romano-Wolf / Step-SPA step 1). The BHY phase is not duplicated: it controls a different
  error rate over a different vector at a different stage, and stays the hunt's (L22).

## 4. Simulation — the design, three seeds

`scripts/mc_cl219_design.py`, pre-registered (`artifacts/cl219_cross_rule_kc4_2026-10-14/preregistration.md`,
`preregistration_v2.md`), nine worlds (4-16 rules, grids of 5, between-rule correlation 0.45, an edge of annual
Sharpe 1.0, poor rules, t(4)-GARCH, a 250-bar development window), 400 replications, 499 resamples.

| Seed | Round 1 eligible (holds in all 9) | Round 2 eligible | Adopted |
|---|---|---|---|
| 20261014 (residue) | D2 | D2 | D2 |
| 7 (residue) | D2, D3 | D2, D2c, D2s | D2 |
| **2718 (this session, `preregistration_v3_independent.md`)** | **D2, D3** | **D2** | **D2** |

D0 (what ran) breached KC4's claimed rate in every world (0.12-0.355 against 0.05). D1 (R-KILL-4's pool read
literally into the global test) breached it in every world, worst in the edge worlds (0.22-0.36): the null rule
riding the edge. D2 held in all nine worlds on all three seeds — by the pre-registered tolerance, 0.05 + 2 se: its
point estimate ranged 0.0225-0.07, so it is NOT below 0.05 in every world, and that is said here rather than
rounded away. **The price is power**: the edge rule's pass rate over W4-W8 fell from 0.187-0.203 (D0) to
0.075-0.092 (D2). Two cautions, recorded rather than argued away: D0's FINAL false rate (after g1 on the holdout)
was already 0.00-0.05 in these worlds, because g1 is an independent confirmation (D2's: 0.00-0.0075);
the door's value is that KC4 now makes the claim R-KILL-1 gives it, and that the false rate no longer rises with
the number of rules (the residue's B2: 0.096 -> 0.303 with a theme's eight variants under the fixed door).

## 5. Break test — what was found wrong, and fixed

Run against the residue before anything was committed, on the list Hussain set: reused holdout, hindsight labels,
small N per cell, uncounted trials, cost differences, a settled ruling re-opened, an existing module duplicated.

1. **Fail-open (fixed).** A pool build that raised reached the judge as `None`, which recorded the door NOT
   CONSULTED and let the candidate through. Now the loop hands on `PoolUnavailable`, which refuses under GATE.
2. **A settled ruling re-cut (fixed).** On a cell where the plan admits no other rule and the library made no
   earlier look, the residue still replaced R-KILL-4's global p with the stricter candidate p — a change to a ruled
   door where CL-219 has nothing to count. Now the door stands aside (NOT CONSULTED) there.
3. **Uncounted trials (held).** The pool is the PLANNED set (round 2: a survivors-only pool breached). Other rules
   enter at their screened configuration; their own grids are not in this candidate's pool — the simulation's
   world is exactly that act, and D2 held in it. An admitted rule whose returns fail is named and counted.
4. **Reused holdout / hindsight (held).** The door reads the development window only; g1 still owns the holdout.
5. **Small N (held).** W9 (250 bars) holds on all three seeds.
6. **Beyond the design's reach (tested).** The live sweep is 22 rules; the design stopped at 16. The shipped gate
   adds W22.
7. **Cost differences (held).** Every rule on the cell is charged the cell's one `cost`.
8. **Duplicate module (held).** `hansen_spa.spa_candidate_test` shares `spa_test`'s bootstrap draws and is pinned
   to its p (the precedent of `spa_decompose`); CL-77's BHY is a different door (§3).
9. **Records (fixed).** Both inherited gates wrote under `artifacts/` with a raw `open`; moved onto
   `gate_report.write_record` (F66).

## 6. The shipped module, gated

`scripts/mc_cl219_cross_rule_kc4.py` on the module as shipped: I1 parity with the design's arithmetic on the same
draws (exact, interior p-values); I2 the rate held in W3, W6, W9 and W22; I3 no re-cut; I4 one direction; I5 cost
at R-KILL-4's 10,000 resamples; I6 determinism. **GREEN on seeds 20261014 and 7, 6 of 6**, 400 replications at
199 resamples: I1 exact on six cases, interior p-values included; I2 KC4's false pass 0.0625 / 0.06 / 0.0625 /
0.065 (W3 / W6 / W9 / W22, seed 20261014) and 0.07 / 0.0425 / 0.0575 / 0.0475 (seed 7), every one inside
0.05 + 2 se and two of them above 0.05 at the point (stated, as §4 states D2's); I5 the door 2.0 s against
`spa_test`'s 18.1 s on the same 1,500 x 25 inputs (2.2 against 19.1 on seed 7) — the vectorised arithmetic
makes the door the cheaper of the two; I6 identical digests. The three plants each read RED at the invariant
named for it: `candidate-reads-global` at I1 and I2 (the false pass rises to 0.13-0.245, the null rule riding
the edge, exactly D1's failure), `fail-open` at I4, `re-cut` at I3 (`artifacts/cl219_cross_rule_kc4_2026-10-14/
gate_seed*_reps400*.json`). W22, the live sweep's 22 rules and beyond the design's reach, holds.

**Before and after, on our own cells** (`scripts/replay_cl219_passes.py`, read-only — every loop writer it could
reach raises — `artifacts/cl219_cross_rule_kc4_2026-10-14/replay_passes_resamples2000.json`). The door, through
the loop's own `cross_rule_pool`, replayed over all 23 recorded final passes: **15 reproduced, 8 still pass, 7
would be refused**; 2 NOT REPRODUCED (the rebuilt KC4 itself does not pass, so the inputs differ from the day's
and the row is counted neither way) and 6 SKIPPED (no cost schedule for the instrument on any venue: ABBN.SW twice,
009150.KO, DPLM.LSE, MCK.US, PSO.US). By DISTINCT cell — several rows are one cell re-judged on unchanged data, the
same p to three places — **2 of 7 cells would be refused** (AMD.US breakout, p_candidate 0.104 over a pool of 17;
AMD.US ma_cross, 0.23-0.26 over 11-12), and 5 still pass (CHFZAR and MXNZAR stretch_reversion, MXNZAR stoch_rsi,
AIQUY divergence, CHRW rsi_reversion; p_candidate 0.000-0.004). The refused two are trend rules on one instrument
with a strong drift on which every long-biased rule earns; the candidate does not beat the luck of the rules
tried beside it. **The forward record cannot yet say whether those refusals are right**: both AMD strategies at
T2 hold at T1 with 24 informative observations, under the ruled floor of 30; the other five AMD rows were already
parked by the scorecard. The door gates new judgements only; nothing already spawned is touched. Approximations,
stated on every row: the series is the cache truncated at `run_on`, not that day's trusted prefix; a pass that
predates its instrument's registry schedule is priced at the schedule as of 2026-10-14 (the day itself charged a
per-class interim no row recorded); grids and F04 scope are today's.

Residue lines and what verified each: `hansen_spa.spa_candidate_test` — I1 and the parity tests;
`cross_rule_door.py` — the 17 tests and I2-I4 (two defects fixed, §5); `family_scope.scoped_candidate` and
`loop_background.cross_rule_pool` / the judge wiring — read line by line, the static tests, and the planned-set
pin; `uu_finder` (CL-249) — `tests/test_cl249_published_check.py` and `scripts/mc_cl249_published_check.py`
(GREEN on 20261014 and 7; its three plants RED at the invariant each targets); the design MC — re-run on seed 2718.

## 7. Policy and what stays open

- ~~**R-F08-2 GATE**, self-resolved, PROVISIONAL: the door lowers `final` only; `"RECORD"` reverts it in one word.
  Basis: CL-11 (4) requires earlier looks to count toward the bar, and a recorded-only door meets no bar.~~
  *(Struck 2026-10-15: **R-F08-2 is RATIFIED** by Hussain, ledger addendum 715, as a STATED COST CHOICE with two
  limits, after a pre-registered break test refuted the basis above. See §8.)*
- **Harvey & Liu's question** — whether KC4's level should weigh a miss — is a §51 question about R-KILL-4, not
  this build's. Recorded, not raised as a ruling: no evidence here says the ruled 0.05 is wrong.
- **The theme cap.** CL-219's row measured that, with a counting gate, the cap trades away power it would not
  need. The gate now exists; relaxing `config/theme_variants.yaml` is a governance act, not this build's.

**Agreement:** the three legs agree on the mechanism. The graded literature (A) says a global maximum is a door for
"some model", not for one; our own stores, measured, show up to 12 rules judged on one cell with no door counting
them; and the simulation on three seeds shows only the candidate-clears-the-maximum design holding the ruled rate.
They disagree only on the price: the literature (Harvey & Liu) weighs missed discoveries, and the simulation
measures this door's at roughly half the edge rule's pass rate — recorded in §4 and §7, not argued away.

## 8. R-F08-2 ratified, and its two limits built (2026-10-15, session prod-49)

**The ruling.** Ledger addendum 715 (Hussain, 2026-10-15): the door stays a GATE *"as a stated cost choice"*. A
pre-registered break test (`artifacts/breaktest_provisionals_2026-10-14/f08/report.md`) refuted §7's basis: at
the central world GATE gives up 2.40 true edges per false pass removed (CI 2.09 to 2.77), about 1 at the estate's
near-null base rate. Two limits are part of the ruling, and it re-opens if the own-grid KC4 pass rate on judged
rows rises above 0.22.

**The gaps (R3), named before the build.** (i) The weighted-Bonferroni term counted the library's earlier looks
on a (family, instrument) as independent; they are configurations of one rule on one instrument. In the break
test's A3 world, 30 such looks cost GATE 75% of true edges. (ii) A refusal carried no record of whether the
instrument's buy-and-hold explained the candidate. Both real refusals on AMD had that shape, so the forward
record could not test the refusals.

**Graded sources.**

| Source | Grade | Says | Use here |
|---|---|---|---|
| Slepian (1962), *Bell System Tech. J.* 41 | A | for Gaussians with equal variances, raising every pairwise correlation makes the maximum stochastically smaller | the bound: an equicorrelated block at the grid's LEAST correlated pair over-states the looks' crossing probability |
| Šidák (1967), *JASA* 62 | A | product bound for the maximum of correlated normals | the independent case of the same block count (rho 0 reduces to it) |
| Nyholt (2004), *AJHG* 74; Li & Ji (2005), *Heredity* 95 | A | the effective number of tests from the correlation eigenvalues | the idea of weighting looks by breadth |
| Salyakina et al. (2005), *Hum. Hered.* 60; Moskvina & Schmidt (2008), *Genet. Epidemiol.* 32 | A, **against** | eigenvalue effective-number estimates can be anti-conservative: they do not control the family-wise rate in some correlation structures | why the count here is read at the TAIL the level uses, not from the eigenvalues |
| R-F24-1 (estate) | D | the participation ratio is the estate's breadth statistic | rejected for this use: measured, it under-counts at the tail (the plant below) |
| Jensen (1968), *JF* 23 (Jensen's alpha) | A | a return series' excess over its market exposure, by OLS on the benchmark | the drift split: beta times the buy-and-hold mean, the rest is the rule's own |

**What was built.**
- `cross_rule_door.effective_looks`: each family's earlier looks form one Bonferroni block. The block's share is
  P(any of its k looks crosses z(1 - a)) under an equicorrelated Gaussian at `rho_floor`, solved at the fixed
  point a = alpha / total, so the shares sum to exactly alpha.
- `rho_floor` is the least-correlated pair of that family's VISIBLE grid on the instrument, at its one-sided
  Fisher lower 95% bound, clamped to [0, 0.999].
- `drift_explanation` and the `refusal_class` on every refusal: DRIFT-REFUSED, REFUSED or UNMEASURED. Recorded
  only, it decides nothing.
- `own_grid_pass_rate` reads the re-open condition.
- The loop wiring (`scripts/loop_background.py`): `cross_rule_pool` splits the earlier looks per family and
  produces each such family's scoped grid (`family_scope.scoped_grid`), after the volume series is registered.
  The judge adds the candidate's own grid and passes the instrument's own development-bar returns.

**Break test and simulation** (`scripts/mc_f08_ratified_limits.py`, pre-registered in
`artifacts/f08_ratified_limits_2026-10-15/preregistration.md`, with one dated change made after a smoke run and
before any decision run; seed 20261015 decides, seed 11 repeats).

- **I1 (the bound): GREEN on both seeds.** Twelve worlds: equicorrelated rho 0.2 to 0.95, two-cluster and
  heterogeneous, at k = 6 and 30. In every world the crossing rate stayed at or under the allotted share plus 2 se.
  - Plant `pr_count` (the participation ratio): RED in four worlds, e.g. rho 0.85, k = 6 crosses at 0.0145
    against a share of 0.006.
  - Plant `max_pair` (the most correlated pair, no bound): RED in the cluster and heterogeneous worlds.
  - The LIMIT world (the grid tighter than the looks) breaches, as stated: 0.0195 against 0.0108 at k = 6.
    **The assumption carried is that the library's earlier configurations are at least as correlated as the hunt
    grid's least correlated pair.**
- **I2 (power): GREEN on 20261015, RED on 11.**

  | Seed | No earlier look | 30 raw | 30 by breadth | Bound | Share of the extra loss recovered |
  |---|---|---|---|---|---|
  | 20261015 | 0.553 | 0.741 | 0.617 | 0.647 | 66% |
  | 11 | 0.570 | 0.783 | 0.683 | 0.676 | 47% |

  Power loss is measured against RECORD. The deciding seed holds; the repeat misses by 0.007 on about 100 true
  passes per arm. Reading the two together, the limit recovers about half of what raw counting cost, not
  reliably more. The mean effective count is 7.3 of 30, which is the price 7 effectively independent looks really
  carry.
- **I3 (drift sorting): GREEN on both seeds.** Among rules that reach the judge, the class explains 0.884 and
  0.881 of drift-only rules, 0.000 and 0.0005 of timing rules on a flat instrument, and 0.009 and 0.0105 of timing
  rules on a drifting one. Plant `share_zero`: RED, timing-flat at 0.49.
- **I4 (determinism):** GREEN on both seeds.

**The re-open reading, measured** (2026-10-15, `data/loop_state/bg_passes.jsonl` plus `bg_failures.jsonl`): 999
of 5,481 judged rows passed own-grid KC4, a rate of **0.182**. That is below 0.22, so the ruling holds. Three
live rows carry the door, all FAILED, and all three had already failed own-grid KC4, so the door changed no
outcome.

**CL-254, re-measured against the shipped door** (C1; B2's world, with the bar replaced by the 95% quantile of
the null maximum over the admitted pool).

| Seed | Cap | W1 theme only: false pass / power | W2 theme + 6 rules: false pass / power |
|---|---|---|---|
| 20261015 | 2 | 0.049 / 0.16 | 0.015 / 0.11 |
| 20261015 | 3 | 0.052 / 0.21 | 0.018 / 0.17 |
| 20261015 | 4 | 0.056 / 0.27 | 0.023 / 0.23 |
| 20261015 | 8 | 0.054 / 0.48 | 0.025 / 0.39 |
| 11 | 2 | 0.053 / 0.15 | 0.013 / 0.10 |
| 11 | 3 | 0.050 / 0.23 | 0.017 / 0.17 |
| 11 | 4 | 0.039 / 0.28 | 0.020 / 0.23 |
| 11 | 8 | 0.053 / 0.47 | 0.030 / 0.40 |

D-B2 in W2, the deciding world: **widen to 3** on both seeds; 4 and 8 are refused by its first clause (a
false-pass rise beyond 2 se of the cap-2 rate). Every cap keeps the family false pass at 0.030 or under, below
0.05. D-B2's first clause is stricter than alpha: it refuses any measurable rise, not a breach. Under the shipped
door, 8 variants would quadruple power (0.10 to 0.40) at a false pass of at most 0.030.

**Agreement:** the legs agree that looks of one rule must not count as independent. They disagree on the
statistic: the estate's own breadth figure (PR) and the eigenvalue literature on one side, the tail-exact count on
the other. The against-sources and the `pr_count` plant decide it for the tail.

## 9. CL-254 RULED: the theme cap is 8 (2026-10-15, addendum 723; built under addendum 725)

**Ruled (Hussain, verbatim):** *"cl 254 8"*, given in answer to §8's C1 measurement, against the recommendation of 3.
The bar for this cap is the family false-pass LIMIT (0.05), not D-B2's "no rise beyond 2 se". At 8, the shipped
door measured 0.025 / 0.030 against 0.015 at 2, and power 0.39 / 0.40 against 0.11.

**What changed.**
- `config/theme_variants.yaml`: `cap: 8`, a dated `cap_admission` naming what it tests, and the first-pass lists
  widened to every HUNTED price variant (momentum 8, short-term reversal 7, R-F04-4's pair first in each).
- `adaptive_apex/research/theme_variants.py` `RULED_CAP = 8`, with the old value struck in its comment.
- The two momentum admissions (CL-11) stay beyond the cap by their own ruling.
- xs_momentum and vol_target are themed but never spawned, and stay withheld.

**What it moves in the creation loop, measured through the loader on HEAD's file and this one.**
- The plan admits all 22 of `EFFECTS`' families, against 11.
- The 11 added are unscoped price rules, so on a typical cell the unscoped price families run go from 5 to 16.
- It is the set the loop ran before F04's cap landed on 2026-10-13. The difference is that every variant is now
  counted in KC4's bar by the cross-rule door.

**What the measurement does not cover.**
- C1 measured one theme plus 6 other rules. With both themes widened, a cell's door pool now reaches about 20
  other rules.
- The door's false-pass control does not depend on the pool's size: the CL-219 gate's W22 world, 22 rules, held
  KC4's rate. Each rule's power is lower than C1's figure, by an amount not measured here.
- `tests/test_f04_shape_map.py` `test_the_cap_of_eight_holds_only_while_the_cross_rule_door_gates` fails if the
  door is reverted to RECORD while the cap stands at 8, as addendum 723 requires.
