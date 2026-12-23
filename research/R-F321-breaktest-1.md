# F321 break test #1 — CL-1440's build (addendum 1800, A5), registered at its re-hand (session A10, 2026-12-23)

F321-INDEX-EXTRACTABILITY-UNMEASURED came back to A10 for its close (batch B-2026-12-22c) with no break test in the lens record (`tools/handoff_check.py` advisory, R-CL881-1). The build is A5's: `adaptive_apex/prospecting/edge_life.py` measures C-O9's edge life from forward evidence, and `life_remaining.forward_fold` reports it in every patch's index basis, NOT applied as the factor (R-CL1440-1, four steps in `research/R-CL1440-1-edge-life-four-steps.md`, READY). The seven pre-adoption items are that note's section 3.1 and are not repeated here. This note carries the lens items, each with its artefact; nothing in it was built in this hand.

The claim attacked: "no index value takes C-O9 from the forward fold; the fold reaches only the basis text".

### Break test F321-INDEX-EXTRACTABILITY-UNMEASURED#1
- attack the check's own claim :: `scripts/mc_cl1440_edge_life.py` at gate 043cb0b1, results 868497fe: the applied factor read RED on two seeds of three, so the build's own gate refused the stronger claim and the factor was dropped
- include files I did not write :: `py -3.14 -m pytest tests/test_cl1440_edge_life.py tests/test_cl1433_diversification.py` with the four other test files naming `edge_life`, `life_remaining`, `readback_census` or `prospecting.diversification` (6 files, 55 collected, 55 passed at 98752691 in wt-A10); five of the six were written by other sessions (A5, A8, A6 and earlier), and `tests/test_cl1065_readback_census.py` is A10's own
- vary the world size :: `scripts/mc_cl1440_edge_life.py:52` GS = (8, 12, 30) strategies per world, crossed with BETAS, KS, RHOS and LS (288 worlds per seed, line 58)
- try the obvious fix and show it is wrong :: 868497fe: the obvious fix, apply the fitted life as C-O9's factor, is the arm the gate scored RED (bound narrow only where the loss is below its own error), recorded in the four-step note's section 6
- run it where I did not write the tests :: the 55-test run above, in wt-A10 at 98752691, a tree and a HEAD other than A5's wt-A5 at 74304d27
- reproduce on the unchanged code first :: plants f, g and h of `tests/test_cl1440_edge_life.py` RED on 9df15a71 before the build, GREEN after (addendum 1800, PROOF)
- walk it on the AST, not on a string :: an `ast.walk` of `scripts/run_prospecting.py` at 98752691: no call passes `life_remaining=` (empty list); the one `PatchEvidence(...)` call (line 500) carries patch_id, looks, finds, spend, trials_in_cluster, capacity, long_leg_share, diversification, crowding, factor_basis, passes, pass_attempts and no life term; `life_basis(...)` (line 511) takes `forward` and `forward_why` only

## Legs (carried from the build's own record; nothing new measured or simulated in this hand)

**Simulation leg:** scripts/mc_cl1440_edge_life.py

Graded leg: the build's sources are `research/R-CL1440-1-edge-life-four-steps.md` section 2, cited and not re-read here. The one row this break test leans on:

| Grade | Source | Locator | Depth | Quoted (verbatim) | Scope, as the source states it |
|---|---|---|---|---|---|
| A | Falck, Rej & Thesmar 2022, "When do systematic strategies decay?", Quantitative Finance 22(11):1955-1969 | https://arxiv.org/abs/2105.01380 | ABSTRACT (as graded in the four-step note) | "Every year, the Sharpe decay of newly-published factors increases by 5ppt." | 72 published stock anomalies; decay over years, not a curve in event time, so it cannot set C-O9's factor at a latency of days |

Own measurement: the fold was measured on the live stores by A5 (derived from data, 2026-12-21, evidence@12895ada5f04: `data/tester/t0_frozen.jsonl`, `data/loop_state/bg_passes.jsonl`, `data/loop_state/bg_failures.jsonl`; 286 in-market bars, 12 strategies, slope -0.0361/day, cluster se 0.0238; addendum 1800). Measured on this tree (98752691): the AST walk and the 55-test run above.

**Agreement:** the gate (factor RED on two seeds of three), the store (an interval 0.912..1.000 at latency 1 day) and the research (decay measured over years, not days) agree that the fold cannot honestly set the factor today, and the code at HEAD does not apply it. They do not disagree on anything this break test attacks; where they may disagree, on the fold's value, is R-CL1440-1's and not this note's.

What it did not attack: whether the reported fold is RIGHT (its value). R4 clause (c): the build declares the factor unapplied, which says nothing of the fold's error; R-CL1440-1's gate carries that, and the ruling stays with Hussain.
