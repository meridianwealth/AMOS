# R-CL1433-1 — the attention index's life-remaining (C-O9) and diversification (C-O10) terms run on a 1.0 prior: how each is measured, kept and applied (F321-INDEX-EXTRACTABILITY-UNMEASURED, CL-1433): four steps

Session A8, worktree wt-A8, 2026-12-11. CL-1433 was split from CL-1402 (F321, PROVISIONAL R-CL1402-1, ledger addendum 1722) and kept in F321 by amos-assistant the same day. The two clauses are RULED contract rows (C-O9, C-O10); every new number below is PROVISIONAL R-CL1433-1 with its break test.

**Four-step: step 1 of 4**

**Simulation leg:** scripts/mc_cl1433_extractability.py

## Route (R4, in order; the claim with its FILE and QUOTE)

**The claim.** `adaptive_apex/prospecting/attention_index.py` `_PRIOR_CONSEQUENCE` reads `"life_remaining": (": C-O9 unenforced — edge life after pipeline latency is not discounted")` and `"diversification": (": C-O10 unenforced — downside correlation to the book is not penalised")`; `scripts/run_prospecting.py`'s `PatchEvidence(...)` call passes neither. Contract `research/R-FABRIC-CONTRACT-2026-12-10.md:102-103`: C-O9 *"multiply the index by the fraction of edge life left after the measured pipeline latency for the family"*, acceptance *"its latency is measured from the latency ledger, not assumed [D]"*; C-O10 *"multiply by 1 minus downside correlation to the live/passed book (the slot score's D)"*, acceptance *"uses the same object as the slot score's D [D]"*.

1. **Our own cached data.** Measured in section 1 (live tree stores, read only).
2. **The failing thing's own docstring.** `attention_index.py`: *"Neutral 1.0 priors where unmeasured, DECLARED grade E — neutral, not zero, because the terms exist to penalise documented cases"*. `prospecting/ledger_folds.py`: *"no hand_off rows yet — ... the life-remaining term stays on its declared neutral prior (P-R23)"*.
3. **The provenance and its scope.** R4 clause (c): the declared gap explains the absence of the two measurements, never the value 1.0. And the second docstring is STALE: the live ledger carries 9,712 hand_off rows (section 1). A contradiction between the docstring and the store IS a finding (clause (a)). The claim survives step 3.
4. **Who consumes the value.** `focus_allocator` and the level moves read index values; a 1.0 where the truth is lower over-weights a patch whose effects decay before the pipeline trades them, or whose drawdowns co-move with the book.
5. **The store that records what happened.** `data/prospecting/fabric_ledger.jsonl` INDEX_VALUE rows: every basis carries both priors (A6, contract section 5; and section 1 here).
6. **The ledger.** C-O9 and C-O10 are ruled rows of the contract; CL-1433 is OPEN (vault `05-build/open-items.md`, row CL-1433). No disposition exists.
7. External research: section 2.

## Differential

