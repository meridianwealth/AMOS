# R-F87-3 and R-F87-4 — a raise while the arm is blocked, and the all-calm window (F87-OCCASION-STALE-EVIDENCE, sent back)

Session A8, worktree wt-A8, 2026-11-13. Base 417ef89f.

Both provisionals were self-resolved in `research/R-CL295-occasion-evidence-window.md` §10 and **sent back by Hussain through amos-assistant**: they rested on the seven shared checks only. The method (addendum 411) wants graded research and a Monte Carlo for any self-resolved ruling. R-F87-1 and R-F87-2 were ratified "a" in the same message.

- **R-F87-3 (as built):** a raise during an open arm or its cooldown is still raised, and its forecast heads are scored. It opens NO second arm: one arm per instrument and parameter.
- **R-F87-4 (as built):** a window whose hits never vary is REVERTED (`regime_proposals.replication_keep`, ported from `scripts/mc_adopt_under_cooldown.one_sided`).

## 0. PRE-REGISTRATION — written before `scripts/mc_f87_arm_blocking.py` was run

### 0.1 What the code does today, read first

**The blocked raise.** F59's sweep re-reads the occasion at every look, so a deviation that persists is RAISED AGAIN at the first look after the cooldown ends (`RegimeProposalRecord.raise_from`, `arm_blocker`). Dropping a blocked raise therefore delays nothing for a persistent deviation. It differs from a queue in one respect only: a queue opens at cooldown's end on the value raised EARLIER, without re-reading the occasion then.

**The ratified frame.** D7 §3.2 (2) (addendum 796, text in `research/R-ADOPT-UNDER-COOLDOWN.md` §8) says *"the COOLDOWN, equal to the window"*. A STACKED design opens a second arm inside the first arm's window or cooldown. It would re-open that ratified clause, so it is run here as a REFERENCE, measuring the confounding the assistant asked about, and is never adoptable by this note (seven checks, "a settled ruling it re-opens").

### 0.2 The worlds — `mc_adopt_under_cooldown`'s generator and constants, imported

Every number is imported from `scripts/mc_adopt_under_cooldown.py` (`M`) or `scripts/mc_f87_occasion_window.py` (`F`) unless named here:
- the grid, the incumbent 0.70, the declared share 0.30, the sweep of 21 bars, the history of 1,750 labelled bars;
- W = C = 3,767, alpha spending, `RATCHET_BAND`, `POWER_FLOOR`;
- the labeller depth D = 1,008, and rule E as the occasion (R-F87-1, ratified "a").

