# R-F60 — the causal regime labeller's estimation window (CL-171)

*2026-10-09. Cluster `F60-REGIME-WINDOW-UNBOUNDED`, one row: CL-171. Evidence
folder: `artifacts/f60_regime_window_2026-10-09/` (the prototype, the selection
simulation, the robustness run, the holdout confirmation, the pilot replay and
the graded literature, each with the script that produced it). Gate:
`scripts/mc_f60_regime_window.py`, artifact `artifacts/mc_f60_regime_window.json`.*

---

## 1. Gap — named before the build (R3)

**What is missing.** A bound on the sample the live calm/volatile threshold is
estimated from. `regime_estimator.filtered_labels` took the 0.70 quantile of
EVERY past trailing-20-day volatility; nothing limited how far back.

**What the estate did in its absence.** On a falling volatility level the
high-volatility past held the threshold up and the volatile share drifted
toward nothing: 0.083–0.200 against a declared 0.300 on all ten regime-loop
instruments, and on the creation loop's equities the threshold sat so high
that **23 pilot windows of 368 to 2,400 bars saw one state only and were
KILLED by the pilot's two-regime rule for that reason alone** (§3.4). F59's
generator could propose the quantile but not the window, and on 6 of 10
instruments the restoring quantile fell below the median floor, so nothing in
the estate could act on the cause.

**What the mechanism does that no check requires.** (a) It names the labeller:
`LABELLER_VERSION`, with the retired unbounded labeller kept REPRODUCIBLE as
FILTERED-1, so a record made under one labeller is never re-derived under
another — F59's `_score` re-ran the live labeller on rows made before the
change, and would have scored an expanding-window forecast under a bounded
labeller. (b) It refuses a depth below R-EST-5's floor rather than accepting a
tuned one. (c) It moves no label KEY, so every caller's alignment is
untouched and only states can change.

## 2. Route — R4, in order, and what each step returned

1. **Our own cached data.** Reproduced the row's figures exactly with a
   prototype proved BYTE-EQUAL to `filtered_labels` on all ten instruments:
   shares 0.083–0.200, BTC 0.153→0.094, ETH 0.160→0.071, SOL 0.122→0.044,
   XRP 0.190→0.202, adjusted LR 7.50–34.18. **The row held.**
2. **The failing thing's own docstring.** `filtered_labels` justified its
   causality and its `min_history` floor; it said nothing about depth.
3. **The provenance and its scope.** The module's own `MIN_BARS` cites
   R-EST-5 — for `fit`, not for the labeller.
4. **Who consumes the value.** Measured, not listed: label KEYS are read by
   the cell gate (`"gate: no labels"`), `dated` filters and the pilot's
   bar-for-bar check — none depends on depth. STATES are read by the pilot's
   two-regime KILL (`research/pilot_test.py`, *"N regime label(s) spanned"*),
   the data gate's per-regime cells, the creation loop's regime weights
   (*"recorded, not acted on"*), the library backtest's `returns_by_regime`,
   the regime loop's live calls and F59's generator.
5. **The store that records what happened.** `data/trials/kc4_pool.jsonl`:
   1,232 pilot rows cite the two-regime rule, 46 (23 distinct pilots) as the
   SOLE reason.
6. **The ledger.** **R-EST-5 already rules the window** (Hussain,
   2026-08-14, verbatim): *"Floor = the greater of the longest indicator
   warm-up and 250 bars (Basel/FRTB-anchored minimum). Above the floor, depth
   selected by out-of-sample score with evidence recorded. Expressed in bars
   ... Fixed to the model version and travelling with its provenance; changing
   it is a refit with a record, never a runtime setting. Adaptive selection
   deferred with citation."*
7. **External research.** §4.

## 3. Reconciliation — code, vault and research

**The three disagree, and the reason is an unbuilt intent, not a missing
ruling.** CL-171 says the window *"needs its own research and its own ruling
rather than a code edit"*. The ruling exists: R-EST-5 governs window depth and
prescribes the route (floor, out-of-sample selection with evidence, fixed to
the model version). The code applied it to `fit` (`MIN_BARS = 250 +
LOOKBACK`) and never to `filtered_labels` — the path every live caller uses.
The row's own `needs_ruling` cell reads `no` while its text asks for one: R4
clause (a), the contradiction between two owners is the finding, and the
ledger settles it. **Where the code and a ratified ruling disagree, the code
changes**; no new ruling is raised (R2: an existing disposition is not
re-asked).

