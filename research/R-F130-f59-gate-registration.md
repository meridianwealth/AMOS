# R-F130: F59's gate registered on a retired labeller (CL-516). Research to station 3

Session A4, worktree wt-A4, 2026-12-02. The hand is F130-F59-GATE-REGISTRATION (CL-516), dispatched from batch B-2026-12-02 as **RESEARCH ONLY to station 3 (ruling-blocked)**. The claim was refused as forecast: *"F130-F59-GATE-REGISTRATION is ruling-blocked by CL-516 — a blocked cluster holds no claim; research it to station 3"*. Nothing is built, the gate is not edited, and nothing is asked here. This note informs the ruling CL-516 carries. It does not recommend an act.

Head measured: 01c8b294 (wt-A4 after `tools/worktree.py sync`).

**Four-step: step 4 of 4**

**Simulation leg:** scripts/mc_cl516_registration.py

Section 7 is step 1 of the four steps for ruling CL-516: each option broken alone, measured on the stores. Steps 2 to 4 are owed (section 8).

## 0. The row, in its own words

CL-516 (vault `05-build/open-items.md`): *"F59's regime-proposal gate was registered on the unbounded labeller (FILTERED-1) and never re-registered when F60 bounded it (FILTERED-2, 1,008 bars): its size band floor, its power record (65 / 99 / 100%) and its committed GREEN record describe a labeller the live code no longer runs, so on live code it reads RED on four checks and its proof no longer matches the code it gates."* Needs-a-ruling: *"YES — re-registering a gate's worlds, floors and record is a change to a check (R3, the section 46.3 repair route), its own evidence and its own ruling, never taken in the same act as a build; R-CL203-1 (addendum 1046) deferred it to this row"*.

The ruling that put the gate on the accepted list is R-CL203-1 (addendum 1046, Hussain *"yes"*), extended by R-CL203-2 (addendum 1058) to a fourth check. `adaptive_apex/governance/accepted_reds.py` carries the entry: `"scripts/mc_f59_regime_proposals.py": AcceptedRed("R-CL203-2", 1058, "2026-11-03", frozenset({"twin", "plant uncorrected", "discrimination", "plant hindsight"}), "f59_print")`, with the comment *"every check leaves the list only by CL-516's build"*.

## 1. Station 1: the row re-verified (R4 steps 1-6, run today)

**Measurement.** `scripts/measure_f130_gate_labeller.py` (new, read-only). It calls the gate's own `run()`, never `main()`, because `main()` rewrites the tracked record. It runs once on the live labeller and once with `regime_proposals.filtered_labels` bound to `depth=None` (FILTERED-1). Every check reaches the labeller through that one name. Seeds 7 and 11, 200 worlds per rate cell, at 01c8b294.

| Check | FILTERED-2 (live) | FILTERED-1 (retired) | Row's figure (prod-8a, 1b5c2d2a, 2026-11-03) |
|---|---|---|---|
| green twin, corrected rate | 0.0% / 0.0% (0/2 quiet); mean share 0.3038 / 0.3061 | 3.5% / 4.5% (2/2 quiet) | 0/2, 0.0% |
| plant `uncorrected`, raw / corrected | 42.5% / 0.0%; 47.0% / 0.0% (0/2 RED) | 63.5% / 3.5%; 68.5% / 4.5% (2/2) | 0/2, raw 42.5%, corrected 0.0% |
| plant `hindsight` | **0/2**: seed 7 NO_OCCASION, seed 11 **STALE_EVIDENCE** | 1/2 (seed 11 DECLINE) | 1/2 live; F1 "RED on both seeds" |
| discrimination: size; power at -0.0001 / -0.0002 / -0.0004 | 0.0%; 10.5 / 76.5 / 100% and 11 / 74 / 100% | 3.5%; 65 / 99 / 100% and 58.5 / 98.5 / 100% | 0.0%; 10 / 76 / 100% |
| plant `bound-removed` | 2/2 | **0/2** (both UNTESTABLE) | not quoted |
| degenerate-horizon, silence, untestable | 2/2 each | 2/2 each | not quoted |

**Outcome: LIVE, and RESTATED in two clauses.**
- LIVE. The four accepted checks are still RED on live code. Twin, uncorrected and discrimination match the row to the tenth of a point.
- RESTATED (a). On the live labeller the hindsight plant is now **0/2**, not 1/2. Seed 11 reads STALE_EVIDENCE. That status did not exist when the row was measured: F87 / CL-295 (7c543daa, rule E) added it, and an occasion must now also hold on the labeller's own last 1,008 bars.
- RESTATED (b). **The gate is no longer GREEN on FILTERED-1 either.** `bound-removed` reads 0/2 there and `hindsight` 1/2, because rule E checks the last 1,008 bars and on FILTERED-1's drifted plant world they read UNTESTABLE. The gate has drifted from the code twice: at F60 (labeller) and at F87 (occasion). No combination of code that ever ran reproduces its record.
- The committed record `artifacts/mc_f59_regime_proposals.json` still reads `GREEN size 3.5% inside (0.01, 0.1); power 65% / 99% / 100%`. That is a FILTERED-1 reading from before F87.

