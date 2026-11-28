# R-CL295 — which bars F59's occasion reads, and D7 §3.2's computed arm (F87-OCCASION-STALE-EVIDENCE)

Session A8, worktree wt-A8, 2026-11-13. Cluster `F87-OCCASION-STALE-EVIDENCE`,
row **CL-295**, handed by addendum 796 together with the build of D7 §3.2
(items 1–4 of that addendum's "What this changes, to be built"). Base commit
0828be04.

---

## 0. PRE-REGISTRATION — written before `scripts/mc_f87_occasion_window.py` was run

**The question.** F59's occasion (`regime_proposals.probe_vol_quantile`)
tests coverage and computes the restoring value over EVERY labelled bar. The
live labeller's threshold reads only the last `THRESHOLD_DEPTH_BARS` (1,008)
bars (F60). Which bars should the occasion and the restoring value read, so
that a proposal names the value that is right GOING FORWARD, at an acceptable
cost in power?

**The occasion rules under test** (each a pure function of one hit sequence;
`D` is `regime_estimator.THRESHOLD_DEPTH_BARS`, IMPORTED, never restated):

| Rule | Occasion reads | Restoring value reads | Extra condition |
|---|---|---|---|
| **A, whole** (incumbent, the RED twin) | all labelled bars | all labelled bars | — |
| **B, depth** | the last `D` labelled bars | the last `D` labelled bars | — |
| **C, whole + direction** | all labelled bars | the last `D` labelled bars | decline unless the depth-window restoring value lies on the same side of the incumbent as the whole-history one |
| **E, both** | all bars AND the last `D` bars, each at the same alpha | the last `D` labelled bars | — |

No rule introduces a number. `D`, alpha, the median floor, the grid, the
worlds and the arm's three numbers are all imported.

**The arm** is D7 §3.2 as ratified (addendum 796), COMPUTED, nothing
adopted: on a raise at sweep `t` the arm opens with the proposed value; it is
decided at `t + W` by the replication criterion (the incumbent's hit share on
bars `[t, t+W)` lies on the side the proposal predicted, one-sided, at
`alpha·6/(π²k²)` with `k` counting every decision ever taken on the
parameter, with its own lag-1 inflation); the instrument is then held for a
cooldown `C = W`. `W = 3,767` (`mc_adopt_under_cooldown.W_REP`). The
incumbent never changes (computed arm). A KEPT arm is a promotion candidate.

**The worlds** are `mc_adopt_under_cooldown`'s four kinds (F59's generator,
the live labeller FILTERED-2), with the operating span shortened to
`2·W + 252` labelled bars because only the replication criterion is run.
Sweeps every 21 bars from labelled bar 1,750. Truth = the grid value whose
share over the LAST `W` labelled bars is closest to 0.30 (the gate's own).

**Predictions, registered:**
- **P1.** On STALE worlds, B and C each open fewer arms per world than A,
  and the median |first proposed value − truth| is smaller than A's.
- **P2.** On MATERIAL worlds, A's power (first arm kept toward truth) is at
  least `POWER_FLOOR`; B's power is lower than A's. Whether B's is still at
  least `POWER_FLOOR` is the open question, and it decides between B and C.
- **P3.** On UNCHANGED worlds, no rule opens more arms per world than
  `RATCHET_BAND` would allow as a false keep rate; the ratchet (keeps not
  toward truth) is inside `RATCHET_BAND` for every rule on every kind.
- **P4.** E is dominated: it has B's power loss without B's simplicity.

**The decision rule, fixed now.** A rule is ADMISSIBLE if, on every seed, its
ratchet is inside `RATCHET_BAND` on unchanged and stale worlds and its power
at N = 1 is at least `POWER_FLOOR` on material worlds. Among admissible
rules, the one with the fewest arms per stale world is chosen; ties go to B
(the labeller's own window, no extra condition). If A is the only admissible
rule, nothing about the occasion window is changed, and that result is the
finding (R3: a build that does not move the verdict). If no rule is
admissible, the gate is RED and nothing is built on it.

**Seeds:** fixed 7 and 11; fresh = the run day's ordinal (2026-11-13 →
739933). 200 worlds a cell. The fixed-seed run is repeated to check it is
byte-identical.

### 0.1 Version 1 was RED on its own design — VERSION 2 registered before the full run

Version 1 ran once, `--quick` (40 worlds a cell), seed 7 only, 2026-11-13; no
artifact written (sha1 of the record c00c551b739e). It was RED, and both
defects are the gate's, found by running it, not by reading it:

- **(a) The stale plant measured the wrong proposal.** The stale world's
  drift stops at raw bar 2,300, AFTER the first look (labelled bar 1,750), so
  at the first look every window, the labeller's own included, still sees an
  ongoing decline and every rule raises (A 1.000, B 0.950, C 1.000, E 0.950)
  with the same first-value error (0.175–0.18). No window can know the drift
  is about to stop. CL-295's harm is the RE-RAISE once the labeller has
  absorbed the decline: arms per stale world A 1.650, C 1.375, B 0.950,
  E 0.950. The verdict "A's first value is farther from truth" was unfit.
- **(b) The admissibility rule did not count false occasions on healthy
  worlds.** B opened an arm on 0.675 of UNCHANGED worlds (A, C, E: 0.000).
  The arm reverted every one (ratchet 0.000), but each spends family alpha
  (`k` rises, so later power falls) and puts a wrong value on the record.
  That is a sliding 1,008-bar window looked at ~370 times a world: the
  repeated-look problem (Armitage 1969), moved from the keep test to the
  occasion. P3 as written did not catch it.

**Version 2, registered now (nothing else changes):**
- New measure **`after_absorb`**: the share of worlds on which an arm is
  opened at a look `t ≥ absorbed`, where `absorbed` is the labelled index of
  the stale world's stop bar plus `D` (from then on every threshold sample is
  post-drift). Reported on every kind; on unchanged and material worlds it
  counts arms after the same index.
