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

- **R-F08-2 GATE**, self-resolved, PROVISIONAL: the door lowers `final` only; `"RECORD"` reverts it in one word.
  Basis: CL-11 (4) requires earlier looks to count toward the bar, and a recorded-only door meets no bar.
- **Harvey & Liu's question** — whether KC4's level should weigh a miss — is a §51 question about R-KILL-4, not
  this build's. Recorded, not raised as a ruling: no evidence here says the ruled 0.05 is wrong.
- **The theme cap.** CL-219's row measured that, with a counting gate, the cap trades away power it would not
  need. The gate now exists; relaxing `config/theme_variants.yaml` is a governance act, not this build's.

**Agreement:** the three legs agree on the mechanism. The graded literature (A) says a global maximum is a door for
"some model", not for one; our own stores, measured, show up to 12 rules judged on one cell with no door counting
them; and the simulation on three seeds shows only the candidate-clears-the-maximum design holding the ruled rate.
They disagree only on the price: the literature (Harvey & Liu) weighs missed discoveries, and the simulation
measures this door's at roughly half the edge rule's pass rate — recorded in §4 and §7, not argued away.