**Plant precondition, measured (one world per seed, six seeds 7..23, live labeller).** The hindsight plant needs a RAISE to score. By drift per bar: -0.00005 and -0.0001: NO_OCCASION 5, STALE 1. -0.00015 (the plant's world): NO_OCCASION 2, STALE 4. -0.0002: RAISE 3, STALE 3. **-0.0003: RAISE 6 of 6.** -0.0004: RAISE 3, DECLINE 3. -0.0006: DECLINE 6. So the plant is RED today because its **world no longer meets its own precondition**, not because the seam scores on fitted bars. This is the same lesson `check_untestable` records: *"the gate went RED over a defect in the plant rather than in the design"*.

**What it does on the live store (R4 step 5, read-only, `data/loop_state/bg_regime_proposals.jsonl` in the live tree, 34 rows).**
- 4 raised rows, all on 2026-10-09: ATOM, BTC, XLM and XRP.
- 15 sweeps since then: 2026-10-09 and daily from 2026-11-19 to 2026-12-02. **None has raised a proposal since 2026-10-09.**
- 2026-12-02 sweep: STALE_EVIDENCE 5 (ADA, AVAX, BTC, ETH, LINK), NO_OCCASION 4 (ATOM, DOT, XLM, XRP; adjusted LR 0.77-2.77 against 3.8415), DECLINE 1 (SOL, the median-floor contradiction).
- `scripts/score_milestone.py --on 2026-12-02`, S1-7 regime class: *"BELOW_FLOOR — 4 raised, 0 resolved; 0 occasion(s) counted ... 0 of 5 occasions"*.

The under-fire CL-516 says the gate cannot see is therefore **visible in the live record**. It is not attributable to the occasion statistic alone: 5 of 10 instruments are held by rule E, which is a different mechanism. See §2, observation O-1.

## 2. Station 2: cluster by mechanism

**Owner.** `scripts/mc_f59_regime_proposals.py`. The gap is the gate's registration against a labeller version and an occasion version. CL-516 stays alone in F130, and the intake's three declined proposals (F60, F65, F87) stand.

**Attachments.**
- **F65's gate depends on F59's.** `scripts/mc_f65_occasion_size.py` `closes("MARKOV", ...)` imports `mc_f59_regime_proposals.world`, and it restates `SIZE_BAND = (0.01, 0.10)  # F59's ruled band`. Any re-registration that changes F59's world or band moves F65's MARKOV limit cell. Both are checks, so the §46.3 route covers both in one ruling or names the second.
- `tests/test_f59_regime_proposals.py` pins the gate's shape: `len(decl["red"]) == 6`, fixed seeds `[7, 11]`, `WORLDS_PER_CELL >= 200`, `SIZE_BAND[0] < alpha < SIZE_BAND[1]`, and at least three negative `POWER_DRIFTS`. A re-registration that keeps that shape leaves these tests standing.
- F87 / CL-295 (rule E) is the second change the gate was never re-registered against. It is folded and correct, so no new row is needed. It belongs in this row's Evidence as RESTATED (a) and (b).

**Observation O-1. Not logged; routed to amos-assistant as a candidate.** D7 §4's regime class, read by Rule A (*"at least 5 occasions per class"*, `milestone_score.RULE_A_MIN_OCCASIONS = 5`, ruled in ledger note 03c8f3b0), needs proposals raised. The live generator, by its own design (FILTERED-2 plus rule E: *"the whole history deviates ... but the last 1008 labelled bars, the labeller's own depth, do not"*), raises none on a well-calibrated bounded labeller. If the bounded labeller is doing its job, the class may stay BELOW_FLOOR indefinitely. That could be clause (a), a contradiction between two owners, or it could be the truth that nothing needs proposing. The routing did not settle which, so it is not a defect claim yet. CL-733 (the frozen price file) and CL-825 (AWAITING_HORIZON) are adjacent rows and neither is this.

## 3. Station 3: rank

- **Constraint or money path:** no. The regime proposal is a shadow alarm. It proposes and never acts (addendum 1046's LEFTOVERS: *"the alarm proposes and never acts"*). Re-registering the gate changes a check, not the generator, so it frees no S1-7 occasion.
- **Frees:** the gate's accepted-reds entry (CL-444's STALE naming) and an honest committed record.
- **Detection.** A real under-fire regression inside the four accepted check names is invisible: the entry matches by check name, and those checks are RED structurally. Nothing in the nightly runs this gate (no `mc_f59` in `scripts/nightly*.py`, `run_full_assurance.py` or `governance/promotion.py`). F65's gate pins only the over-size side. By the a-priori rule (*"2 = ... undetectable by the health estate"*) this reads **tier 2**, not 3.
- **Recommendation for the fold map, not made here:** re-tier F130 from 3 to 2. That is engineering, as prior re-tiers in `tools/fold_clusters.py` record.

## 4. Route (R4), Differential, Gap, Classification, Pre-mortem

**Route.** Claim: *"on live code it reads RED on four checks and its proof no longer matches the code it gates"* (open-items.md:1112). Step 1, the cached record: `artifacts/mc_f59_regime_proposals.json` GREEN, which is FILTERED-1 and pre-F87. Step 2, the gate's docstring: *"MEASURED 2026-10-09: size 7.0%, power 63% / 99% / 100%"*. Step 3, provenance and scope: `regime_estimator.LABELLER_VERSION = "FILTERED-2"`, and FILTERED-1 is *"kept ... for reproduction only"*. Step 5, the store, as §1. **Answered at step 5. The claim SURVIVES, restated.**

**Differential.**
- (i) Registration drift: the gate's worlds and thresholds are stale against FILTERED-2 and rule E.
- (ii) Design regression: the live occasion is wrongly sized and the gate is right to be RED.
- (iii) Plant-precondition drift: some plants no longer construct their fault.

What separates them:
- F65's pre-registered run reads A0 at 1.5 / 5.0 / 4.0% on the data-like classes, inside alpha (R-F65 §3.2-3.3). That argues against (ii) on worlds like the estate's.
- On the gate's MARKOV world the true inflation is over-stated (R-F65 §3.1: *"MARKOV true 8.7 vs Markov 19.8"*), so 0.0% there is conservatism, which is consistent with (i).
- The hindsight drift sweep is consistent with (iii) for that plant.
- Verdict: (i) and (iii) both hold. (ii) is not supported on data-like worlds, and on the MARKOV world it is limited to under-size.

**Gap (R3).** Missing: a standing check of the regime-proposal occasion's **under-fire** side on the labeller and occasion versions the live code runs, and a gate record that names which versions it was measured on. What happens today without it: the gate is accepted RED by check name. A real under-fire regression inside those names, or a further code change (as F87 was), passes unseen. The only size gate, F65's, bounds the over-size side.

**Classification.** A §46.3 change to a check: its worlds, floors and record. **STOP, park for the sitting.** That is drill step 6 and the row's own YES. It is not money, a venue order, the universe or Sharia.

**Pre-mortem.** Assume the re-registration failed in a month. Likely reasons:
- (a) It re-measured on the same MARKOV world, set the floor to 0.0, and the gate then could not see a dead statistic.
- (b) It re-registered on FILTERED-2 but not on the occasion version, so the next occasion change (another rule E) re-staled it silently.
- (c) It moved F59's world and broke F65's MARKOV cell unseen.
- (d) It chose new plant worlds by trying drifts until RED: a forking path (uncounted trials).

## 5. Research, graded (shapes only; see the limits)

| Grade | Source | Depth | What it says | Use |
|---|---|---|---|---|
| B | Karimalis, Alexander & Cerezetti, "Testing the test", Bank Underground (Bank of England staff blog), 2016-01-15. Self-published, not peer-reviewed; sells nothing | full text | *"the test will struggle to reject a risk model producing zero breaches even if the test has been designed to do so"*; Kupiec is *"less likely to fail a VaR model which over-estimates volatility"* | An undersized coverage test is a known property, not a recorded defect. It shapes the floor question: a floor exists to catch a DEAD statistic, not to demand nominal size |
| C | Rainsberger, "How Not To Write Golden Master Tests", 2016. Sells testing training | full text | separating generation from the run means *"there's no risk of accidentally generating a new, possibly wrong, golden master"* | supports §46.3's rule: re-baseline in a separate act from any build |
| C, the other way | Sampson, "Turnt", Cornell blog, 2022. Open source, sells nothing | full text | *"Manual change review is a small price to pay for the better test coverage that stems from convenience."* | re-approval with review is routine. Argues against treating every re-baseline as heavy governance |
| NOT USED | SR 26-2 (supersedes SR 11-7, 2026-04-17); Escanciano & Olmo 2010 (JBES); Kaszyński et al. 2020; Olmo & Pouliot WP; ExactVaRTest README; Lis 2026 (arXiv) | abstract or second-hand only | finite-sample Kupiec size departs from nominal; the estimation scheme changes the null | read at abstract depth or through search summaries, so NOT USED per the full-text rule. A future step 2 owes a full-text read of SR 26-2's attachment and Escanciano & Olmo |

**No source states a minimum firing rate (a lower size bound) as a recognised requirement, and none rejects one.** The gate's 0.01 floor is a priori (its docstring: pooled ±4 SE *"widened to the round figures"*), and its stated purpose is to catch a genuine size failure. Whether a slow drift a 1,008-bar window absorbs should still count as power is grade **E**: worth pre-registering.

## 6. Reconciliation (code, vault and ledger, research)

- **Code runs** FILTERED-2 plus rule E. **The vault and ledger ruled** that the gate stays RED by name until this row re-registers it (1046, 1058). **The gate's record describes** FILTERED-1 before rule E. The disagreement is a stale document (the record) plus an **unbuilt intent** (1046 (iv): *"re-registering F59's gate on the bounded labeller is logged as its own row"*).
- The power alternative is labeller-dependent. A bounded window adapts to slow drift, so realised coverage stays near the declared share (twin mean share 0.304-0.306). The power leg's alternative (slow drift is a fault) is a FILTERED-1 assumption. On FILTERED-2 slow drift is partly absorbed by design. The research does not settle whether that is a lost alarm or a removed need, so it is grade E.

## 7. Step 1: each option for ruling CL-516 broken alone (informs only)

| Option | What it does | Breaks found on the stores or the measurement |
|---|---|---|
| O0 status quo | keep the accepted RED | the under-fire side has no check (§3); the record stays FILTERED-1 GREEN; a third code change would re-stale it unseen (this happened at F87) |
| O1 pin the gate to FILTERED-1 | run the gate on the retired labeller | **measured RED there too** (bound-removed 0/2, hindsight 1/2, §1); gates code no caller runs, which is R3's "the check, not the gap" |
| O2 re-measure on the same MARKOV world | refit band, raw threshold and power record on FILTERED-2 | twin size 0.0% on both seeds, so the floor must drop to 0 and could no longer see a dead statistic (pre-mortem a); uncorrected raw 42.5-47% < its 0.50 bar; the MARKOV world is the one class the estate's series do NOT resemble (R-F65 §3.3: every series above MARKOV's p90 memory) |
| O3 re-register size and power on F65's data-like worlds | AR0.97, AR0.985, FD0.35, where A0 reads 1.5 / 5.0 / 4.0% | duplicates F65's J1 (pre-adoption: *"an existing module it duplicates"*); AR0.97's 1.5% is 3 of 200, about 0.6 SE above a 0.01 floor, so it would flap (*"small N per cell"*) |
| O4 split | F59 keeps its design plants (bound, horizon, silence, untestable, hindsight on a world that meets its precondition) and records `LABELLER_VERSION` plus the occasion version, refusing when they differ; size/power under-fire becomes a pooled floor on F65's data-like cells | two checks change under one ruling (F59 and F65), which must name both; the hindsight world must be chosen by a pre-registered rule, not by sweeping until RED (pre-mortem d); this note's drift sweep is development, not a decision |