- **Admissible** additionally requires, on every seed, **arms per unchanged
  world no greater than A's** (a fix may not add false occasions on a healthy
  world; no new number).
- **Choice:** among admissible rules, the lowest worst-seed `after_absorb`
  on stale worlds; ties to the fewer stale arms, then B, then C, then E.
- **Plant (RED on HEAD):** A's stale `after_absorb` ≥ 0.5 on every seed (the
  CL-295 fault fires), and the chosen rule's is lower on every seed.
- **Predictions:** P5, B is NOT admissible (it fails the unchanged rule).
  P6, E is admissible and is chosen, with `after_absorb` near 0 on stale
  worlds; C stays near A because its occasion still reads the whole history
  and its direction gate passes whenever the recent share is merely noisy
  on the same side.

---

## 1. Route — R4, in order

**The claim, with its file and quote.** `adaptive_apex/research/regime_proposals.py`,
`MIN_LABELLED_BARS`' basis: *"The window the occasion is measured on: the
whole labelled series."* `probe_vol_quantile` ran `coverage_test(hits, ...)`
and `restoring_quantile(series, declared)` over every labelled bar, while
`filtered_labels` sets each threshold from its last `THRESHOLD_DEPTH_BARS`
(1,008) bars.

1. **Our own cached data — ANSWERED (§8).** On the ten regime-loop
   instruments under FILTERED-2, five raise on the whole history (ADA, AVAX,
   BTC, ETH, LINK). On the labeller's own last 1,008 bars ADA reads 0.315 and
   ETH 0.323 against the declared 0.30, and their restoring values there are
   0.707 and 0.717: the incumbent 0.70 is right going forward. At least two of
   the five live raises are stale.
2. The docstring: the whole-history window was DERIVED for power (effective
   sample 74-196), before F60 bounded the labeller. Its basis predates the
   labeller it now reads.
3. Provenance and its scope: F60's note §3.3 read the post-bound raises as
   *"residual whole-history under-coverage — concentrated where the first
   1,008 bars have not yet accumulated"*. That scope (warm-up bars) is exactly
   the evidence the labeller no longer holds.
