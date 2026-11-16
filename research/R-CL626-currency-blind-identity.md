# R-CL626: mc_f57's CURRENCY-BLIND arm on a structural line (a section 46.3 repair, built)

*Session A7, worktree wt-A7, cluster F118-RELEASE-GATE-CLEARING, 2026-11-16. RULED by Hussain, "recommended" (ledger
e2a0024c), on option 1 of `research/R-F118-station3-2026-11-16.md` section 3 (5c8dcf5b). That note is the research
and this one is the build. This is its own section 46.3 act, never in the same act as another build (R3).*

## Route

The claim: `mc_f57` reads RED on a fresh seed with the code unchanged. File and quote:
`scripts/mc_f57_proxy_fidelity.py`, before this act, `add("CURRENCY-BLIND", world, gap > TOL_SCORE, ...)`, while the
same docstring says the twin *"must agree to the digit"*. R4 step 2, the docstring, answered: the arm checks an
identity with a materiality line, and the gate's sibling arm COLLAPSED-LIVE was found *"FALSE"* for the same reason.

## Differential

(a) The converter is wrong on some seeds: refuted, the twin's gap is at float noise on all 638 seeds.
(b) The plant's effect is sized by the random FX path and sometimes falls under 0.05: supported, 47 of 638.

## Gap

The arm had no line that separates "the converter ignores FX" from "it doesn't" independently of how big the FX
path happens to be, so its verdict depended on the seed drawn. What the system did in its absence: the gate was
carried by name under CL-626 in `config/promotion_carried.json`, and a fresh-seed promotion failed on unchanged code
about one night in 14.

## Classification

A pre-registered threshold, so changing it is a section 46.3 repair and a STOP class. It is RULED, so it is built here.

## Pre-mortem

Assume this failed in a month. Why?
1. A future shipped converter rounds (say to 4 dp), and the twin alarms. That is the right reading of an identity
   check: the gate then says the shipped converter no longer agrees to the digit, and the change has to say why.
2. A change to `_world` makes the FX path flat, so the plant's gap is 0 and the plant goes quiet. That would show up
   as NOT FIRED on the plant, never as GREEN. The test pins the row's own seed on the real path.
3. TOL_SCORE is reused by a later arm on an identity. The docstring note says it is used by no arm now, so a reader
   adding one has the precedent in front of them.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Barr, Harman, McMinn, Shahbaz & Yoo (2015), "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5) | An oracle belongs to the property it judges; a tolerance oracle fits a numerical approximation, and an exact one fits an identity | The twin is an identity, and the plant breaks it |
| A | Goldberg (1991), "What Every Computer Scientist Should Know About Floating-Point Arithmetic", ACM Computing Surveys 23(1) | Two computations of the same quantity agree to within a few ulps, not exactly | So the line is 1e-9, not 0. It sits well above float noise (max twin 2.86e-14) |
| A (the other way) | Knupp & Salari (2003), *Verification of Computer Codes in Computational Science and Engineering* | Tolerances should be tied to the scale of the quantity being checked, and a fixed absolute tolerance can mislead | Real for scores on other scales. Here the score is O(1), and the gap between the noise and the smallest plant gap is about 10^10, so a scale change would have to be enormous to matter |

## Reconciliation

The code (the arm used TOL_SCORE), the docstring ("agree to the digit") and the gate's own precedent (COLLAPSED-LIVE)
disagreed. The cause was an unbuilt intent: the docstring's identity was never given its own line. The research
supports an exact-oracle form, with a float-noise margin.

## Measured

Derived from data in the research note, through the gate's own `_world` and `_row` and the shipped `proxy_fidelity`
on 638 seeds. Under 0.05, the plant was quiet on 47 of 638 (7.4%, Wilson 95% about 5.5-9.7%). Under 1e-9 the plant
fires on 638 of 638, and the twin is quiet on 638 of 638. Measured in this act: seed 20261110's plant gap is under
0.05 and alarms; its twin's gap is at most 1e-9 (`tests/test_cl626_currency_blind_identity.py`, 3 passed).

## Simulation

`scripts/mc_f57_proxy_fidelity.py` was re-run on the fixed seeds 7 and 11 plus the fresh seeds of `--run-on
2026-11-10` (the row's) and `--run-on 2026-11-16` (today's). Both read GREEN: 15 of 15 plants alarmed (5 arms x 3
seeds), and 0 of 15 healthy twins alarmed. No other arm's line moved, so none of the scenarios the research covered
(divergent index, dividend-blind, stale route, collapsed live) lost a check.

**Agreement:** the docstring, the 638-seed measurement, the gate runs and the oracle literature agree that this arm
checks an identity and needs a structural line. The one disagreeing source (Knupp & Salari, scale-relative
tolerance) does not bite here: there are ten orders of magnitude between the noise and the plant gap. CL-588 has the
same shape and is unruled, and this act does not touch it.