**Agreement:** the code, the ledger and the measurement agree that the gate's record describes neither labeller the estate has run since F87. They agree that the four accepted checks are RED on live code. They DISAGREE on what the power leg's slow drift means on a bounded labeller: the ledger records it as lost power, and the measurement shows a window that absorbs it by design. The research does not settle which (grade E).

## 8. Leftovers, for the assistant

- **Ruling CL-516 is still open.** Its four steps (break each option, research at each break, refine with a recommendation, pre-registered simulation) are owed before any provisional build, by FIX_DRILL step 6's park.
- **Owed by the four steps:**
  - a full-text read of SR 26-2's attachment and Escanciano & Olmo (2010);
  - a measured alternative the bounded labeller cannot absorb (a step change inside the last 1,008 bars) to replace slow-drift power;
  - O4's world-choice rule, pre-registered.
- **Station 3:** recommend re-tiering F130 from 3 to 2 (undetectable).
- **O-1:** a candidate for routing (§2). Not logged; it needs a ruling-owner read of whether a correctly quiet regime class may hold S1-7 BELOW_FLOOR.
- **The row's Evidence cell** is owed the dated RESTATED note (§1 (a), (b)) at the fold. The vault is not written in this research act.

## 9. Step 2: research at each break (full text only)

Sources read in full for this step:
- **Basel Committee on Banking Supervision (1996)**, *Supervisory framework for the use of "backtesting" in conjunction with the internal models approach to market risk capital requirements*. 15 pages, bis.org PDF, text extracted with pypdf in this session. Grade **A**: a primary regulator standard, adopted across the Basel jurisdictions (that is what "replicated" means for a standard). It is not a peer-reviewed paper.
- The three section-5 sources already read in full: Bank Underground (B), Rainsberger (C), Sampson (C).