4. Consumers: the raised row's forecast heads, the A4 offer, and from this
   build D7 §3.2's arm, whose keep decisions spend family alpha.
5-7. Not needed; the claim SURVIVES at step 1 with a measurement.

**Two further findings on the same path, routed the same way:**
- **CL-714 (logged through the door, K06).** `raise_from` never copied
  `labeller_version` into the raised row, while `_score`'s comment says the
  field *"was added in the same act as the bound"*. R4 clause (a): the comment
  and the code disagree. Every post-F60 row would be scored under FILTERED-1.
  It was found by running the arm: the material arm's incumbent share read
  0.000 under the fallback and 0.161 under FILTERED-2, which flipped the
  verdict.
- **`how_to_decide` pointed at the wrong record.** Each raised row told the
  reader to run `scripts/proposal_decide.py --id RP-...`. That script read
  `shadow_proposals`' record, so every RP- id was answered *"never raised"*.
  This is addendum 796 item (3)'s own surface and is fixed by that build, so
  it is recorded here, not logged.

## 2. Differential

| Candidate gap | What separates it | Verdict |
|---|---|---|
| **G1, the occasion's evidence window is wider than the labeller's memory** | Stale worlds re-raise after absorption under A (0.555-0.575) and not under a rule that also reads the depth window (0.020-0.055); ADA and ETH on our stores | **The gap** |
| G2, the occasion's SIZE under long memory (F65) | F65's size holds on any window; the stale re-raise happens on Markov worlds, where F65's size is correct (0-0.5%) | Not this; F65 owns it |
| G3, the labeller's own window (F60) | F60 is folded and correct; the labeller absorbs the decline (the depth-window share returns to 0.30) | Not this |
| G4, the occasion is right and the stale raise is harmless | Under D7 §3.2 a stale raise spends family alpha (k rises, later power falls) and records a wrong value | Refuted for the ruled regime |

## 3. Gap (R3)

**Missing:** a rule tying the occasion's evidence to the labeller state that
produced it. **What the system does today without it:** after any past
volatility shift the labeller has absorbed, the occasion re-raises a proposal
whose value restores the OLD bars' share. On our stores today that is ADA-USD
and ETH-USD. Under D7 §3.2 each such raise opens an arm that spends family
alpha on evidence the labeller no longer holds.

**What the mechanism does that the check does not require.**
- It records *why* nothing was raised, as its own status (STALE_EVIDENCE)
  with both windows' statistics on the row, so a reader can tell "absorbed"
  from "no deviation".
- Every raise's restoring value is read on the labeller's own window, so even
  a correct raise names the forward value.
- The window is IMPORTED from `labeller_depth(LABELLER_VERSION)`: when the
  labeller's depth changes, the occasion's window follows with no second
  edit.

## 4. Classification

The delegation interval, item by item:
- Money, venue orders, universe, compliance: none.
- **A §51 amendment:** D7 §3.2 is RATIFIED (addendum 796); this build
  transcribes and implements it and amends nothing.
- An append-only rewrite: none. The D7 note gains a section; nothing in it is
  struck.
- An external send: none.
- **A new number in a decision path:** none. The occasion's window is
  imported. W 3,767, the replication criterion, the cooldown and the spending
  are the ratified gate's own, pinned equal by test. The decision path is a
  SHADOW proposal that applies nothing.

**Not parked.**

## 5. Pre-mortem — "this fix failed in a month: why?"

- **The conjunction delays real raises.** Measured: latency about 300 bars
  against 0-52 under A, and power 0.880-0.915 against 0.960-0.985. Under a
  3,767-bar arm, 300 bars is 8% of a window. Stated, not hidden.
- **The depth window's restoring value overshoots on material worlds.**
  Ratchet on material worlds (KEPT arms not toward the forward truth): E
  0.085-0.115 against A 0.015-0.035. This was not in the registered
  admissibility rule, so it is recorded, not tuned against.