The research agrees with the ruling's shape and refines it: the A-grade
sources choose a window by out-of-sample loss (Inoue, Jin & Rossi 2017;
Pesaran & Timmermann 2007's cross-validation), warn that trying many and
keeping the best is snooping (Rossi & Inoue 2012), and prove the unbounded
window best when nothing breaks (Clark & McCracken 2009). R-EST-5's "adaptive
selection deferred" excludes the data-driven downweighting Giraitis,
Kapetanios & Price (2013) recommend — so that is measured as a comparator
only.

**One correction to a neighbouring note.** R-F59 §2 quotes Pesaran &
Timmermann as saying the trade-off *"cannot be exploited"* reliably. That
phrase is not in the working paper read here; its words are *"further
uncertainties that make exploiting the bias-variance trade-off difficult"*.
The substance stands; the quotation is corrected here and not in R-F59.

### 3.1 The measurement on our own stores (whole history, 10 instruments)

| Policy | Share range | Corrected occasion fires | Mean within-year forward-vol ratio |
|---|---|---|---|
| unbounded (FILTERED-1) | 0.083–0.200 | 10 of 10 | 1.195 |
| rolling 252 | 0.211–0.310 | 1 of 10 | 1.207 |
| rolling 1,008 | 0.143–0.265 | 5 of 10 | 1.198 |

*(Derived from data: `artifacts/f60_regime_window_2026-10-09/f60_proto_real.json`.
Indicative only — choosing among ten policies on this table would be the
reused holdout §6 forbids; the choice was made in simulation.)*

### 3.2 The holdout the selection never read — each instrument's LAST THIRD

| Universe | Occasion fires, unbounded → 1,008 | Mean abs(share − 0.30) | Forward-vol ratio |
|---|---|---|---|
| regime loop, 10 | **9 → 1** | 0.207 → 0.067 | 1.115 → 1.146 |
| other cached, 40 | **18 → 6** | 0.124 → 0.070 | 1.171 → 1.200 |

Pre-registered pass rule (fewer fires, lower error, information not lower by
more than 0.05): **PASS on both**. Calibration restored and the label's
information content RISES. `f60_holdout_1008.json`.

### 3.3 What F59's generator says now (dry run, nothing written)

5 RAISE (restoring quantile 0.545–0.634), 1 DECLINE (SOL-USD), 4 NO_OCCASION.
**The restoring value clears the median floor on 9 of 10**, against 4 of 10
before: the residual whole-history under-coverage — concentrated where the
first 1,008 bars have not yet accumulated — is now reachable by the parameter
route, which is what CL-171 said nothing could reach.

### 3.4 The pilot consumer, replayed

All 23 sole-reason two-regime kills replayed from the pool's own records
(window length from each row's basis, the holdout boundary from
`holdout.boundary_for_dated`, series truncated at the run date): **the
unbounded labeller spans ONE state in all 23 — the replay reproduces every
kill — and every bounded depth tested (252, 504, 756, 1,008) spans two or
three in all 23.** AMAT.US's 1,705-bar window was "calm" for seven years
because its threshold remembered 2000 and 2008. Approximate by construction
(stated in the script); the verdict change is the pilot's, and downstream
gates still judge those candidates.

## 4. Leg one — the graded sources

Read from source and quoted in `artifacts/f60_regime_window_2026-10-09/literature/F60_literature.md`;
the four marked ✓ were re-checked word for word against the extracted text by
this session.

| Grade | Source | What it says that bears on F60 |
|---|---|---|
| A | Clark & McCracken (2009), *IER* 50(2) ✓ | **THE SOURCE THAT ARGUES THE OTHER WAY**: *"in the absence of a break, the recursive scheme is always best"* — the cost of bounding, which §5 measures |
| A | Pesaran & Timmermann (2007), *J. Econometrics* 137 ✓ | *"it can be optimal to use pre-break data"*; with break times unknown, *"further uncertainties ... make exploiting the bias-variance trade-off difficult"*; proposes cross-validated windows and pooling |
| A | Pesaran & Pick (2011), *JBES* 29(2) ✓ | averaging across windows lowers RMSFE *"for all but the smallest breaks"*; when variance FALLS, windows spanning the high-variance past hurt the average — the reason AveW-with-expanding is not adopted |
| A | Pesaran, Pick & Pranovich (2013), *J. Econometrics* 177(2) | robust weights need no break date; the best-approximating exponential decay is 0.944–0.994; post-break-only estimation is *"highly inefficient"* |
| A | Giraitis, Kapetanios & Price (2013), *J. Econometrics* 177(2) | an a-priori downweighting rate is *"sub-optimal by its nature"*; select it by cross-validation — excluded here by R-EST-5's deferral, measured as a comparator |
| A | Pritsker (2006), *J. Banking & Finance* 30(2) | historical-simulation windows are UNDER-responsive and asymmetric — the second other-way source: a bounded window is slow by design |
| A | Rossi & Inoue (2012), *JBES* 30(3) ✓ | trying many windows and keeping the best is data snooping — why selection was pre-registered in simulation and real data used only to confirm |
| A | Inoue, Jin & Rossi (2017), *J. Econometrics* 196(1) | choose the window by minimising out-of-sample loss |
| A | US 12 CFR 217.205(b)(2) (as to the rule only) | at least one year, average observation lag at least six months — 1,008 bars has an average lag of 504 |
| B | Boudoukh, Richardson & Whitelaw (1998), *Risk* — trade magazine, selling nothing but not refereed | the age-weighted quantile; its test is average hit rate = declared share, OUR criterion |
| B | RiskMetrics (1996), J.P. Morgan — distributing a product | λ = 0.94 daily; average age ~16 bars, which the regulatory floor above would refuse |

Not leaned on: industry claims that BTC volatility fell (C, not read at
source); Bouoiyour & Selmi (2016), Feng et al. (2024), Sahiner (2022) are
single studies (E). **The premise that crypto volatility fell rests on our
own measurement**, not on literature: Bouri et al. (2019, A) find breaks and
long memory but their sample ends in 2016.

**None of these sources optimises a QUANTILE THRESHOLD for a declared share**;
all minimise point-forecast error. The loss here is ours, stated in §5.

## 5. Leg three — the simulation, and the decision rule fixed before it ran

Worlds: daily return = L_t·s_t·z_t, s_t log-AR(1) stochastic volatility
(φ 0.985; hit persistence 0.955–0.96 against 0.91–0.95 measured on the data —
slightly MORE persistent, stated), z_t Student-t(5); L_t one of STATIONARY,
DECLINE (to 0.35), BREAK DOWN (×0.5), BREAK UP (×2), SMALL BREAK (×0.85 —
Pesaran & Timmermann's case), RISE (×2), SPIKE (excluded from the decision:
the declared semantics does not settle whether a one-year spike is a new
current distribution). Oracle: the 0.30 tail of the CURRENT distribution,
L_t·Q*, which only a simulation knows. **Rule, written into the script before
the first run:** among depths eligible under R-EST-5 (252, 504, 756, 1,008,
1,512, unbounded), choose the smallest WORST-CASE accuracy regret over the six
deciding worlds; EW and AveW are comparators that could only send a finding
to R-EST-5's amendment route.

Over 200 seeds per world (`f60_sim_200.txt`):

| Depth | Worst-case regret | Stationary accuracy | Decline accuracy |
|---|---|---|---|
| **1,008 — chosen** | **0.028** | 0.901 | 0.871 |
| 1,512 | 0.032 | 0.917 | 0.853 |
| 756 | 0.044 | 0.884 | 0.868 |
| unbounded | 0.079 | **0.929** | 0.804 |
| 252 | 0.120 | 0.809 | 0.806 |

Comparators: AveW 0.031, EW-252 0.050, EW-126 0.094 — none beats 1,008 by a
point, so no amendment finding. **Robustness** at φ 0.97 (100 seeds,
`f60_sim_100_phi097.txt`): 1,008 again, by more (0.019; 756 at 0.032, 1,512
at 0.053). **1,512 sits within one standard error of 1,008 at φ 0.985** — the
rule chose; the margin is not claimed to be larger than it is.

**The gate** (`scripts/mc_f60_regime_window.py`, R-24 conforming) re-measures
it over 60 worlds per cell on fixed seeds 7 and 11 plus a fresh seed, with six
plants that each must fail their OWN clause: unbounded-as-live (drift),
over-short 252 (stationary cost above 0.05), floor-breach (accepts 100 bars),
lookahead (reads 40 bars past the label), version-mix (scores an old row with
the live labeller), drifted-map (a second copy of the depth). **18 of 18 RED
on their own clause, the twin GREEN, two runs byte-identical.**

## 6. Pre-mortem — the checks before adopting, and what broke

| Check | Finding |
|---|---|
| **Reused holdout** | The depth was chosen in simulation; real data's last third was read ONLY to confirm, with a pass rule written first. The whole-history table is labelled indicative. |
| **Hindsight labels** | None: the bound is causal (tested by the existing prefix test, a brute-force reference and the gate's shock test). |
| **Small N per cell** | 200 worlds per cell for the choice; the measured per-world sd (0.053) gives the gate's 60 a standard error of 0.0068 against a 0.019 margin. |
| **Uncounted trials** | Six eligible depths and three comparators, all reported; one rule, one choice. |
| **Cost differences** | None — the labeller takes closes and returns a state. |
| **A settled ruling it re-opens** | None; it APPLIES R-EST-5. R-EST-3's persistence holds (p11 0.90–0.95 at 1,008). R-VOC-4's state set is unchanged. |
| **An existing module it duplicates** | None: `capability_inventory --check` and a grep found one labeller; the depth lives inside it, not beside it. |

**What the build broke, and what this session's own gate got wrong** — three
false checks, all found by RUNNING them:

* **The causality check was too weak.** A plain prefix comparison missed a
  40-bar lookahead on 2 of 3 seeds, and three shocked cuts missed it on 1 of
  3: forty extreme values in a 1,008-bar sample move a 0.70 quantile about one
  percentile. It now uses about one hundred cuts, alternating shock and flat.
* **An R1 figure was reasoned, not measured.** The gate's first draft said the
  per-world sd was "~0.065, measured"; it was not. Measured over 300 worlds it
  is 0.053, and the comment is struck by the measurement.
* **A neighbouring test pinned an explanation that this build changes.** The
  F59 basis text said shortening the window is NOT proposed; it now says what
  was done and keeps the Pesaran & Timmermann citation the F59 test reads.

**A finding about a neighbour, not fixed here.** On a STATIONARY world with
persistent stochastic volatility, F59's Markov-corrected coverage test fires
on the UNBOUNDED labeller 17% of the time (7% at φ 0.97), not 5%: the
(1+ρ)/(1−ρ) correction assumes a first-order chain and volatility has long
memory (Bouri et al. 2019). F59's gate measured 5.1% on a two-state Markov
world — one that satisfies the correction's assumption. Under the bounded
labeller the same rate is 1% — the OPPOSITE error, an under-sized test that
loses power. Logged through the fault door as **CL-203** (cluster
`F65-OCCASION-SIZE-LONG-MEMORY`, OPEN, K00:measured), not fixed here: it is
the test's mechanism, not the window's.

## 7. Differential — what else could explain the drift, and why not

* **A real fall in volatility the labeller SHOULD report as calm.** That is
  the absolute reading of "volatile". The declared semantics is a 0.30 tail
  (`vol_quantile=0.70`), and `fit`'s R1 note says the volatile states *"name
  the tail"*; an absolute label would need a different parameter, not a
  drifting share.
* **Too few bars.** No: the drift grows with history, the opposite of a
  thin-sample effect.
* **The quantile, not the window.** F59 tested that route: the restoring
  quantile fell below the median on 6 of 10, so the quantile cannot absorb it
  without changing what the label means.
* **Feed seams or adjustments.** The same drift appears on the 40 other
  cached series, equities and FX included.

## 8. Classification

A **code defect against a ratified ruling** (R-EST-5 unapplied on the live
path), mechanism class: an estimator with an unbounded memory where its own
ruling bounds it. Not a D7 parameter adaptation (the window is code), not a
ruling gap, not a check defect.

**Agreement:** the three legs agree. The measurement shows the drift is real
and that a bounded sample removes it on data the choice never saw, with the
label's information content rising. The simulation reproduces both the
benefit under a level change and the literature's other-way result — an
unbounded window wins by 2.8 points when nothing breaks — and picks 1,008 bars
by a rule fixed in advance, at two persistence levels. The sources shape the
method (out-of-sample selection, no snooping, no averaging that keeps the
high-variance past) and R-EST-5 rules its form. They disagree on one point,
recorded rather than resolved: Giraitis et al. would choose the decay
adaptively, and R-EST-5 defers that. The second moving part stays deferred.

## 9. Honest limits

* The oracle is the declared semantics, defined only in simulation; real data
  has no ground truth and is judged by calibration and forward-vol separation.
* The simulated volatility is slightly more persistent than the data; the
  choice held at a less persistent setting, and was not tested at a more
  persistent one.
* For the first 1,008 bars of any series the bounded sample IS the full
  history, so early-sample under-coverage remains (F59's five raises).
* 1,008 bars is four years at 1d and ~168 days at 4h. R-EST-5's "expressed in
  bars" makes that the ruled behaviour, and no non-daily caller exists today.
* The bounded labeller is slow by design (Pritsker); fast reaction comes from
  the 20-bar feature, not the threshold.
* Records made before 2026-10-09 were made under FILTERED-1. F59 rows and the
  regime loop's rows say which labeller made them. Backtest rows carry
  `code_hash`, so they are attributable through git, not by a field.