**New numbers, each chosen a priori (R1):**
- **OPERATING = 4W + 252 bars.** That is room for TWO decision cycles (arm, cooldown, arm, cooldown) plus F87's 252-bar remainder. F87's 2W + 252 holds one decision, so drop and queue cannot differ in it. It is the least span that can separate them.
- **World kinds.** `unchanged`, `stale` and `material` are imported. Two are new:
  - `reverting`: the volatility level drifts at -4e-4 a bar (the stale kind's rate) for W bars from the stale stop bar, then at +4e-4 for W bars, then holds. That is a deviation that APPEARS and then is UNDONE inside one block: the case where a queued raise is stale by the time it opens.
  - `deep`: -6e-4 a bar with no stop, three times the material rate. It gives an all-calm window a chance to occur, which R-F87-4 needs. Whether it occurs is MEASURED, not assumed.
- **The generator** is `M.world` with a piecewise drift. With one segment it equals `M.world` bar for bar, checked on every run (`same_world_check`).

### 0.3 The policies

**R-F87-3**, all on rule E's proposal at each sweep look:

| policy | what it does |
|---|---|
| `drop` (as built) | a raise while blocked opens nothing; at cooldown's end the next look re-reads the occasion |
| `queue_first` | the FIRST value raised while blocked is opened at cooldown's end, without a re-read |
| `queue_last` | the LAST value raised while blocked is opened at cooldown's end, without a re-read |
| `stacked` (reference, re-opens §3.2 (2)) | every raise opens an arm at once, whatever is open or cooling down; each arm is decided at its own t + W, and k counts decisions in decision order |

**R-F87-4**, the decision on a window, under `drop`:

| criterion | what it does |
|---|---|
| `wald` (as built) | `one_sided`: a window with no variance is REVERTED |
| `exact` | as `wald`, except on a window with no variance in the PREDICTED direction (all calm when the proposal lowers the quantile, all volatile when it raises it). There it is an exact one-sided test under a two-state Markov chain whose stationary share is the declared one, and whose stay-probability on the observed state is estimated from the labelled bars BEFORE the window (out of window, causal): P(all calm) = (1 - declared) * p00^(n-1). KEPT iff P < alpha_k. A history with no transition out of that state REVERTS: untestable, as today. |

The exact form is Kupiec's (1995) point that the likelihood is DEFINED at zero hits. Under dependence it follows Christoffersen's (1998) first-order Markov hit chain. The variance-zero refusal is an artefact of the Wald form, not of the data.

### 0.4 The measurements, per policy, per kind, per seed

- `arms_mean` and `decisions_mean`.
- `ratchet`: the share of worlds with any KEEP away from the forward truth.
- `kept_toward_any`: the share of worlds with any KEEP toward it.
- `latency_toward`: the median bars from the operating start to the first toward keep's decision.
- `stale_opens_mean`: arms opened at a look where rule E would raise NOTHING.
- **For R-F87-4:**
  - `calm_windows`: decided windows with no variance;
  - `calm_predicted`: those in the predicted direction;
  - under `exact`, `calm_kept_toward` and `calm_kept_away`.

Truth is F87's: the grid value whose share over the last W bars is closest to the declared share.

### 0.5 Decision rules — registered here, applied as written

**R-F87-3.** `drop` STANDS unless `queue_first` or `queue_last`, on EVERY seed:
- (a) keeps `ratchet` ≤ `RATCHET_BAND` on unchanged, stale and reverting;
- AND (b) beats `drop` on material or deep, by either:
  - `kept_toward_any` higher by more than 2·sqrt(p(1-p)/200) at drop's own p (derived, beyond sampling noise); or
  - median `latency_toward` lower by at least W/4 bars (chosen a priori: a quarter-window is the smallest delay worth a ruling).

If both queues qualify, take the lower worst-seed reverting `stale_opens_mean`. `stacked` is recorded and never chosen.

**R-F87-4.** `wald` STANDS unless `exact`, on every seed:
- (a) keeps `ratchet` ≤ `RATCHET_BAND` on unchanged, stale and reverting;
- (b) has `calm_kept_away` = 0 on every kind;
- AND (c) raises `kept_toward_any` on deep or material.

**If no all-calm window occurs on any seed, the gap is RECORDED AS MEASURED-RARE**, with its frequency, and `wald` stands. A fix for a case that never arises is not adopted on these worlds.

### 0.6 Predictions — recorded whichever way they fall

- **P1:** `drop` ≈ the queues on material: same `kept_toward_any` within noise, latency within a sweep. The sweep re-raises a persistent deviation.
- **P2:** the queues open more stale arms than `drop` on reverting and stale worlds (`stale_opens_mean` > 0 against drop's 0).
- **P3:** `stacked` breaks the ratchet band on at least one kind, or opens at least twice drop's arms with no gain in `kept_toward_any`. Either is the confounding the cooldown exists for.
- **P4:** all-calm windows are rare on material (fewer than 1 in 100 decisions) and occur, if at all, on deep.
- **P5:** where they occur, `exact` keeps them toward the truth and never away.

### 0.7 Plants (RED expected) and twin

- **Plant `stacked`:** the reference above. RED if P3 holds.
- **Plant `calm_keeps_all`:** every no-variance window is KEPT, in either direction. RED wherever an all-calm window lies against the prediction. If none occurs, the plant is SILENT, and that is recorded as the worlds' limit, not as a pass.
- **Twin:** `drop` + `wald` is the build. It must reproduce F87's single-cycle rule-E figures in its first cycle: material `kept_first_toward` inside F87's 0.880-0.915 band ± 2 SE, on the fixed seeds.

**Seeds:** fixed 7 and 11 (F87's), fresh = the run day's ordinal (2026-11-13 → 739933). 200 worlds a kind.

## 1. Sources, graded (build method, addendum 411)

| # | Source | Grade | What it says | Bears on |
|---|---|---|---|---|
| 1 | Armitage, P., McPherson, C. K. and Rowe, B. C. (1969), "Repeated significance tests on accumulating data", *JRSS A* 132(2) | A | testing the same accumulating data repeatedly at a fixed level inflates the false-positive rate far beyond it | `stacked`: overlapping arms re-test the same bars |
| 2 | Lan, K. K. G. and DeMets, D. L. (1983), "Discrete sequential boundaries for clinical trials", *Biometrika* 70(3) | A | alpha spent over looks controls the family rate, but only if every look is counted | spending counts each stacked decision; the overlap makes them dependent, not extra information |
| 3 | Benjamini, Y. and Yekutieli, D. (2001), "The control of the false discovery rate in multiple testing under dependency", *Annals of Statistics* 29(4) | A | dependent tests need a dependence-aware correction | stacked windows share up to W - 21 bars |
| 4 | **Argues the other way:** Saville, B. R. and Berry, S. M. (2016), "Efficiencies of platform clinical trials: a vision of the future", *Clinical Trials* 13(3) | B: practitioners measuring their own design; Berry Consultants sells platform-trial design | running arms CONCURRENTLY is more efficient than one after another | the case FOR stacking. It holds for arms on DIFFERENT patients against a shared concurrent control; our arms share the SAME bars, which is the confounding |
| 5 | Bofill Roig, M. et al. (2022), "On model-based time trend adjustments in platform trials with non-concurrent controls", *BMC Medical Research Methodology* 22 | A | an arm judged against non-concurrent data is biased by time trends unless modelled | a QUEUED raise is evidence from before its window: the non-concurrent case |
| 6 | Page, E. S. (1954), "Continuous inspection schemes", *Biometrika* 41; Lorden, G. (1971), "Procedures for reacting to a change in distribution", *Ann. Math. Stat.* 42(6) | A | detection is a trade between delay and false alarm; a detector re-reading current data has no detection debt to carry over | `drop` re-reads at cooldown's end, so a persistent change is detected again with no loss |
| 7 | Kupiec, P. (1995), "Techniques for verifying the accuracy of risk measurement models", *Journal of Derivatives* 3(2) | A (the POF test, replicated across the VaR backtesting literature) | the coverage likelihood is defined at zero hits: LR = -2n ln(1-p) | R-F87-4: an all-calm window IS testable; the Wald form's refusal is the form's |
| 8 | Christoffersen, P. F. (1998), "Evaluating interval forecasts", *International Economic Review* 39(4) | A | hit sequences are first-order Markov under dependence; independence and coverage are tested jointly | the `exact` criterion's chain |
| 9 | **Argues the other way:** Escanciano, J. C. and Pei, P. (2012), "Pitfalls in backtesting historical simulation VaR models", *Journal of Banking & Finance* 36(8) | A | unconditional coverage tests can be inconsistent for historical-simulation quantiles | a rolling-quantile labeller's hits may not support any exact size claim; `exact` inherits this, and it is already F87's LIMIT |
| 10 | Dufour, J.-M. (2006), "Monte Carlo tests with nuisance parameters", *Journal of Econometrics* 133(2) | A | an exact test with an estimated nuisance parameter needs the parameter's uncertainty carried | `exact` plugs in the pre-window stay-probability; its size is checked here only on worlds, and stated as such |

## 2. Results — `scripts/mc_f87_arm_blocking.py` version 1, run as registered

Record: `artifacts/mc_f87_arm_blocking.json`. The script's sha1 over its JSON body is 9b137e592683; the file on disk is 62b9ac801077, after Windows' newline translation. Seeds 7, 11 and 739933, 200 worlds per kind.
- Every world's checks held: the occasion equals `coverage_test`, and the window occasion equals it too.
- The piecewise generator equals `M.world` bar for bar (`same_world_check`).
- **Twin GREEN:** `drop` + `wald`'s first cycle reproduces F87's rule-E material power: 0.895 (seed 7) and 0.880 (seed 11), inside 0.880-0.915 ± 2 SE.

**R-F87-3**, ranges across the three seeds:

| kind | measure | `drop` (built) | `queue_first` | `queue_last` | `stacked` (reference) |
|---|---|---|---|---|---|
| unchanged | arms / world | 0.00-0.02 | same | same | same |
| stale | stale opens / world | **0** | 1.18-1.24 | 1.18-1.24 | 0 |
| stale | ratchet | 0.030-0.060 | same | same | same |
| reverting | stale opens / world | **0** | 1.00 | 1.00 | 0 |
| reverting | ratchet | **0.425-0.505** | same | same | 0.580-0.650 |
| material | kept toward, any | **0.975-0.985** | 0.900-0.950 | 0.960-0.975 | 0.995-1.000 |
| material | ratchet | 0.135-0.165 | 0.090-0.125 | 0.150-0.180 | 0.320-0.365 |
| material | latency to a toward keep (bars) | 4,082-4,302 | 4,061-4,208 | 4,082-4,292 | 4,061-4,187 |
| deep | kept toward, any | 0.985-0.995 | same | same | same |
| any | arms / world, material | 2.1-2.2 | 2.4-2.5 | 2.4-2.5 | 303-311 |

**Decision by §0.5: `drop` STANDS.**
- Neither queue meets (a): reverting ratchet is over the band for both, as for every policy.
- Neither meets (b):
  - `queue_first` LOSES 0.03-0.08 of material power;
  - `queue_last` is within noise;
  - no latency gain reaches W/4 (942 bars): the largest is 95.
- Predictions:
  - **P1 holds:** latency within one sweep or so, power within noise for `queue_last`.
  - **P2 holds:** about one stale arm per world for each queue, against `drop`'s 0.
  - **P3 holds:** `stacked` breaks the band on reverting and material, with about 30-145 times `drop`'s arms (stale about 30×, deep 51×, reverting 111×, material 144×) and no gain beyond noise. The plant is RED.
  - P2 is where `queue_first`'s power loss comes from: it opens on a stale value and spends a decision's alpha on it.

**R-F87-4: `wald` STANDS — the gap is MEASURED-RARE.**
- **0 all-calm windows** on any seed or kind, including `deep`, whose drift is three times the material rate. **P4 holds; P5 is untestable.** The `calm_keeps_all` plant is SILENT, recorded as the worlds' limit, not as a pass.
- **On our own stores** (derived from data: `scripts/run_regime_proposals.series_for`, the regime loop's ten instruments, the live labeller at q = 0.70):
  - the longest single-state run is **712 bars** (ATOM-USD), against W = 3,767;
  - BTC 521, XLM 580, XRP 354; each of the others is 620 or less;
  - **0 of 141** W-bar windows, stepped by the sweep, have no variance;
  - seven of the ten instruments do not yet hold one full window.
- A no-variance window needs a single-state run 5.3 times the longest the estate has ever seen.

### 2.1 Two findings this gate did not ask for — recorded, not acted on

1. **Reverting worlds: ratchet 0.425-0.505 under EVERY policy, `drop` included.** A deviation that appears and is then undone within one block is KEPT at the end of its window, while the forward truth (the last W bars) has gone back. A computed arm decided over 3,767 bars cannot anticipate a reversal after its window.
   - It is not a property of what happens to a blocked raise: all four policies show it, so it does not separate them.
   - D7 §3.2 (4) makes a KEPT arm a PROMOTION CANDIDATE only. Promotion stays A4 behind G6, or a dated act, so nothing is applied on it.
   - It is a direct measurement of the cost Hussain was told in R-ADOPT-UNDER-COOLDOWN §8: *"for a daily-bar regime threshold the honest 'how long' is about ten years per decision"*. Carried as a LIMIT, and raised for the promotion route, not built here.
2. **Material worlds over two cycles: ratchet 0.135-0.165 for `drop`**, against 0.085-0.115 over F87's one cycle. This is rule E's overshoot, already F87's LIMIT (addendum 1202), measured again with room for a second decision. Carried as that LIMIT, updated.

## 3. Seven checks (addendum 411)

| check | finding |
|---|---|
| Reused holdout | Seeds 7 and 11 are F87's. They pin the twin, and they are not where any policy was tuned: no policy has a free parameter. The fresh seed 739933 agrees on every row. |
| Hindsight labels | Truth is F87's forward share, computed after all decisions. `exact`'s stay-probability reads only bars BEFORE its window. |
| Small N per cell | 200 worlds a kind. The R-F87-4 cell is EMPTY (0 calm windows), so nothing is concluded about `exact`'s size or power, and it is not adopted. |
| Uncounted trials | One version, run once on the full set after a 10-world smoke run that was not read for policy choice. Every policy is reported. |
| Cost differences | None. The arm is computed and nothing trades. |
| A settled ruling it re-opens | `stacked` would re-open D7 §3.2 (2)'s cooldown. It is run as a reference only, and it fails. `drop` is the ratified frame. |
| An existing module it duplicates | It reuses M's and F's worlds, criteria and constants; no new criterion enters the code. |

**Agreement:**
- The sources (Page and Lorden: a detector re-reading current data carries no debt; Bofill Roig: non-concurrent evidence biases) predict that a queue adds stale arms and no detection. The simulation measures exactly that.
- The code's sweep already re-raises.
- They DISAGREE with Saville and Berry's case for concurrency, which the gate's `stacked` arm shows does not transfer to arms sharing the same bars.
- For R-F87-4, Kupiec and Christoffersen show the all-calm window is testable in principle. Our stores and worlds show it does not arise.

## 4. The two asks

- **R-F87-3 — recommend RATIFY as built (`drop`).** Break-test: the table above.
  - The cheapest alternative, `queue_last`, buys nothing and opens about one stale arm per world.
  - `queue_first` costs 0.03-0.08 of material power.
  - `stacked` breaks the band.
  - Known gap: the reverting ratchet (§2.1 item 1) is the design's, not this choice's.
- **R-F87-4 — recommend RATIFY as built (`wald`, revert an all-calm window), with the exact one-sided test RECORDED as the ready alternative, not built.**
  - Measured-rare: 0 of 141 real windows and 0 on the worlds; the estate's longest run is 712 against 3,767.
  - Re-opens if a single-state run on any regime-loop instrument passes W/2 = 1,884 bars. That threshold is chosen a priori as the point at which a no-variance window becomes reachable inside one window's length.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Armitage, P., McPherson, C. K. and Rowe, B. C. (1969), "Repeated significance tests on accumulating data", *JRSS A* 132(2) (line 103) |
| A | Lan, K. K. G. and DeMets, D. L. (1983), "Discrete sequential boundaries for clinical trials", *Biometrika* 70(3) (line 104) |
| A | Benjamini, Y. and Yekutieli, D. (2001), "The control of the false discovery rate in multiple testing under dependency", *Annals of Statistics* 29(4) (line 105) |
| A | Bofill Roig, M. et al. (2022), "On model-based time trend adjustments in platform trials with non-concurrent controls", *BMC Medical Research Methodology* 22 (line 107) |
| A | Page, E. S. (1954), "Continuous inspection schemes", *Biometrika* 41; Lorden, G. (1971), "Procedures for reacting to a change in distribution", *Ann. Math. Stat.* 42(6) (line 108) |
| A | Kupiec, P. (1995), "Techniques for verifying the accuracy of risk measurement models", *Journal of Derivatives* 3(2) (line 109) |
| A | Christoffersen, P. F. (1998), "Evaluating interval forecasts", *International Economic Review* 39(4) (line 110) |
| A | **Argues the other way:** Escanciano, J. C. and Pei, P. (2012), "Pitfalls in backtesting historical simulation VaR models", *Journal of Banking & Finance* 36(8) (line 111) |
| A | Dufour, J.-M. (2006), "Monte Carlo tests with nuisance parameters", *Journal of Econometrics* 133(2) (line 112) |