- **A labeller version without a depth** (FILTERED-1 maps to None):
  `EVIDENCE_DEPTH` is then None and the occasion reads the whole history, the
  HEAD behaviour. That is correct for an unbounded labeller.
- **Fixtures that assumed the whole-history occasion**, measured:
  `tests/test_f59_regime_proposals.py`'s DRIFTED world is F60's warm-up
  residual (its own last 1,008 bars read 0.206, not significant) and now reads
  STALE_EVIDENCE. Seven of its seam tests change only the world's drift
  (-0.00015 to -0.0003), by function identity. No assertion changed.

## 6. Leg one — graded sources, both ways

Read this session by a research agent; PDFs in the session scratchpad,
nothing written to the repo. Quotes as read.

| Grade | Source | Quote | Bearing |
|---|---|---|---|
| A | Escanciano & Olmo (2010), *JBES* 28(1):36-51 (CAEPR WP 2007-005) | FROM SOURCE: *"These distortions are remarkably important for backtesting exercises using large out-of-sample sizes and small in-sample sizes for estimating the parameters."* *"The larger the parameter π = P/R the higher the distortions ... overrejection"* | FOR: whole history is π ≈ 1-4.6 against a rolling R of 1,008. Scope: parametric VaR; our labeller is an empirical quantile |
| A | Giacomini & Rossi (2010), *J. Applied Econometrics* 25(4):595-620 | FROM SOURCE: *"a measure of the relative local forecasting performance"*; global averages lose information *"that is lost when looking for the model that forecasts best on average"* | FOR local evaluation under instability |
| A | Leisch, Hornik & Kuan (2000), *Econometric Theory* 16 (extended abstract read) | FROM SOURCE: *"the CSW tests are less sensitive to a change occurring late in the monitoring period, but the proposed tests are not"* | FOR a moving window when the change is late |
| A | Pesaran & Timmermann (2007), *J. Econometrics* 137:134-161 | FROM SOURCE: *"it can be optimal to use pre-break data"*; *"the benefits from using more pre-break data increases when breaks are small, difficult to detect and occur late in the sample"* | **AGAINST** a pure short window |
| A | Clark & McCracken (2009), *IER* 50(2):363-395 | FROM SOURCE: *"combination can often provide improvements in forecast accuracy relative to ... the recursive scheme or the rolling scheme"* | **AGAINST** a pure short window; FOR combining |
| A | Chu, Stinchcombe & White (1996), *Econometrica* 64(5):1045-1065 | FROM SOURCE: *"these one-shot tests cannot be applied to monitor out-of-sample stability each time new data arrive"* | Neutral on the window. It is the mechanism of version 1's defect (b): repeated looks inflate false alarms |
| A | Escanciano & Pei (2012), *J. Banking & Finance* 36(8) | FROM SOURCE: *"the unconditional backtest is always inconsistent for backtesting HS and FHS models"* | A CAUTION beyond this row: it concerns the test family on any window. Carried as a LEFTOVER |
| A | Christoffersen (1998), *IER* 39(4) | FROM SOURCE: *"merely testing for correct unconditional coverage"* is insufficient | Neutral; F59 §6(a) already records why its independence leg is not used |
| — | Kupiec (1995); Page (1954); Lorden (1971); Rossi (2013) | NOT REACHED | Shapes nothing |

**What the AGAINST sources cost the design.** Pesaran-Timmermann and
Clark-McCracken are why the depth window ALONE (rule B) is not the answer:
both say the long sample carries information a short one lacks. Rule E keeps
the whole-history test as the first conjunct, for its power, and asks the
depth window only to CONFIRM. In Clark-McCracken's terms this is a
conjunction, not a blend. A weighted blend is untested, and is carried as a
grade-E candidate (§10).

## 7. Reconciliation — code, vault, research

- **Code** (HEAD): the occasion reads every labelled bar, with a basis
  derived before F60 bounded the labeller. The raised row drops
  `labeller_version` (CL-714), and `how_to_decide` points at the wrong record.
- **Vault:** D7 §3 says *"shall not be applied"*. Addendum 796 RATIFIES §3.2
  and hands items (1)-(5) to F87. The vault note had no §3.2 until this build:
  an unbuilt intent, 25 days old.