**SR 11-7 / SR 26-2: NOT USED.** Both SR 11-7 attachment URLs (federalreserve.gov `sr1107a1.pdf`, occ.gov `bulletin-2011-12a.pdf`) returned 404 this session. SR 26-2 was read only at summary depth. Nothing below rests on either.

| Break (section 7) | What the full-text research says | Grade | What it changes |
|---|---|---|---|
| O0: the under-fire side unwatched; re-staled silently at F87 | No full-text source covers leaving a stale validation in place. Rainsberger: *"there's no risk of accidentally generating a new, possibly wrong, golden master"* only when generation is separate from the run. That supports a re-registration taken as its own act; it does not support keeping a stale one | C | none beyond §46.3's own route. The silent re-staling is our own measurement (D, section 1) |
| O1: pinning to FILTERED-1 gates code no caller runs | Basel p.5 (Introduction): the framework is *"a methodology for testing the accuracy of the models used by banks"*, so validation is of the model in use. The R3 rule (*"Build what the gap needs, not the narrowest thing that turns a check green"*) is the governing text | A (scope) and ruled | confirms O1 is dropped |
| O2: the size floor must go to 0, and then cannot see a dead statistic | Basel p.8, (c): *"there is no threshold number of exceptions that yields both a low probability of erroneously rejecting an accurate model and a low probability of erroneously accepting all of the relevant inaccurate models. It is for this reason that the Committee has rejected an approach that contains only a single threshold."* Basel p.7 reports type 2 error against NAMED inaccurate models (97%, 96%, 95% coverage) and argues the alternatives' economic size: *"the 97th percentile corresponds to 1.88 standard deviations, while the 99th percentile corresponds to 2.33 standard deviations, an increase of nearly 25%"*. Bank Underground: *"the test will struggle to reject a risk model producing zero breaches"* | A; B (Bank Underground staff, sells nothing, not peer-reviewed) | **shapes step 3.** A dead statistic is a type-2 property. Read it as power against a NAMED, economically sized alternative, not as a floor on size. A size floor is a proxy for power, and on a conservative test it is the wrong one |
| O2/O4: what power to require | Basel p.6: *"tests of this type are limited in their power to distinguish an accurate model from an inaccurate model ... it is not possible to calibrate the test so that it correctly signals all the problematic models without giving false signals of trouble at many others"*. And the primary assumption *"that each day's test (exception/no exception) is independent"*, which our hits are not (rho 0.89-0.93), is why the Markov correction exists | A | power is RECORDED at every named alternative and GATED only at one stated in advance. Basel gives no figure to copy |
| O3: small N per cell (AR0.97 at 1.5% = 3 of 200) | Basel p.7 sets its zones from exact binomial cumulative probabilities (*"the yellow zone begins at the point such that the probability of obtaining that number or fewer exceptions equals or exceeds 95%"*). Our arithmetic: SE at 1.5% and n 200 is 0.86 points, so a 0.01 floor sits 0.6 SE below | A (method) and D | confirms O3's break. Any rate bound the gate keeps is read at its exact binomial tail, not as a bare point |
| O4: two checks under one ruling; world chosen by sweeping | Rainsberger as above. Addendum 411's pre-adoption list names *"uncounted trials"*. The section 1 drift sweep is DEVELOPMENT and is counted as such | C; ruled | step 3 keeps F65's gate untouched, and step 4 chooses worlds by a rule pre-registered before the deciding seeds |

