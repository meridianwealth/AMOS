# R-CL520 — re-entry to T1 on a re-check: break-test

CL-520, R-CL520-1, P2 as Hussain clarified it: *"when i say pass i mean
forward testing so it can prove its worth there"*. A once-failed row that
passes a re-check under the new delay figure re-enters T1 forward paper,
never a pass and never live. Gate: `scripts/mc_cl520_t1_reentry.py`,
pre-registered in its docstring before the first run, extending
`scripts/mc_cl520_rejudge_policy.py`'s world. Record:
`artifacts/mc_cl520_t1_reentry/trial1_2026-11-11.json`. One trial, no
amendments. Seeds 520, 1149 and 20261111 (fresh).

## 1. The design and the pre-registration

**The design:**
- As-built retire-only, plus P1's retire-only drift re-check at both bounds of at least 100 decisions. Both are kept; neither touches a failed row.
- Re-entry when the re-check t clears the higher of two bars: the row's own second-look bar (Šidák, 2.24) and the KC4 pool's bar with every re-check counted (`pool_deflation.expected_bar_change`). The pool's N rises by exactly the number of re-checks.

**The population per replication:**
- 10,000 failed-first rows, of which 10%, 1% or 0.1% are real fast edges.
- w is 0.1, 0.3 or 0.6, the share of a row's noise redrawn by a re-check; the rest is the reused holdout.
- 30 replications per cell.

**The T1 proxy (stated):**
- **Forward trading.** Each re-entrant trades 756 forward daily bars. A null carries a net drag of an annual Sharpe of 0.25, chosen a priori; a sensitivity run uses zero drag.
- **Retirement.** It follows T-R14's ABSENT rule as `forward_judge` rules it: an anytime-valid upper bound below break-even, alpha 0.05 one-sided, using a normal-mixture confidence sequence with rho 100, asked from the 30-observation floor.
- **Not modelled.** R-CL-16's stop-out is not modelled, so retirement times are upper bounds.
- **T2 eligibility.** A row is T2-eligible at a forward t of at least `promotion_judge.STOP_Z` (2.576) once n is at least 252, asked monthly.

**Criteria:**
- C1: precision with a Wilson CI.
- C2: false T2 among re-entered nulls, upper bound at or under 0.025.
- C3: extra T1 slots at 12 months at the measured scale, at or under 10% of the 49-row book.
- C4: the plants below.

## 2. Results (seed 520 shown; the other seeds agree within their CIs)

| Base rate | w | Re-admitted / 10,000 | Precision (95% CI) | Below 50% |
|---|---|---|---|---|
| 10% | 0.1 / 0.3 / 0.6 | 710 / 749 / 783 | 0.96 / 0.91 / 0.88 | no |
| 1% | 0.1 / 0.3 / 0.6 | 100 / 140 / 176 | 0.69 (0.67-0.71) / 0.48 (0.47-0.50) / 0.39 | at w ≥ 0.3 |
| 0.1% | 0.1 / 0.3 / 0.6 | 38 / 81 / 113 | 0.17 / 0.09 / 0.06 | yes |

**T1's forward judgement:**
- It retires only about 2% of re-entered nulls over three years (1.6-2.7%). Those it does retire take a median of 340-440 forward bars, about 1.5 years.
- A null with a small negative net mean is almost never proven absent by an anytime-valid bound inside three years. It stays in T1.
- Real re-entrants survive at 99.8-100%. About 20% of them reach the T2 proxy within three years.

**False T2 (C2):**
- With the 0.25 drag: 1.1-1.8% of re-entered nulls, upper bounds 0.011-0.018. Holds.
- At zero drag: upper bounds 0.022-0.029. FAILS at the 10% base rate, so C2 depends on costs being charged.

**Capacity (C3):**
- At the measured population of 16 failed rows priced under the declared bound, re-entry adds 0.06-1.2 T1 slots at 12 months. Holds against the 4.9 limit.
- At the 2,682 sub-day failures it would add 10-200 slots against a 49-row book.

**Plants:**
- PL-A, a bypass straight to T2, is RED on every seed.
- PL-B, an uncounted re-check, is RED on every seed.
- The twin is GREEN.

**Verdict:** re-entry HOLDS C2, C3 and C4 on all three seeds.

## 3. What breaks it

1. **Base rate.** Below roughly a 1% share of real fast edges among the failed rows, most re-entrants are noise, since precision falls under 50%.
2. **T1 does not clean up.** Its ABSENT rule retires about 2% of lucky nulls in three years, so they occupy paper slots indefinitely. Capacity, not false promotion, is the binding cost, and it scales with the population re-checked.
3. **C2 rests on costs.** Without a cost drag, re-entered nulls reach the T2 proxy at up to 2.9%. The registry's charge is what keeps them under 2.5%.

## 4. Recommendation

Adopt re-entry to T1 with three bounds:
- **(a) Scope.** Only rows priced under the declared bound: the measured 16 today, never the 2,682 sub-day failures at large.
- **(b) Counting.** The re-check is counted in the pool and as the row's second look, as tested.
- **(c) A time limit on re-entrants.** A re-entrant that has not reached T2 within a stated horizon leaves T1. A natural candidate is 504 forward bars (two years), at which point real re-entrants that will ever reach T2 have mostly done so. This is a NEW number, grade E: it needs its own pre-registered run before adoption.

The retire-only drift re-check (P1 at 100 or more decisions) stays as recommended.

## 5. Graded sources

| Grade | Source | Used for |
|---|---|---|
| A | Bailey & López de Prado 2014, the deflated Sharpe ratio | a re-check is a trial; it is counted in the pool |
| A | Harvey & Liu 2015, "Backtesting" | haircut by the number of tests |
| A | Howard, Ramdas, McAuliffe & Sekhon 2021, time-uniform confidence sequences | the anytime-valid T-R14 proxy |
| A | Gelman & Loken 2013, which argues the other way | a figure chosen after seeing its flips is itself a trial |
| B | `forward_judge.THRESHOLDS_IN_FORCE` and `promotion_judge.STOP_Z` (our own code's ruled text) | the T1 and T2 proxies' rules |

The population scales are measured on our own stores: 16 bound-priced failed rows and 2,682 sub-day failed rows in `data/loop_state/bg_failures.jsonl`, and a T1 book of 49 rows in `data/tester/registry.jsonl`, all read 2026-11-11. No T1 capacity limit is declared anywhere in the code. The dynamic envelope's slots are capital slots at T2 and live.

**Agreement:**
- The literature and the simulation agree that a counted re-check makes promotion to T1 safe against false LIVE exposure: false T2 stays under 2.5% with costs charged, and nothing bypasses T1 or T2.
- They disagree on what protects the book. The literature leans on later out-of-sample judgement to clean up lucky picks, while our own forward judge's ABSENT rule retires only about 2% of them in three years.
- The reconciled picture: re-entry is safe for capital but costs paper capacity. It needs the measured scope (16 rows) and a pre-registered time limit before it can be widened.