- **Research:** split. A local window is supported for evaluation under
  instability; Pesaran-Timmermann and Clark-McCracken argue for keeping the
  long sample in estimation.
- **Why they disagree.** (i) A stale basis: the occasion's window was derived
  for power on an unbounded labeller. (ii) An unbuilt intent: §3.2. (iii) The
  research answers two different questions, ESTIMATION error and EVALUATION
  validity. The occasion is an evaluation of the labeller as it now runs; the
  restoring value is an estimate, and E reads it on the window the labeller
  will run on.

## 8. Own measurement and simulation

**Own stores.** Measured on this tree under FILTERED-2, from the `artifacts/`
price files, with series to 2026-08-25:

| Instrument | Whole share (sig) | Last-1,008 share (sig) | Restoring, whole → last-1,008 | HEAD | Rule E |
|---|---|---|---|---|---|
| ADA-USD | 0.215 (yes) | 0.315 (no) | 0.610 → 0.707 | RAISE | STALE_EVIDENCE |
| AVAX-USD | 0.150 (yes) | 0.196 (no) | 0.545 → 0.610 | RAISE | STALE_EVIDENCE |
| BTC-USD | 0.226 (yes) | 0.177 (yes) | 0.614 → 0.552 | RAISE | RAISE |
| ETH-USD | 0.226 (yes) | 0.323 (no) | 0.634 → 0.717 | RAISE | STALE_EVIDENCE |
| LINK-USD | 0.209 (yes) | 0.264 (no) | 0.573 → 0.657 | RAISE | STALE_EVIDENCE |
| SOL-USD | 0.143 (yes) | 0.159 (yes) | 0.474 → 0.515 | DECLINE (floor) | DECLINE (floor) |
| ATOM, DOT, XLM, XRP | not sig | — | — | NO_OCCASION | NO_OCCASION |

AVAX and LINK are not clean absorbed cases. Their recent share is below 0.30
but not significantly so, at an effective sample of 50-63. That is E's power
cost, recorded as such and not read as stale.

**Simulation.** `scripts/mc_f87_occasion_window.py` version 2, record
`artifacts/mc_f87_occasion_window.json` (sha1 prefix 290c7b3efedf). 200 worlds
a cell, seeds 7, 11 and 739933, the live labeller FILTERED-2. Every world's
cache was checked causal, and its window occasion equal to `coverage_test`.
A second full run gave sha1 290c7b3efedf again, byte-identical, on the module
AFTER this build (the gate reads only functions the build did not change).

| | A whole | B depth | C whole+dir | **E both** |
|---|---|---|---|---|
| unchanged: arms/world | 0.010-0.055 | **0.700-0.725** | 0.010-0.055 | 0.000-0.020 |
| stale: after_absorb | **0.555-0.575** | 0.030-0.070 | 0.320-0.345 | **0.020-0.055** |
| stale: arms/world | 1.550-1.575 | 1.010-1.060 | 1.320-1.345 | 1.000-1.045 |
| stale: ratchet | 0.035-0.065 | 0.035-0.060 | 0.030-0.060 | 0.030-0.060 |
| material: power N=1 | 0.960-0.985 | 0.885-0.935 | 0.905-0.935 | 0.880-0.915 |
| material: ratchet | 0.015-0.035 | 0.065-0.110 | 0.065-0.095 | 0.085-0.115 |
| material: latency (bars) | 0-52 | 42-95 | 42-95 | 294-347 |
| btc-sized: power | 0.990 | 1.000 | 1.000 | 1.000 |
| admissible | yes | **no** (unchanged) | yes | yes |

**Decision by the registered rule: E.**
- The plant held: A's stale after_absorb is at least 0.5 on every seed, and
  E's is lower on every seed. GREEN.
- P5 held: B is inadmissible.
- P6 held: E is chosen, with after_absorb at most 0.055.
- P1 held for arms per stale world. The first-value error could not separate
  the rules (§0.1).