**Development measurements for step 3.** Seeds 8800000+, 100 worlds a cell, the live labeller (FILTERED-2 plus rule E), the gate's own world with the volatility LEVEL multiplied by k over the last L bars. These are never pooled with a decision.

| L | k = 0.5 | 1.0 | 1.25 | 1.5 | 2.0 | 3.0 | 4.0 |
|---|---|---|---|---|---|---|---|
| 250, whole-history `coverage_test` / probe RAISE | 1% / 0 | 0% / 0 | 3% / 1 | 4% / 2 | 10% / 8 | – | – |
| 500 | 19% / 6 (DECLINE 12) | 0% / 0 | 4% / 3 | 20% / 16 | 46% / 43 | 73% / 71 | 80% / 79 |
| 750 | – | – | – | – | – | 88% / 88 | 89% / 89 |

What the development runs show:
- **The live occasion is a weak detector of a level change.** At R-EST-3's economic separation floor (1.5) it fires on 16-20% of worlds with a 500-bar step. It reaches about 90% only at a 3x step held 750 bars.
- Past the labeller's depth (1,008 bars) the threshold has re-learned the level, so no occasion is the design.
- This is a property of the statistic A0, kept by R-CL203-1. It is not this gate's to change. It is recorded as the finding, and the gate must state it rather than demand a power the statistic does not have.

## 10. Step 1, for the option step 3 adds: O5 broken alone on the stores

**O5, the refined option (F59's gate alone; F65's gate untouched).**
- (a) **Registration pin.** The gate declares the versions it was registered on and reads RED `STALE REGISTRATION`, naming the field, when the live code differs:
  - `LABELLER_VERSION`, `THRESHOLD_DEPTH_BARS`, `EVIDENCE_DEPTH`;
  - `MEDIAN_FLOOR`, `COVERAGE_ALPHA`, the live `vol_quantile`;
  - the probe's status vocabulary.
- (b) **Size, upper side only, as a gate.** The corrected rate on the healthy Markov twin must stay at or below 0.10. The 0.01 floor is RECORDED, not gated: Basel's type-2 reading in section 9.
- (c) **Not-dead, as power at a named alternative.** A volatility-level step held over the last L bars. Gated at one strong alternative fixed in step 4. Power at the estate's measured range, R-EST-3's 1.5 and the slow drifts, is RECORDED.
- (d) **A `dead-statistic` plant** (the occasion never significant) that must turn (c) RED.
- (e) The `uncorrected` plant reads correction load-bearing as raw far above the band and corrected inside it, at bounds fixed in step 4.
- (f) The `hindsight` plant's world is chosen by a rule pre-registered in step 4 so that its precondition (a RAISE) holds.
- (g) The committed record is rewritten by a FILTERED-2 run, and the accepted-reds entry is removed when the gate is GREEN.
- `world()` keeps its signature and defaults, so F65's `closes("MARKOV")` and its restated `SIZE_BAND` are unmoved.

**Breaks, measured.**