- **G1 — no producer for either term** (the row's reading). For: `capability_inventory --check life_remaining` finds only `ledger_folds.py`'s docstring; `--check downside_corr`, `--check slot_score`: no module.
- **G2 — the producers exist and are not wired.** For C-O10: `research/judge.g4_correlation_to_book` already computes a running-score-weighted mean LOWER-TAIL correlation to the held book (`research/held_book.load_held_book`, every tester-admitted strategy), which is R-CL-17/R-CL-18's ruled object; `run_prospecting` already builds each patch's member returns (`patch_members`) and then deletes them. For C-O9: `ledger_folds.pipeline_latency` exists; `held_book.fade_rate_for` measures g5's fade per edge class.
- **G3 — the latency the contract names is unmeasurable on the ledger as written.** For: the hand_off rows' `occurred_at` is a BAR date (section 1: latencies from -1,665 to +100 days), and their findings say *"join on the CURRENT table (no table history kept)"*.
- **G4 — edge life (the half-life the latency is taken from) is measured nowhere.** For: `--check half_life`, `--check edge_life`: no module; `fade_rate_for` is a SHARE of resolved decay conditions retired, not a time, and returns UNMEASURED today.

**What separates them:** section 1. C-O10 is G2 (a producer exists; the build is a wiring and a basket). C-O9 is G3+G4: its latency is measurable only on the creation/tester half, and its half-life is not measurable on our stores at all. The gap is G2 for C-O10 and G3+G4 for C-O9.

## Gap (R3)

**Missing:** (i) a per-patch diversification factor computed by the SAME estimator g4 uses, against the SAME held book, with its unmeasured cases kept unmeasured; (ii) a per-family latency measured from the stores, written into the index basis; (iii) an edge-life measurement to take the latency from.
**What the system does today:** both terms are 1.0 on every patch every tick; the basis says each is unenforced; the latency fold reports "no hand_off rows yet" over a ledger holding 9,712.
**What the mechanism does that the check does not require:** it writes each patch's measured/unmeasured book pairs and its tail-vs-average premium into the basis (a reader can see WHY a patch was discounted), and it reports the latency it measured even where it cannot yet be turned into a factor.

## Classification (drill step 6)

Not money, not a venue order, not the universe, not compliance. New numbers in a decision path: the patch basket (equal weight), the C-O10 clip, and any C-O9 half-life — **PROVISIONAL R-CL1433-1**, self-resolved under "a ruling never parks a build", routed to amos-assistant with this note and its break test.

## Pre-mortem — "this was built and failed within a month: why?"

1. The tail estimator reads UNMEASURED on whole asset classes (crypto: section 1, thin tails) and someone reads UNMEASURED as 1.0-measured. Plant: an unmeasured patch keeps `None` and its basis says so.
2. The held book is replayed once per run and the fabric tick becomes slow. Measure the load time in the gate; build once per tick, as the judge does.
3. A patch's equal-weight basket diversifies more than any one member a strategy would trade (averaging lowers idiosyncratic tail co-moves), so D is over-credited. Section 2 must address it.
4. A half-life chosen a priori moves the index for every patch with no measurement under it — R4 (c) in reverse. Section 3 must say whether C-O9 is built as a factor at all.
5. The hand_off dates are fixed later and the latency jumps. The basis names which segment was measured.

## 1. Step 1 — each option broken alone, on the live record (2026-12-11)

Measured on this tree's code against the live stores of `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod` by three scripts under `research/R-CL1433-gate/` (derived from data; outputs beside them as `step1_*.out`).

**C-O10, `measure_diversification.py`** (universe `universe_u-2026-12-11.json`, 1,187 nodes, 48 patches; held book 19 members, 30 excluded by `load_held_book`'s own rules; patch return = equal-weight mean of members' daily log returns):

    patches 48; tail (g4) measured 44, mean D 0.656, min 0.498
    Pearson measured 48, mean D 0.834; tail premium (Pearson D - tail D) mean 0.179
    unmeasured on the tail: the 4 crypto patches, every pair thin_tail
      (e.g. crypto/global/commodity-gold: 19 of 19 members, 18-42 joint of ~1,809 shared)

- **D-O1 carried 1.0 (today):** over-credits every measured patch; mean truth by the ruled estimator is 0.656, so the prior overstates by ~52% on average and by up to 2x (min D 0.498, `equity/US/unclassified` 0.569). Breaks C-O10.
- **D-O2 1 - clip(Pearson):** measures all 48 but credits 0.179 more diversification on average than the tail; R-CL-17/R-CL-18 rule DOWNSIDE correlation for g4 precisely because the average is "smallest exactly when it matters least" (`tail_correlation.py`). Breaks a settled ruling.
- **D-O3 1 - clip(g4 lower-tail rho to the held book):** 44 of 48 measured; crypto stays unmeasured (thin tails, R-CL-25: unmeasured is not zero). Holds on the record; its basket question is pre-mortem 3.
- **D-O4 0 until measured:** zeroes 4 patches on no evidence. Breaks the docstring's own reason and R4 (c) in the other direction.

**C-O9, latency, `measure_latency.py`** (fabric ledger, 104,491 LOOK rows):

    LOOK stages: sentinel 94,779, hand_off 9,712   (ledger_folds says: none)
    first L1/sentinel look -> hand_off: min -1,665, median 19, max 100 days

The negative latencies are hand-offs dated by a BAR date (`S-BG-6843`, `occurred_at` 2022-02-16); the positive ones measure time since the fabric first looked at the PATCH (2026-09-01), not since the edge was found — the table keeps no history. **The fabric half of C-O9's latency is not measurable on the ledger as written.**

**C-O9, creation half and edge life, `measure_spawn_to_pass.py`** (KC4 pool, tester registry):

    admitted 49, all 49 with a spawn row; spawn -> verified (passed): 0 to 10 days
    by family, median days: buy_and_hold 0 (35), breakout 0, divergence 1, macd 1,
      rsi_reversion 1, stoch_rsi 2, ma_crossover 3, ma_cross 10, stretch_reversion 10
    repeat screens of one instrument+rule: 8,541 pairs, median gap 5 days, max 56;
      present -> present on the next repeat 6,546 of 6,793 (96%)

- **L-O1 carried 1.0 (today):** no latency, no life. Breaks C-O9's acceptance ("measured ... not assumed").
- **L-O2 2^(-L/H), L from the fabric ledger:** L is negative or measures the fabric's age. Breaks on the store.
- **L-O3 2^(-L/H), L = spawn -> passed per family, H measured from our own re-screen persistence:** the 96% persistence is an OVERLAP artefact: repeat screens 5 days apart read windows of 252 bars, sharing ~98% of their bars; no repeat is 252 bars apart (max gap 56 days). Breaks on hindsight / reused data — H cannot be measured on our stores today.
- **L-O4 2^(-L/H), L = spawn -> passed, H a priori from literature:** depends on section 2 finding a half-life in days for these rule families. Materiality, by arithmetic: with L <= 10 days, the factor is >= 0.90 unless H < 66 days, and >= 0.99 for L <= 1 unless H < 69 days; for 42 of the 49 admitted strategies L <= 1. A priori H would move the index little and rest on no measurement.
- **L-O5 measure and report the latency, keep the factor None until edge life is measured:** honest to R4 (c); leaves C-O9 unenforced, with the measured L and the unmeasured H named in the basis. Breaks C-O9's "the factor is present" acceptance.