- **P4 is refuted:** E is NOT dominated by B. It is the only rule quiet both
  on healthy worlds and on absorbed evidence.

## 9. Break-test before adopting

| Check | Verdict |
|---|---|
| Reused holdout | The choice was made in simulation, not on the ten instruments; §8's store table was read after and changes nothing |
| Hindsight labels | None: the labeller is causal, the prefix check runs per world, and the depth window is a suffix of causal labels |
| Small N per cell | The depth window's effective sample is 34-69. That is why E keeps the whole-history conjunct, and why AVAX and LINK read as power-limited, not stale |
| Uncounted trials | Four rules, all registered before the run, and version 1 is on the record (§0.1). The material-ratchet finding is reported; no fifth rule was tried after seeing it |
| Cost differences | None: no order, size or cost |
| A settled ruling it re-opens | None. D7 §3.2 is built as ratified; W, the criterion, the cooldown and the spending are pinned to the ratified gate; H45 is untouched (no gate threshold, floor or evidence parameter) |
| An existing module it duplicates | None. `replication_keep` and `spent_alpha` are ports of the ratified gate's functions, pinned equal by test, because a library may not import a script. `shadow_proposals` keeps its own record |
| The gate's own claimed invariants | (1) The window occasion equals `coverage_test` at sampled looks on every world (`window_ok`). (2) The worlds are F59's (`same_generator_check`). (3) The plant can fire: A's stale after_absorb is at least 0.5. Version 1's defect (a) was a plant that measured the wrong proposal |

**Agreement:** the three legs agree that evidence older than the labeller's
memory must not raise a proposal:
- the local-evaluation sources;
- the stale re-raise, measured at 0.555-0.575 under A;
- ADA and ETH on our own stores.

They **disagree on how much of the long sample to keep**:
- Pesaran-Timmermann and Clark-McCracken keep it;
- the depth window alone (B) false-fires on healthy worlds.

The conjunction resolves it by keeping the whole-history test, not by picking
a side. One cost is recorded and left unresolved: the material-world
overshoot ratchet, 0.085-0.115 under E.

## 10. Provisionals, known gaps, LEFTOVERS

These are self-resolved and break-tested. They are **PROVISIONAL**: in force,
awaiting presentation under addendum 718.
- **R-F87-1.** The occasion rule E (both windows), chosen by the rule
  registered in §0.1. Break-test: §8. Known gap: power 0.880-0.915 against A's
  0.960-0.985, latency about 300 bars, and material overshoot 0.085-0.115.
- **R-F87-2.** For the regime class, `proposal_decide.py` refuses promotion
  unless the arm is KEPT, and refuses any act on an open or REVERTED arm.
  Grounds: §3.2(4), *"a kept arm is a PROMOTION CANDIDATE"*.
- **R-F87-3.** A raise during an open arm or its cooldown is still raised:
  its forecast heads are scored, so G6's calibration count keeps growing. It
  opens no second arm, so there is one arm per instrument and parameter.
- **R-F87-4.** A window whose hits never vary is REVERTED. That is the
  ratified gate's `one_sided` behaviour, ported. Known gap: an all-calm window
  is the strongest under-coverage, and it cannot keep.

**LEFTOVERS:**
- The unconditional coverage test is inconsistent for historical-simulation
  quantiles on any window (Escanciano & Pei 2012) — `LIMIT — the test family
  is F59's ruled design and F65's measured size, not this row's window`
- A weighted whole-plus-depth blend (Clark & McCracken 2009) is untried —
  `LIMIT — a grade-E candidate, pre-registrable on this gate's worlds`
- E's material overshoot ratchet, 0.085-0.115 — `LIMIT — outside the
  registered admissibility rule, recorded and not tuned against`
- F59's sweep runs under no schedule, so no arm opens on live data until it
  does — `CL-195`
- The universe class's arm needs an adoption environment that does not
  exist — `LIMIT — CL-48 link 3 reads PENDING AN ADOPTION ENVIRONMENT, owed by
  a fenced creation-loop arm or a switchback`