| Part | Break | Measured on |
|---|---|---|
| (a) | A behaviour change that moves no pinned constant passes unseen | `git log` of `regime_proposals.py` and `regime_estimator.py`, all 8 commits since F59. **2 behaviour changes, both caught by the pin**: 48fe2413 (F60 adds `LABELLER_VERSION = "FILTERED-2"` and `THRESHOLD_DEPTH_BARS = 1008`) and 7c543daa (F87 adds `STALE_EVIDENCE` and `EVIDENCE_DEPTH`). **0 of the 6 others trip it** (ac05e54f, 03d84815, 36fc351c, 7078e727, 84c4265d, afb6ac14). A body-only change to `coverage_test` would be missed: 0 in history, a stated LIMIT |
| (a) | The pin fires only when the gate is run | `release_gates.select`: *"any changed .py a gate's closure holds selects it"*, so a change to either module selects this gate at its own close, which is the act the pin must stop. Nothing runs it nightly (section 3) |
| (b) | Without a floor, a test that never fires passes size | covered by (c) and (d), which need the statistic to fire on a strong alternative |
| (c) | The strong alternative is unlike anything the estate sees | **measured on the live cache** (`load_series`, fetched_on 2026-12-02, read-only), the 10 regime instruments: the volatility ratio of the last L bars to the L before is 0.73-1.01 at L 500 and 0.75-1.45 at L 750. At these sizes the occasion fires on 0-20% of worlds (section 9 development). So a GREEN at 3x proves the statistic is alive, NOT that it is useful on the estate. That is stated, and the usefulness figure is RECORDED and handed to O-1 |
| (c) | A threshold set after seeing 88-89% development power is fitted to the data | development seeds stay apart. The threshold and the alternative are fixed in the step-4 pre-registration and judged on fresh deciding seeds. Disclosed: the development figure was seen first |
| (e) | Lowering the raw bar from 0.50 is changing the check until it passes | the §46.3 route this row's ruling owns. Disclosed: FILTERED-2's raw 42.5-47% was seen first, and the bar is stated against the band (a multiple of its 0.10 top), not against the reading |
| (f) | Choosing the drift by sweeping until RED is an uncounted trial | section 1's sweep (9 drifts x 6 seeds) is counted as development. The rule is fixed in step 4 and checked on the deciding seeds |

**What this adds to O-1.** On real level changes the occasion is nearly blind, and past 1,008 bars the threshold has re-learned the level. The regime class's zero raises since 2026-10-09 are what a low-power statistic on a self-recalibrating labeller produces. They are not evidence that nothing changed. The question stays the Rule A owner's, and it now carries this figure.

## 11. Step 3: refine and recommend

**RECOMMENDATION: O5**, built PROVISIONAL under Hussain's rule of 2026-12-02 (research-only hands are built provisionally, relayed by amos-assistant). It goes to him for confirm as **R-CL516-1**.

**Why O5.**
- **O0** leaves the under-fire side unwatched, and it already re-staled silently once (F87).
- **O1** is RED even on the retired labeller, and gates code no caller runs.
- **O2** must floor size at 0 on the one world class the estate does not resemble.
- **O3** duplicates F65's J1 and flaps at 3 of 200.
- **O4** changes two checks under one ruling.

O5 changes one check, keeps F65 unmoved, and answers each pre-mortem item:
- (a) the floor is replaced by a named-alternative power gate and a dead-statistic plant, as Basel reads type 2;
- (b) the registration pin stops the next silent re-stale at the change's own close, measured 2 of 2 on history;
- (c) `world()` is unmoved, so F65 does not move;
- (d) worlds and thresholds are fixed in a step-4 pre-registration before the deciding seeds.

**What O5 does that the check does not require (R3).** The registration pin. No current check asks the gate to know which code it was measured on, and its absence is how this row arose twice.

