# R-CL469: mc_cl351's J5 read solo, its loaded reading recorded (built)

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-16. RULED by Hussain, "yes for 469" (ledger note
ab0249f8 under addendum 1258), on the question addendum 1015 left open. The measurement is 1015's own. This note
records the build.*

## Route

The claim: `scripts/mc_cl351_cache_pair_journal.py` J5 (*"at least 10x the build's publishes land, and none
defers"*) fails under machine load. R4 step 6, the ledger: addendum 1015 measured the interleaved J5 at 13.18x solo
and 7.57x under 64 burners, so the bar is met solo and missed under load.

## Differential

(a) The shared writer regressed: refuted, because the solo ratio is 13.18x (17.17x measured today, GREEN).
(b) A throughput bar read on a loaded machine measures the load: supported, by 1015's 7.57x under burners.

## Gap

Nothing scheduled the gate the way its bar assumes. The release and promotion batches ran it beside other gates,
so J5's verdict depended on what else ran.

## Classification

The ruling decided the policy (the bar stays, read solo, the loaded reading is recorded and gates nothing). This
build implements it. No threshold moves.

## Pre-mortem

1. Peers' sessions load the machine during a solo run. `SOLO_GATES` covers the gate's own batch only; the gate
   records `busy_share` on every run, so a low ratio at high load reads as load. Stated as a LIMIT.
2. A second gate needs solo reading. It is added to `SOLO_GATES` with its basis, the same way.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Georges, Buytaert & Eeckhout (2007), "Statistically Rigorous Java Performance Evaluation", OOPSLA | Performance measurements under uncontrolled concurrent load are not comparable; control the environment, or report it | Read solo, and record the load |
| A (the other way) | Mytkowicz et al. (2009), "Producing Wrong Data Without Doing Anything Obviously Wrong!", ASPLOS | Even "quiet" setups carry hidden bias, so solo is not a guarantee | Hence the busy share is recorded on every run |

## Reconciliation

The code (a batch-scheduled gate), the ruling (read solo) and the research (control or report the environment)
agree once the scheduling is built.

## Measured

Measured on this tree: `mc_cl351` GREEN, 7 of 7, with `j5_reading` ratio 17.17 at busy share 0.132.
`tests/test_cl469_solo_j5.py`: a gate not declared solo is observed overlapping the others (RED plant); declared,
it overlaps nothing and reads `scheduled: SOLO` (GREEN twin).

## Simulation

`scripts/mc_cl351_cache_pair_journal.py` ran once on its fixed seeds, as above. `run_gates` was driven with an
injected runner, the scheduling simulation.

**Agreement:** the ruling, 1015's measurement and the research agree on reading solo and reporting the load. The
residual disagreement is cross-session load, which `SOLO_GATES` cannot control. It is recorded each run and not
hidden.