**Criterion forms, fixed here before any deciding run (per seed, never pooled across seeds, matching the gate's existing per-seed form):**
1. **size**: the corrected rate on the healthy twin is at most `SIZE_BAND[1]` (0.10), per seed. The floor is recorded.
2. **power**: the corrected rate at the gated strong alternative is at least a bound fixed in step 4, per seed. Monotone non-decreasing across the recorded step sizes at that L, per seed.
3. **uncorrected plant**: raw at least a multiple of `SIZE_BAND[1]` fixed in step 4, and corrected at most `SIZE_BAND[1]`, per seed.
4. **hindsight plant**: its world meets its precondition (a RAISE) by the step-4 rule on each seed, then reads RED as before.
5. **dead-statistic plant**: with `coverage_test`'s `significant` forced False, criterion 2 reads RED on every seed.
6. **pin**: the live values equal the registered ones; a planted mismatch reads `STALE REGISTRATION` RED.
7. Every other plant and the two-run determinism check are as before.

**Breaks carried, as LIMITS in the gate's docstring:**
- a body-only change to the statistic escapes the pin;
- GREEN at the strong alternative says alive, not useful on the estate (section 10);
- the raw bar and the hindsight drift were set after FILTERED-2 readings were seen (disclosed).

**Not in this act:**
- F65's gate;
- the occasion statistic A0 (R-CL203-1);
- Rule A and S1-7 (O-1, the owner's question);
- re-tiering F130, which is recommended to the assistant.

## 12. Step 4: pre-registration (committed before the gate script exists and before any deciding run)

**Gate.** `scripts/mc_cl516_registration.py`. It is committed alone, after this section and before any scored run. It imports F59's `world()` unchanged and adds a level-step world beside it. It measures O5's criteria as section 11 fixed their forms. It writes nothing except an artifact under `artifacts/mc_cl516_registration/`.

**Seeds.**
- Development seeds already spent: 7, 11, 13, 17, 19, 23 (section 1), 8800000+ (section 9). None is reused below.
- **Deciding rate seeds: 5160001, 5160002, 5160003**, 200 worlds a cell, the world seed `seed * 100000 + i` as F59's `_rates` does.
- **Deciding plant seeds: 5160101..5160120** (20).
- One fresh seed, the run day's ordinal, is RECORDED and never decides.

**Labeller.** The live labeller only (FILTERED-2 plus rule E at the measured head). The run records `LABELLER_VERSION` and refuses if it is not `FILTERED-2`.

**Criteria, per deciding rate seed. All must hold on all three seeds.**
- **C1 size**: the corrected occasion rate on the healthy twin (drift 0) is at most 0.10 (`SIZE_BAND[1]`). Basis: F59's ruled band top, kept. The 0.01 floor is recorded and not judged.
- **C2 power**:
  - the corrected rate at the gated alternative (volatility level x3.0 over the last 750 bars) is at least **0.75**, and it is non-decreasing across k = 1.5, 2.0, 3.0 at L = 750.
  - Basis, chosen a priori: 0.75 means the alarm fires on three healthy-to-broken transitions in four at a change twice R-EST-3's 1.5 separation floor. Disclosed: 88-89% was seen in development at 100 worlds. The bound sits about 5 SE (200 worlds) below that, so the decision tests "alive", not a fitted figure.
  - RECORDED, never judged: k = 0.75, 1.25 and 1.5 at L = 500 and 750 (the estate's measured range is 0.73-1.45), and F59's three slow drifts.
- **C3 uncorrected**: on the healthy twin, raw (uncorrected Kupiec) is at least **0.25** and corrected is at most 0.10. Basis, a priori: 0.25 is five times alpha (0.05), a statistic firing at five times its size is no alarm, and the bound is stated against alpha, not against the 42.5-47% seen.

**Criteria, on the 20 deciding plant seeds.**
- **C4 hindsight precondition rule.** The plant's drift is the smallest |d| in the grid -0.0001, -0.0002, ..., -0.0006 at which `probe_vol_quantile` RAISEs on all six development seeds (computed inside the gate from those seeds; section 1 predicts -0.0003). On each plant seed the plant takes the first of ten worlds (`seed * 10 + j`, j = 0..9) that RAISEs at that drift. Judged: a raising world is found on 20 of 20, and the plant reads RED (the seam returns INCONCLUSIVE and the hindsight read is scorable) on 20 of 20.
- **C5 dead statistic.** With `coverage_test`'s `significant` forced False, C2 reads RED on every deciding rate seed.
- **C6 pin.** The registered dict (`LABELLER_VERSION`, `THRESHOLD_DEPTH_BARS`, `EVIDENCE_DEPTH`, `MEDIAN_FLOOR`, `COVERAGE_ALPHA`, live `vol_quantile`, and the probe status vocabulary RAISE / DECLINE / NO_OCCASION / UNTESTABLE / STALE_EVIDENCE) equals the live one. Each single-field planted mismatch, one per field, reads STALE REGISTRATION RED.

**R24.** RED plants: C5 dead statistic, C6 mismatches, the hindsight plant on its fitted window, and the over-size plant (the uncorrected statistic scored against C1, which must read above 0.10). GREEN: the healthy twin meeting C1 and C3 on the same worlds.

**Decision rule.**
- All of C1-C6 hold: O5 is adopted as registered, and section 11's build carries exactly these numbers into `scripts/mc_f59_regime_proposals.py`.
- Any criterion fails: O5 is NOT adopted as registered. The failure is reported, the gate is not re-tuned on these seeds, and the accepted-reds entry stays.
- Nothing in this section is amended after the gate script is committed. An amendment before that is struck in place with its reason.

## 13. Step 4 results: the deciding run against the pre-registration (6d8e8000)

The gate `scripts/mc_cl516_registration.py` was committed alone at b7b7da8b, after the pre-registration 6d8e8000 and before any scored run, and was not edited after it. Run once at b7b7da8b on the live labeller (FILTERED-2 plus rule E). Record: `artifacts/mc_cl516_registration/run_2026-12-02.json`. **Verdict GREEN: C1-C6 all hold.**

| Deciding seed | twin raw / corrected | C1 size at most 0.10 | C2 power at L 750, k 1.5 / 2.0 / 3.0 (bound 0.75 at 3.0) | C3 raw at least 0.25 | C5 dead RED | over-size RED |
|---|---|---|---|---|---|---|
| 5160001 | 44.0% / 0.0% | yes | 31.0 / 63.0 / **90.5%** | yes | yes | yes |
| 5160002 | 46.5% / 0.5% | yes | 28.0 / 63.5 / **88.0%** | yes | yes | yes |
| 5160003 | 43.0% / 0.0% | yes | 29.5 / 68.0 / **91.0%** | yes | yes | yes |

Plants and pin:
- **C4.** The rule chose drift **-0.0003**, as section 1 predicted. A raising world was found on 20 of 20 plant seeds, and the hindsight plant read RED on 20 of 20.
- **C6.** No live mismatch. Each single-field planted mismatch, 7 of 7, read STALE REGISTRATION.

RECORDED, not judged:
- Size floor: the twin's corrected rate is 0.0-0.5%, so the retired 0.01 floor would fail, as section 7 said.
- Power at the estate's measured level ratios: k 0.75 at 2.0-4.5% (L 500) and 8.5-11% (L 750); k 1.25 at 2.5-5% and 5.5-6.5%; k 1.5 at L 500 at 13.5-16.5%.
- Fresh seed 39952: twin 0.0%, power 28.5 / 67.5 / 90.5%.

**Reading by the decision rule: O5 is adopted as registered, PROVISIONAL as R-CL516-1.** Section 11's build carries these numbers into F59's gate, the build target named in section 0:
- the size top 0.10, with the floor recorded;
- power at a level x3.0 over the last 750 bars at least 0.75, monotone across k 1.5 / 2.0 / 3.0;
- raw at least 0.25;
- hindsight drift -0.0003 with ten tries a seed;
- the registration pin.

**Finding carried to O-1 (this run).** At the level changes the estate actually shows, the live occasion fires on 2-17% of worlds. On the k 0.75 cells that is roughly its size. The regime class's silence since 2026-10-09 is what this statistic produces on real changes.

**One deviation from O5 (g), stated before the build.** The accepted-reds entry for F59's gate is LEFT in place in the provisional build. `tests/test_cl474_accepted_reds.py` pins it by name (its `GF59` fixtures), and removing a ruling's accepted RED is the ruling's own act. It leaves on Hussain's confirm of R-CL516-1, with those fixtures moved in the same act. A GREEN gate is not affected by an entry that only excuses RED clauses.

**Agreement (step 4):** the deciding run agrees with the development figures (power 88-91% against 88-89%, hindsight -0.0003). It disagrees with nothing pre-registered.

### Break test F130-F59-GATE-REGISTRATION#1
- attack the check's own claim :: `scripts/measure_f130_gate_labeller.py` (the gate's own run() under both labellers: RED on FILTERED-1 too, so no code that ever ran reproduced its record, section 1)
- include files I did not write :: `scripts/mc_f65_occasion_size.py` (imports world() and restates SIZE_BAND; both unmoved by 4abfcd5d, tests/test_f65_occasion_size.py 9 of 9 after)
- vary the world size :: NOT PERFORMED, WORLDS_PER_CELL stays 200 as registered; the deciding run varied seeds (3 rate, 20 plant, 1 fresh) and not the cell size
- try the obvious fix and show it is wrong :: b4eaf623 (O1, pinning to FILTERED-1, measured RED; O2, flooring size at 0, cannot see a dead statistic, section 7)
- find the dated entry; never a draft, never chat :: MILESTONE_LEDGER.md:94844 (addendum 1046, R-CL203-1, deferring this re-registration to CL-516)

## 14. Ratified moves landed (2026-12-03), after the four steps

*(Heading added 2026-12-03 by session A4 above its own dated note of the same day, which was first appended inside section 13. There it named the F59 gate's path in the results section, and ask_readiness's G1 read that path as a second gate under test. The note's text is unchanged.)*

*Dated note, 2026-12-03 (session A4, worktree wt-A4): the deviation from O5 (g) above is closed.* R-CL516-1 and O-1 were RATIFIED by Hussain in ledger addendum 1542 item 8: *"the 20 that have gon through th four stp methods are all ratified"*. Item 8 reads: *"F59's gate re-registered as O5, as built (4abfcd5d); the accepted-reds entry, `_f59_print` and test_cl474's GF59 fixtures move with it. O-1 in the same note: option (a), Rule A kept as ruled, with the measured power figure recorded."* The provisional build left the entry in place (section 12, "One deviation"). This act moves all three.
- `adaptive_apex/governance/accepted_reds.py`: the `scripts/mc_f59_regime_proposals.py` entry (R-CL203-2, addendum 1058) leaves `ACCEPTED`. Its reader `_f59_print` leaves `READERS` and the module, because the entry was its only caller. The reader no longer parsed the gate's print either: since 4abfcd5d the twin line reads `green twin at most the size band top on` and the discrimination line reads `size X% at most 0.1; power at a level step ...`, so a RED F59 run would have read UNREADABLE under the old entry.
- `tests/test_cl474_accepted_reds.py`: the fixture `F59_RED_AT_HEAD`, the helper `_f59` and six reader tests leave with the reader they tested. The entry-list pin drops GF59, so the list holds fifteen entries. A RED plant (`test_plant_f59_gate_has_left_the_list_on_r_cl516_1_and_a_red_run_now_fails`) failed on 49bb0279 and passes after. A GREEN twin (`test_twin_f59_gate_is_green_on_its_registration_so_the_entry_excused_nothing`) passes before and after. Collected and passed went from 41 and 41 to 37 and 37.
- The gate run at 49bb0279 is saved verbatim in `research/cl516/mc_f59_at_49bb0279.txt`.
- O-1 (a): Rule A is kept as ruled and nothing is built. The measured power figure recorded is section 12's finding carried to O-1: at the level changes the estate shows, the live occasion fires on 2-17% of worlds.
