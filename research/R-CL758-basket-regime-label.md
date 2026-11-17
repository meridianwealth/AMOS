# R-CL758 — which regime label describes a multi-name hold trial (F06-TRIAL-REGISTRY-BLANK-SLOTS, CL-758)

Session A8, worktree wt-A8, 2026-11-17. RESEARCH TO STATION 3: nothing is built and no claim is held. The
recommendation is self-resolved (engineering, below) and goes to amos-assistant as a PROVISIONAL with its
break test (addendum 718), not as a ruling ask.

## Route (R4)

The claim: **a basket nomination (`HOLD-BASKET-…`) and a `BUCKET-SCREEN-…` look are registered with no F06
`regime_label`.** The file and the quote: `adaptive_apex/research/premium_stage.py`, `_judge_nominated`:
`regime_label=(None if len(members) > 1 else self._held_label.get(sym))`; `sweep_end` registers
`BUCKET-SCREEN-` with no `regime_label=`. CL-738 declared this as its limit (ledger addendum 1273).

1. Our own data: the live bucket record holds 2 rows (`bg_bucket_verdicts.jsonl`, 2026-10-29: ebkt-001
   crypto, 71 members, 674 dev bars; equity, 70 members, 648), both UNMEASURED below the verdict's domain
   (750, CL-744). No basket has ever been judged. Both bucket screens are unlabelled in the pool.
2. The docstring: `trial_registry`'s F06 section defines the label as one instrument's FILTERED
   composition of the window the trial's statistic reads. It is silent on multi-name windows.
3. Provenance and scope: F06 was scoped to single-instrument trials; the bucket route came later (F15).
4. Consumers: `scripts/mc_f06_trial_slots.py` (`label_verdict`, every registration since CL-738),
   `health/stage_probers.py` (truthiness count), `reporting/scorecard_writer.py` (prints it),
   `trial_registry.regimes_examined` (the "looks per regime" count). **No decision path reads it.**
5, 6. The store as above; the ledger: CL-612 (a), one bookkeeping for every judged row.
Answered at step 2: an unbuilt intent. F06's form has no multi-name case.

**Related, not this row:** the 178 `CSMOM-…` registrations (a cross-sectional multi-name family) are
unlabelled too, but all are dated 2026-09, before F06 (2026-10-09), and come from a one-shot script
(`scripts/spawn_cs_momentum.py`) that no standing loop runs. F06 left history blank by design. If that
family is ever re-run, the form chosen here is the one it should use.

## Differential

(a) **No writer join exists for a multi-member window** (a writer gap): supported (step 1 and the quote).
(b) **No honest single label exists for such a window** (a definition gap): partly supported. The
measurement below shows that the members do NOT share one regime (on the mean date only 70-83% of members
are in the modal state, at worst 34%), and that the obvious one-label constructions misdescribe it in
measurably different ways. So the gap is a writer join PLUS a form for it, and (b) decides which form.

## Gap

Missing: a canonical regime label for a trial whose statistic reads several instruments' returns over
common dates, and the stage's join of it. Today: such trials are registered blank, and F06's gate would read
them RED if its world produced one (it does not: no bucket there reaches `MIN_BUCKET_MEMBERS`).

## Classification

Not in the delegation interval: no money, order, universe or compliance path; no §51/§46.3 amendment; no
append-only rewrite; no external send; **no number in a decision path** (route step 4). It extends F06's
label VOCABULARY, which F06 set on data (its R1 note), not by ruling. So it is an engineering decision,
self-resolved and PROVISIONAL, sent with its break test.

## Pre-mortem

Assume the build failed in a month. Why?
1. A reader parses the multi-name label as a window of N bars and applies `MIN_SLICE_ROWS` to member-bars,
   counting a regime "examined" on one date across 30 members. Guard: the form names its members, and
   today's parser REFUSES it, so an un-updated reader raises rather than misreads; `regimes_examined` is
   given the per-member mean explicitly.
2. The stage holds every member's labels until `sweep_end` and its memory grows. Measured scale: about 70
   members × about 2,000 dates of short tuples, under 2 MB. Bounded.
3. The labeller's warm-up leaves a member's early window bars unlabelled, and the join refuses the window.
   Guard: members are already filtered to labelled dates at `observe` (`d in labels`), and the common dates
   are their intersection, so every member is labelled on every common date by construction.

## Measured

`scripts/measure_cl758_basket_labels.py`, read-only on the live tree's caches and pool, 2026-11-17. A proxy
basket per asset class: every instrument with a hold screen on 2026-10-29, holding at least `--min-bars` of
its own history (the bucket record names no members; this is a proxy, stated). Development window, F06's
own split (`boundary_for_dated`).

| min-bars | class | members | common dates | INDEX loses to warm-up | dev bars | INDEX shares (LVR / VA / VD) | MODE shares | POOLED shares | INDEX=MODE by date | mean share in MODE (min) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1200 | crypto | 172 | 936 | 272 | 498 | .743 / .016 / .241 | .861 / .004 / .135 | .710 / .105 / .186 | .882 | .783 (.424) |
| 1200 | equity | 397 | 745 | 272 | 354 | .551 / .203 / .246 | .912 / .031 / .056 | .633 / .185 / .181 | .630 | .719 (.340) |
| 2000 | crypto | 139 | 1727 | 272 | 1091 | .705 / .094 / .201 | .870 / .040 / .090 | .776 / .109 / .114 | .829 | .830 (.367) |
| 2000 | equity | 373 | 1293 | 272 | 765 | .780 / .084 / .136 | .817 / .065 / .118 | .684 / .148 / .168 | .940 | .696 (.340) |

What it shows, derived from data:
- **INDEX** (the causal labeller on the basket's own equal-weight index) loses **272 bars** of the common
  window to the labeller's own warm-up (`min_history` 252 plus its feature lags). A live-sized bucket screen
  reads its development window FROM the first common date, so INDEX cannot label the window the trial
  actually reads; `join_regime_label` would refuse it. Fixing that means shortening the labeller's warm-up
  for baskets, a second estimator under the same `FILTERED-<n>` name, which F60 (CL-171) forbids.
- **MODE** (per date, the state most members are in) **erases the minority regimes**: equity VOLATILE_ADVANCE
  3.1% against POOLED 18.5%, VOLATILE_DRAWDOWN 5.6% against 18.1%. It is F06's own DOMINANT semantics
  applied per date, the uncounted-looks error F06's D1 measured.
- **POOLED** (every member's own state on every window date, counted together) keeps every slice the
  statistic read, needs no warm-up beyond the members' own, and every number in it is a member's own causal
  label.
- The members disagree substantially: on the mean date only 70-83% sit in the modal state, at worst 34%.
  No one label is the regime of the basket on every date.

## Graded sources

| Grade | Source | Read | What it decides here |
|---|---|---|---|
| A | Ang & Bekaert (2002), "International Asset Allocation With Regime Shifts", *Review of Financial Studies* 15(4), 1137-1187 | abstract and working-paper summary only, not the full text (stated) | Regimes CAN be common across markets: one persistent high-volatility, high-correlation "bear" state. Supports a JOINT label, but in their NORMAL regime correlations are low, which is our measured disagreement |
| A | Guidolin & Timmermann (2008), *Review of Financial Studies* 21(2), 889-935 | abstract only (paywalled, stated) | Joint bull and bear regimes across five regional markets: a joint label is a recognised object for a portfolio |
| B | "Dynamic Asset Allocation with Asset-Specific Regime Forecasts" (2024), arXiv 2406.09578: unreviewed preprint; authors and any commercial interest NOT checked this session (stated). **Argues the other way** | abstract only | Regimes are identified per asset because one index's regime misrepresents the others: supports labels from the MEMBERS (MODE or POOLED), not from the index |
| A | Bailey & López de Prado (2014); Harvey & Liu (2015), carried from `research/R-F06-trial-registry-slots.md` (quotes read there, not re-read) | via R-F06 | The label exists to count looks; a construction that drops slices undercounts them |
| E | Pre-register: F06's D1 world extended to baskets (K member series with partly common regimes) — the family-wise error of "edge in regime R" claims under POOLED, MODE and INDEX | — | The simulation leg the build owes before it is adopted (below) |

## Reconciliation

Code: the label is single-instrument by construction (`join_regime_label` takes one `{date: state}` map).
Vault: CL-612 (a) wants one bookkeeping for every judged row, so a multi-name trial cannot simply be
excluded again. Research: the joint-regime literature (A) says a common regime exists in stress, and the
asset-specific strand (B) says one index misrepresents its members; our measurement says both are true
here: the members agree in drawdowns and disagree in calm. **Where they disagree, and why:** the A sources
model a few broad indices, whose correlation is high; our buckets hold 70 single names, whose dispersion
is far higher. Not a stale document and not an overturned result: a difference of object, so the A
sources do not carry over to the label of a 70-name window.

## Simulation

The simulation leg this note rests on is F06's own: `scripts/mc_f06_trial_slots.py` D1, re-run today on
seeds [7, 11]. COMPOSITION held the family-wise error at or below nominal (0.070, 0.040); the AS-OF
labeller did not (0.190, 0.187). Its scope is single-instrument windows; it carries over to POOLED vs MODE
only by analogy, stated. The basket extension is pre-registered as an E above and is run BEFORE the build
lands (station 4), with plants: MODE on a world whose members split 70/30 must read RED.

## Break test (seven items), on POOLED

- Reused holdout: none. Labels come from each member's own causal labeller, joined over the dates alone,
  before any return is scored; the screen reads the development window only.
- Hindsight labels: none. Every count is a member's own `(state, "FILTERED")`.
- Small N per cell: the counts are member-bars (tens of thousands); `regimes_examined` must read the
  per-member mean, not member-bars, or every state would pass `MIN_SLICE_ROWS` trivially. Fixed in the
  design below.
- Uncounted trials: POOLED counts every slice looked at, so it errs toward MORE regimes examined, the
  conservative side; MODE errs toward fewer. Survives.
- Cost differences: none.
- A settled ruling it re-opens: none. It serves CL-612 (a) and keeps F60's one-labeller-per-name rule.
- An existing module it duplicates: none. It reuses `filtered_labels` per member and F06's canonical
  writer; it adds a form, not a labeller.

## Triangulation

**Agreement:** the measured disagreement between members, the asset-specific source (B) and F06's own D1
result agree: a multi-name window has no single regime, and a composition that counts every slice is the
faithful record. The joint-regime sources (A) DISAGREE for broad indices in stress. Their object differs
from ours, and they are kept as the reason INDEX was considered at all. INDEX then fails on our own
measurement (it cannot label the window) before the literature decides anything.

## Recommendation (station 3), PROVISIONAL, self-resolved as engineering

**POOLED, in an extended canonical form that names its members**, for example (illustrative figures,
not a measurement) `FILTERED-2 674 bars x 71 members: LOW_VOLATILITY_RANGE 33970, VOLATILE_ADVANCE 6010,
VOLATILE_DRAWDOWN 7874`; the counts are member-bars and sum to bars × members.

- `trial_registry` gains `join_pooled_regime_label(labels_by_member, dates)`.
- `parse_regime_label` reads either form and refuses any other, so a pre-build reader of the new form
  raises rather than misreads.
- `regimes_examined` compares the per-member mean (member-bars ÷ members) with `minimum_bars`.
- `premium_stage` keeps each observed member's labels for `sweep_end`, and both `BUCKET-SCREEN-` and
  `HOLD-BASKET-` registrations carry the pooled label of the window each reads.
- The F06 gate then needs no exclusion of any kind.

**Considered and not recommended:**
- INDEX: it cannot label the window the trial reads (272-bar warm-up), and fixing that means a second
  estimator under one name.
- MODE: it erases minority regimes (3% against 18%), F06's DOMINANT error.
- A blank declared "not applicable": it would reopen a by-name exclusion, against CL-612 (a).

**Before the build lands:** the pre-registered basket D1 run (E above), with MODE planted RED.

## Pre-registration: the basket D1 simulation (the E above), written and committed BEFORE the script exists

*Dated 2026-11-17, session A8. Not edited after its commit except by dated strike. Results go in a later
section.*

**The question.** F06's label exists so the registry can count the looks taken in each regime
(`regimes_examined`). When a multi-name trial's statistic is sliced by regime, which label's count holds
the family-wise error (FWER) of "edge in regime R" claims at nominal?

**The world:** F06's D1 (`scripts/mc_f06_trial_slots.py` `d1_label_semantics`) extended to baskets, its
constants reused and not re-chosen:
- states, shares and mean run: `D1_SHARES` and `D1_MEAN_RUN`;
- volatility per state: 0.6 for LOW, else 1.5;
- 60 trials, a window of 500, a series of 6,000, and 300 worlds per seed;
- `MIN_SLICE` 30 and `ALPHA` 0.05.

New, chosen a priori:
- M = 8 members, about the smallest bucket that `bucket_verdict` reads well above `MIN_BUCKET_MEMBERS`
  (3), small enough to run.
- A common regime path, plus one independent path per member. Each member follows the common path with
  coupling q, a member-level coin drawn once per world, so a share q of the members share the common
  regime and the rest have their own.
- **q in {0.3, 0.8}**: a heterogeneous world, and a nearly joint one, bracketing the measured 70-83%
  modal share.
- Member returns are Gaussian at the member's own state's volatility.
- Each trial is F06's no-edge persistent on/off rule (flip probability 0.05) applied to the
  equal-weight basket over a random window.

**The reader is fixed across semantics**, as in D1: per regime s, ONE slice per trial, pooled over members:
pos x r_m / M on every (member, date) where member m is in s. It is claimed if that pooled slice has at
least `MIN_SLICE` observations and its one-sided p is at most ALPHA / (count_s x 3), where count_s is the
number of trials the REGISTRY says examined s.

**The semantics, which differ only in that count:**
- **POOLED-mean**, the station-3 recommendation: s is examined when (member-bars in s) / M is at least
  `MIN_SLICE`.
- **POOLED-sum**: s is examined when the member-bars in s are at least `MIN_SLICE`.
- **MODE**: s is examined when the window's per-date modal state is s on at least `MIN_SLICE` dates (ties
  to the first state in name order).

INDEX is not simulated: it was excluded on measurement, since it cannot label the window (272 bars of
warm-up).

**Seeds:** fixed 7 and 11 (the gate's R24 seeds), plus one fresh seed, 20261117, named now.

**Metrics:**
- FWER per semantic, world and seed;
- the Monte Carlo standard error at nominal, sqrt(0.05 x 0.95 / 300) = 0.0126;
- looks per counted look, as D1's median: above 1 means undercounting.

**Decision rule R758:**
- Recommend **POOLED-mean** if its FWER is at most 0.05 + 2 SE in BOTH worlds on ALL three seeds.
- Else recommend **POOLED-sum** if it meets that.
- Else no pooled form is recommended: the finding is recorded and the build waits.
- **MODE is the plant.** It must read FWER above 0.05 + 2 SE in the q = 0.3 world on at least one fixed
  seed. If it does not, the simulation cannot tell the semantics apart. That is stated, and the
  recommendation then rests on the measurement section alone.

**Invariants:**
- **I1 the joint twin.** In a world with q = 1 (every member on the common path), POOLED-mean's examined
  set equals F06's single-instrument COMPOSITION set (`regimes_examined` on the common path's label) for
  every trial.
- **I2 determinism.** `--twice` identical.

**Void rule:** a crash, or a RED on I1 or I2, voids the run. It is recorded as void, and a new dated
pre-registration is committed before any rerun. Nothing is changed after a figure is seen.

Script: `scripts/mc_cl758_basket_labels.py --run-on 2026-11-17`. Record:
`artifacts/mc_cl758_basket_labels_2026-11-17.json`.

## Results of the basket D1 simulation (written after the run; no departure)

`scripts/mc_cl758_basket_labels.py --run-on 2026-11-17 --twice`, pre-registered at 5b307e27. Record:
`artifacts/mc_cl758_basket_labels_2026-11-17.json`.
- I1 (the joint twin): 0 bad trials over 20 worlds at q = 1.
- I2: `--twice` identical.
- The arithmetic was vectorised with numpy before the first run; no figure had been seen, and the
  pre-registered quantities are unchanged.

FWER (bar = 0.05 + 2 x 0.0126 = **0.0752**); in brackets, looks per counted look (above 1 means
undercounting):

| seed, q | POOLED-mean | POOLED-sum | MODE |
|---|---|---|---|
| 7, 0.3 | **0.077** (1.00) | **0.077** (1.00) | 0.383 (1.88) |
| 7, 0.8 | 0.067 (1.03) | 0.060 (1.00) | 0.077 (1.11) |
| 11, 0.3 | 0.063 (1.00) | 0.063 (1.00) | 0.383 (1.94) |
| 11, 0.8 | 0.060 (1.03) | 0.057 (1.00) | 0.067 (1.11) |
| 20261117, 0.3 | 0.057 (1.00) | 0.057 (1.00) | 0.370 (2.07) |
| 20261117, 0.8 | **0.087** (1.05) | 0.073 (1.00) | 0.097 (1.11) |

**The rule, applied: R758 = none. No pooled form is recommended, and the build waits.**
- POOLED-mean exceeds the bar on 2 of 6 cases.
- POOLED-sum exceeds it on 1 (0.077 against 0.0752).
- The MODE plant is caught: 0.38 in the q = 0.3 world, undercounting looks by about 2x.

**The finding, as R3 requires when a build does not move the verdict.** POOLED-sum's count is EXACT on
every case (1.00 looks per counted look), and it still exceeds the bar once. So the excess is not the
label's count: it is the fixed reader's own test, a t-test on a pooled slice whose observations are
heteroskedastic (two volatilities) and share one persistent position per date. F06's own D1 read 0.070 on
seed 7 with the single-instrument COMPOSITION count, the same reader effect at a smaller size.
POOLED-mean also undercounts slightly where members agree (1.03-1.05 at q = 0.8), which POOLED-sum does not.

**What this changes in station 3's recommendation, stated and not acted on:**
- The measurement and this run agree that MODE is wrong (minority regimes erased; about 2x undercount).
- They now favour POOLED-sum over POOLED-mean on the count itself. Station 3's per-member mean
  undercounts where members share a regime.
- But no pooled form clears the pre-registered bar, because the reader's test is liberal at about the
  bar's size.

**The honest next step** is a second pre-registration that separates the label's count from the reader's
calibration. It would add an ORACLE count (the true number of slices examined) and judge each semantic
against the oracle's FWER, not against nominal. It is not run here: the rule said the build waits, and a
second experiment is a new act with its own pre-registration. Until then CL-758 stays OPEN, and its record
is this finding.

## Second pre-registration: each label against an ORACLE count, written and committed BEFORE any code for it

*Dated 2026-11-17, session A8. Directed by amos-assistant: "run it now", with four conditions, each met
below. Not edited after its commit except by dated strike. Every results artifact cites this commit's hash.*

**Why.** The first run's rule judged each label's FWER against nominal (0.0752). POOLED-sum's count was
exact, yet it exceeded once, so a nominal bar mixes the label's count with the reader's own calibration.
This run judges each label against an ORACLE: the same reader, Bonferroni-deflated by the TRUE number of
looks.

**The oracle.** For regime s, ORACLE count_s is the number of trials whose pooled reader slice for s has at
least `MIN_SLICE` observations, which is exactly the slices the reader examined.

**A design fact, stated before the run:** under this reader a pooled slice's size IS the window's
member-bars in s, so POOLED-sum's count equals the oracle's by construction. Its comparison is a twin
(invariant I3 below), not evidence. The informative comparisons are POOLED-mean against the oracle, and
MODE against the oracle as the plant.

**World, reader and constants:** unchanged from the first pre-registration (5b307e27): M = 8,
q in {0.3, 0.8}, F06 D1's constants and the same reader.

**Seeds.** Fixed 7 and 11 (the gate's R24 seeds), both already SEEN in the first run. Plus one UNSEEN fresh
seed, **4242**, named now. The unseen seed is the out-of-sample check, so no rule rests on seen worlds
alone.

**Pass rule against the oracle (paired, the same worlds):**
- For each semantic and case, b = the worlds where the semantic claims and the oracle does not;
  c = the reverse; W = 300.
- Excess = (b - c) / W.
- SE_paired = sqrt((b + c) / W - ((b - c) / W)^2) / sqrt(W).
- **A semantic PASSES a case if excess <= 2 x SE_paired**, or if b + c = 0.
- It **passes the run if it passes all 6 cases**: both worlds on seeds 7, 11 and 4242.

**If the oracle itself runs above 0.0752 on any case**, that is the READER's calibration and not a label
verdict. A fault row is logged through the door (`tools/log_fault.py`) for the reader:
- the pooled t-test of `mc_cl758_basket_labels` and F06 D1's `_t_stat` / `_p_one_sided` reader;
- each label is still judged relative to the oracle;
- the row says which cases the oracle exceeded.

**Rule R758b:**
- **MODE** is the plant: it must FAIL against the oracle in the q = 0.3 world on at least one seed. Its first
  run (0.38, about 2x undercount) is recorded as the plant result; MODE is not a candidate.
- **POOLED-sum** must pass (the twin). If it does not, the run is VOID: the harness is wrong.
- **POOLED-mean** passes or fails as found.
- **What goes to Hussain, as a FINDING and not decided here:**
  - if POOLED-mean fails and POOLED-sum passes, the station-3 recommendation tilts from POOLED-mean to
    POOLED-sum, with the figures;
  - if both pass, the choice between them is put to him with the undercount figures (looks per counted
    look);
  - in either case the build waits for his word on the form.

**Invariants:**
- I1, the joint twin at q = 1, as before.
- I2, `--twice` identical.
- **I3: POOLED-sum's count equals the oracle's** on every trial.

**Void rule:** unchanged. A crash, or a RED on I1-I3, voids the run; a new pre-registration is committed
before any rerun.

Script: `scripts/mc_cl758_basket_labels.py --oracle --run-on 2026-11-17`. Record:
`artifacts/mc_cl758_basket_oracle_2026-11-17.json`.

## Results of the oracle run (written after it; no departure from the second pre-registration, b2e167f7)

`scripts/mc_cl758_basket_labels.py --oracle --run-on 2026-11-17 --twice`. Record:
`artifacts/mc_cl758_basket_oracle_2026-11-17.json` (it cites b2e167f7). The run is not void: I1 0 bad,
I2 identical, I3 0 bad (POOLED-sum equals the oracle on every trial).

FWER, and against the oracle as b / c / pass:

| seed, q | ORACLE | POOLED-sum | POOLED-mean | MODE (plant) | POOLED-mean looks per counted look |
|---|---|---|---|---|---|
| 7, 0.3 (seen) | **0.077** | 0.077 · 0/0 pass | 0.077 · 0/0 pass | 0.383 · 92/0 FAIL | 1.00 |
| 7, 0.8 (seen) | 0.060 | 0.060 · 0/0 pass | 0.067 · 2/0 pass | 0.077 · 5/0 FAIL | 1.03 |
| 11, 0.3 (seen) | 0.063 | 0.063 · 0/0 pass | 0.063 · 0/0 pass | 0.383 · 96/0 FAIL | 1.00 |
| 11, 0.8 (seen) | 0.057 | 0.057 · 0/0 pass | 0.060 · 1/0 pass | 0.067 · 3/0 pass | 1.03 |
| 4242, 0.3 (UNSEEN) | 0.050 | 0.050 · 0/0 pass | 0.050 · 0/0 pass | 0.407 · 107/0 FAIL | 1.00 |
| 4242, 0.8 (UNSEEN) | 0.033 | 0.033 · 0/0 pass | 0.040 · 2/0 pass | 0.043 · 3/0 pass | 1.05 |

**The rule, applied (R758b):**
- **MODE fails against the oracle** in the q = 0.3 world on every seed, the unseen one included (92-107 extra
  claimed worlds in 300; looks undercounted 1.9-2.4x). It is the plant, caught; its first-run 0.38 is
  recorded as its plant result. MODE is not a candidate.
- **POOLED-sum passes every case:** it is the oracle by construction (I3).
- **POOLED-mean also passes every case.** Where members agree (q = 0.8) it adds 1-2 claimed worlds in 300
  over the oracle, from a 3-5% undercount of looks; within 2 SE_paired.
- **Both pass, so the choice between them goes to Hussain as a FINDING, with these undercount figures.**
  The build waits for his word on the form. Nothing is decided here.

**The oracle exceeded 0.0752 on one case** (seed 7, q 0.3: 0.077). As pre-registered, that is the
reader's calibration, not a label verdict. It is logged through the door as **CL-766** (K00:measured, F06):
the D1 reader's pooled t-test runs above nominal with an exact count. It is marginal: one case of six, and
over the three q = 0.3 seeds the oracle averages 0.063 against an SE of 0.0126. The first run's apparent
label failures were this.

**The finding for Hussain, in plain terms:**
- **POOLED-sum** counts every member-day in a regime. It records exactly the looks a regime-by-regime
  reading takes, so it never undercounts. Its counts are large (member-days), so any reader applying a
  minimum slice must read them as member-days.
- **POOLED-mean** (the station-3 recommendation) divides by the number of members, so a slice reads in
  days. Where members mostly share one regime it undercounts by 3-5%, and lets 1-2 more false claims in 300
  through. That is not significant here.
- **Recommendation as found: POOLED-sum.** It is exact, and the mean's small undercount buys only
  readability. Both are defensible, so it is put to him rather than taken.

## Break test of EACH pooled option on its own (dated 2026-11-17, after the oracle run; asked by amos-assistant)

*Hussain's rule is to break-test each option before any simulation. The station-3 break test treated
POOLED as one option, and sum and mean became separate only at the first pre-registration. This section
closes that gap. It runs no simulation.*

**First, who consumes the count?** Searched across `adaptive_apex/`, `scripts/` and `tools/`, reads of
`regime_label` and of `parse_regime_label` / `regimes_examined` / `labeller_of`:
- registration's own validation, `trial_registry._validate`, which parses the label;
- the F06 gate (`mc_f06_trial_slots`: presence and parse);
- two health counts of PRESENCE only (`health/stage_probers.py`, `mc_f54_opportunity_stage`);
- the scorecard, which prints the string (`reporting/scorecard_writer.py`).

**`regimes_examined` has no production caller**; only the simulations call it. **Neither the G6-2 look
count nor the BHY batch reads `regime_label`**: both count trials and rows (`look_ledger`,
`batch_control`; no reference). `regime_performance.MIN_SLICE_ROWS` applies to paper return rows, not to
registry counts. **No reader divides any count by a day count.** So neither option moves G6-2, BHY or any
decision today; the option decides what a future regime-by-regime reader counts.

**A fact the separate break test exposes:** both options STORE the same string, the member-bars per state
and the member count (`... N bars x M members: ...`), because F06 chose integer counts so that no rounding
rule is needed. They differ only in `regimes_examined`'s rule:
- **sum:** a regime is examined when its member-bars are at least the minimum;
- **mean:** when member-bars ÷ M is at least the minimum.

So the choice is a reader rule over one stored form, not two forms.

**POOLED-sum (rule: member-bars at least the minimum), the seven items:**
- **Reused holdout / hindsight / cost / an existing module it duplicates:** none, as for POOLED (labels are
  members' own FILTERED states, joined from dates).
- **Small N per cell: BREAKS, mildly.** The minimum is read in member-days, so a slice thin in TIME (for
  example 4 days x 8 members = 32) counts as examined. The error is CONSERVATIVE: more regimes are counted
  as looked at, so Bonferroni is stricter and no false claim gets through (FWER is exact, I3). The cost is
  power, plus a reading of "examined" that a reader must know is in member-days. The stored form names its
  members, so the conversion is available. No production reader applies a minimum today.
- **Uncounted trials:** none; it is the oracle (I3).
- **A settled ruling it re-opens:** none of substance. It extends F06's form, which was set on data and not
  by ruling, and keeps F60's one-labeller-per-name. `_validate` must accept the new form: that is the build.

**POOLED-mean (rule: member-bars ÷ M at least the minimum), the seven items:**
- **Reused holdout / hindsight / cost / duplicates:** none, as above.
- **Small N per cell:** survives. The minimum is read in days, matching `MIN_SLICE_ROWS`'s unit.
- **Uncounted trials: BREAKS, mildly, in the LENIENT direction.** Where members agree it misses regimes some
  members sat in for long, so it undercounts looks by 3-5% (oracle run: 1-2 extra false claims in 300 at
  q = 0.8, within 2 SE). That is the side the registry exists to prevent, at a size the run cannot
  distinguish from zero.
- **A settled ruling it re-opens:** none. The mean is computed at read time, so no rounding rule enters the
  stored form.

**Does the recommendation hold? Yes, POOLED-sum, with its reason sharpened.**
- Both break mildly, in opposite directions: sum is conservative (thin-in-time slices counted), mean is
  lenient (3-5% undercount).
- For a field whose purpose is to never undercount looks, the conservative error is the one to carry.
- No consumer today reads either rule, so the choice moves no decision.
- No re-run is needed: the break test found no failure the simulation did not already measure.
- **What goes to Hussain:** one stored form (unchanged by his choice), and one reader rule. The rule is sum,
  recommended as exact and conservative, or mean, which reads in days and undercounts slightly.

## SENT BACK by Hussain (2026-11-17, "yes", via amos-assistant): the four steps again, in order

*What failed, as amos-assistant's check found it and as I accept it:*
1. Each option was not broken on its own BEFORE any simulation: POOLED was broken as one option at
   68ff8360, and sum and mean separately only at 2d7229bf, after the oracle run.
2. The sources were abstracts, or were carried over from R-F06 unread; nothing was quoted; and none
   addressed the question actually asked.
3. The recommendation moved from mean (68ff8360) to sum after the run, so it followed the simulation.

What follows redoes steps 1-3, each in its own commit, then step 4. **The limit, stated:** this break test
is not blind. The two runs (4d0836ab, 04e61359) have been seen. Each item below says whether it rests on
code and first principles or on those runs, and no item may rest on the runs alone.

## Step 1 (redo): every reading rule, broken on its own

**The question, restated so it can be answered.** A multi-name trial reads M members' returns over D common
dates. F06's label lets the registry count, per regime, the trials that looked at that regime. What is the
SIZE of a regime slice of such a trial, for the purpose of deciding that the trial looked at it? Every
option below stores the same thing (member-bars per state, and M) unless it says otherwise. Only the
examined rule differs.

The rules found (the five considered, plus one added in the search):

- **R-SUM:** examined if member-bars in s >= MIN (30).
- **R-MEAN:** examined if member-bars / M >= MIN.
- **R-ANY:** examined if ANY member's own days in s >= MIN. Needs per-member counts, so it CHANGES the
  stored form.
- **R-UNION:** examined if the dates on which at least one member is in s number >= MIN. Needs the per-date
  union, so it changes the form.
- **R-EFF:** examined if the EFFECTIVE observations in s >= MIN. That is member-bars deflated by the
  cross-sectional dependence of the pooled observations (a design effect). It needs a dependence estimate,
  so it adds a number.
- **R-MODE:** the per-date majority. Already excluded, and kept only as the plant.

**The seven items for each, on code and first principles (a run is cited only where it confirms a
first-principles reading):**

*R-SUM.*
- Holdout, hindsight, cost: none. Labels are members' own FILTERED states, joined from dates.
- Small N: **breaks.** M members on the same date are not M independent observations. 30 member-bars can be
  4 dates x 8 members, which is thin in time. If the members are correlated, the slice holds fewer
  effective observations than 30, so "examined" overstates how much a reader could learn there.
- Uncounted trials: the error runs to OVER-counting, the conservative side.
- Settled ruling: none (F06's form was set on data; F60 is kept).
- Duplicates: none.

*R-MEAN.*
- Holdout, hindsight, cost, duplicates: none.
- Small N: survives in units, since it reads in days.
- Uncounted trials: **breaks.** A regime in which a minority of members sat for a long time can read below
  MIN after dividing by M, although each of those members' own slices exceeds MIN. For example, 2 of 8
  members in s for 100 days gives 200 / 8 = 25 < 30. A per-member reader DID look at it, so the count
  undercounts, on the lenient side.
- The station-3 note recommended this rule, and its own pre-mortem item 1 named the cure for R-SUM's unit
  problem, not this undercount.

*R-ANY.*
- Small N survives, per member. Uncounted trials survive: a member's own long slice is always counted.
- **Breaks on the form.** It needs per-member counts in the registry row. That is an M-part label, which the
  canonical one-composition form cannot carry, and a 70-member bucket makes a long row.
- **Breaks on what is pooled.** A basket's statistic is ONE pooled return, not M separate ones. Counting it
  examined because one member of 70 sat in s overstates what the pooled statistic learned there.

*R-UNION.*
- **Breaks on small N in the opposite direction.** A date on which one member of 70 is in s counts as a
  date in s, so it overstates the slice whenever members disagree. Over-counting is conservative, but in
  dispersed buckets (measured 70-83% modal agreement) nearly every regime is reached.
- It changes the form.

*R-EFF.*
- **Breaks on a new number.** It needs the within-date dependence of the members' returns in s, estimated
  from data: a number in the label path.
- **Breaks on hindsight,** unless that dependence is estimated on the development window only, as the label
  is.
- It is the only rule that addresses R-SUM's small-N break at its cause.
- It changes the form, which must carry the effective count or the dependence used.

*R-MODE.* Excluded (per-date majority, F06's DOMINANT semantics). Kept as the plant.

**What step 1 establishes before any source is read:**
- The true quantity sits BETWEEN R-MEAN's days and R-SUM's member-days, according to how dependent the
  members are on the same date.
- R-SUM is right when the members are independent; R-MEAN is right when they move as one; R-EFF is the
  principled middle at the cost of a number.
- R-ANY, R-UNION and R-MODE each break on what the pooled statistic actually reads.

Step 2 must find what the literature says a look count does with pooled, cross-sectionally dependent
observations.

## Step 2 (redo): research at the breaks, sources fetched and QUOTED (2026-11-17)

Every quote below was read today in the source's own text: the PDF was fetched and its text extracted
locally with pypdf, unless marked otherwise.

| Grade | Source | Quote (location) | What it decides at the breaks |
|---|---|---|---|
| A | Petersen (2009), "Estimating Standard Errors in Finance Panel Data Sets: Comparing Approaches", *RFS* 22, 435-480 (NBER w11280 text) | *"the residuals of a given year may be correlated across different firms (cross-sectional dependence). I will call this a time effect."* (section I) · *"When half of the variability in both comes from the time effect, the true standard error is eleven times the OLS estimate"* (section III.A) · *"This is the data structure for which the Fama-MacBeth approach was designed"* (section III) | Members of a basket on one date are firms in one year. Treating their member-days as independent (R-SUM's unit) overstates the information in a slice by up to the time effect's share. The estimator designed for a pure time effect works per period, which is R-MEAN's unit (days). |
| A | Kish (1965), *Survey Sampling*, p. 162, via the Wikipedia "Design effect" article (read today; the book itself NOT read, stated) | *"When clusters are all of the same size n∗, the design effect D_eff, proposed by Kish in 1965"* = 1 + (n* − 1)ρ · *"The effective sample size ... is calculated by dividing the original sample size by the design effect."* | A date is a cluster of M member-observations with intraclass correlation ρ. Effective observations = member-bars / (1 + (M − 1)ρ). |
| A | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *JPM* (author's PDF) | *"as the number of independent trials (N) grows, so will grow the expected maximum"* (p. 8) · *"N is the number of independent trials"* | The look count must count INDEPENDENT looks, and it must not be UNDERstated: an undercount understates E[max SR] and lets selection bias through. |
| A | Harvey & Liu (2015), "Backtesting", *JPM* Fall 2015 | *"Correlation affects multiple testing, in that it effectively reduces the number of independent tests."* (p. 15) · *"we need some judgment specifying the number of tests."* (p. 13) | Dependence reduces effective counts. Any choice of count is a stated judgment, never a measurement. |

**Arguing the other way.** Petersen's own finding that Fama-MacBeth's per-period estimate is the right tool
under a pure time effect supports R-MEAN (one observation per date), NOT R-SUM, whenever the members move
as one. It is kept as the case where R-SUM overstates most.

**What the sources settle, by a first-principles bound and not by the earlier runs:**

From Kish, for M members per date with within-date correlation ρ in [0, 1], the design effect satisfies
1 <= D_eff = 1 + (M − 1)ρ <= M. So:

    member-bars / M  <=  effective observations = member-bars / D_eff  <=  member-bars
        (R-MEAN)               (R-EFF, the truth)                        (R-SUM)

- **R-SUM** examines a SUPERSET of the regimes the effective count would examine. It never undercounts looks
  while ρ >= 0, and it overcounts by up to the time effect.
- **R-MEAN** examines a SUBSET. It never overcounts, and it undercounts whenever ρ < 1.
- **R-EFF** is exact, but it needs ρ, a number in the label path.
- **R-ANY, R-UNION, R-MODE:** no source supports judging a pooled statistic by one member's slice, by a
  union of dates, or by a majority. They stay broken as in step 1.

**The edge case the bound does not cover:** ρ < 0, members anti-correlated on the same date. Then
D_eff < 1, and R-SUM would undercount. Members of one P-R33 bucket and asset class are not expected to be
anti-correlated, but that is an ASSUMPTION, not measured here, and it is stated.

**Combined with Bailey & López de Prado (undercounting is the harmful direction):** the rule that needs no
new number and never undercounts for ρ >= 0 is R-SUM. That is a conclusion from the bound and the sources,
and it would hold had no simulation been run.

## Step 3 (redo): refine, and the recommendation restated with its reason

**Refinements that step 1's breaks and step 2's sources produce:**
1. **One stored form for every rule:** member-bars per state, and M. That is
   `FILTERED-2 N bars x M members: <state> <member-bars>, ...`, with integers and no rounding rule. SUM,
   MEAN and EFF are all computable from it (EFF also needs ρ). ANY and UNION are dropped: they need a richer
   form, and they judge a pooled statistic by something it does not read.
2. **The examined rule is separate from the form**, and it lives in `regimes_examined`, which has no
   production caller today. So the form can be chosen without choosing the rule.
3. **R-SUM is refined from "exact" to "the upper bound".** It is exact only where the members are independent
   on a date. Otherwise it overcounts, conservatively, by up to the time effect.

**The recommendation, restated, with the reason that comes from the bound and the sources (step 2), not from
any run:**
- **Store the pooled form.**
- **Count looks by R-SUM**, the one rule that needs no new number and never undercounts independent looks
  while members are not anti-correlated (Kish's bound, D_eff >= 1). Undercounting is the harmful direction
  (Bailey and López de Prado: N is the number of independent trials).
- **R-EFF** (member-bars / (1 + (M − 1)ρ)) is the exact rule. It is recorded as a refinement that owes ρ, a
  new number. It is not recommended now.
- **R-MEAN** is not recommended. It undercounts whenever ρ < 1, which is the lenient direction.

**This reverses station 3's "must read the per-member mean" (68ff8360), and says why:** station 3 guarded
against R-SUM's unit (member-days read as days) and never examined R-MEAN's undercount. The bound shows
that R-MEAN's error is the harmful one.

**The question step 4 must answer, restated:** under within-date dependence of the members' RETURNS
(ρ >= 0), does R-SUM never undercount the effective looks, and how many extra looks (the cost in power)
does it count against the exact R-EFF?

**Does 04e61359 answer it? No.** Its member returns were drawn independently (ρ = 0 within a date), the one
case in which R-SUM is exact by construction. It cannot show the overcount under dependence, or confirm
that R-MEAN's undercount grows with ρ. A fresh pre-registered run is owed.

## Step 4 (redo): pre-registration of the dependence run, written and committed BEFORE any code for it

*Dated 2026-11-17, session A8. Answers step 3's restated question. Not edited after its commit except by
dated strike. Every results artifact cites this commit's hash.*

**World:** the basket D1 world of 5b307e27 (M = 8, q in {0.3, 0.8}, F06 D1's states, shares, run length,
60 trials, window 500, series 6,000, 300 worlds, MIN 30, ALPHA 0.05). ONE change: the members' returns
share a common factor on each date:
- `r_m,t = VOL[state_m,t] x (sqrt(ρ) f_t + sqrt(1 − ρ) e_m,t)`, with f_t and e_m,t i.i.d. N(0, 1);
- **ρ in {0, 0.5, 0.9}**, chosen a priori: independent, half, and nearly a pure time effect.

**The exact look (the ORACLE, R-EFF with the true ρ).** Per trial and regime s, let m_t be the number of
members in s on date t of the window. Kish's average cluster size is m* = Σ m_t² / Σ m_t, and
D_eff = 1 + (m* − 1)ρ. s is examined if (member-bars in s) / D_eff >= MIN.

**The reader, cluster-robust as Petersen prescribes for a time effect:** per date t with m_t >= 1,
y_t = Σ over the members in s of pos_t x r_m,t / M. It applies a one-sided t-test to the y_t series (one
observation per date, Fama-MacBeth style), on the regimes the oracle examined. The claim threshold is
p <= ALPHA / (count_s x 3), where count_s is the RULE's count.

**The counts compared:** R-SUM (member-bars >= MIN), R-MEAN (member-bars / M >= MIN), R-EFF (the oracle),
and MODE (the plant).

**Seeds:** fixed 7 and 11, plus a NEW unseen fresh seed, **9001**, named now.

**Metrics, per rule, case and seed:**
- FWER, and the paired excess against the oracle: b, c, excess and SE_paired as at b2e167f7;
- under = the share of (trial, regime) pairs the oracle examined and the rule did not;
- over = the count ratio, count_rule / count_oracle summed over regimes (the cost in power).

**Rule R758d:** **R-SUM is recommended** if BOTH hold in every case:
- under = 0, so it never undercounts;
- its FWER excess against the oracle is <= 2 x SE_paired.

Its cost is reported as the median over-ratio at each ρ. Otherwise the recommendation is withdrawn, the
finding recorded, and the build waits.

R-MEAN is reported as found; step 3 predicts under > 0 for ρ < 1. **MODE is the plant:** it must fail
against the oracle at q = 0.3 on at least one fixed seed, or the run cannot tell rules apart (stated).

**Invariants:**
- **I1:** at ρ = 0 the oracle's examined set equals R-SUM's on every trial (D_eff = 1).
- **I2:** `--twice` identical.
- **I4, the bound:** on every trial, MEAN-set ⊆ EFF-set ⊆ SUM-set.

**Void rule:** a crash, or a RED on I1, I2 or I4, voids the run. A new pre-registration is committed before
any rerun. Nothing is changed after a figure is seen.

Script: `scripts/mc_cl758_dependence.py --run-on 2026-11-17 --twice`. Record:
`artifacts/mc_cl758_dependence_2026-11-17.json`.

## Step 4 (redo) results: the dependence run (written after it; no departure from bf422976)

`scripts/mc_cl758_dependence.py --run-on 2026-11-17 --twice`. Record:
`artifacts/mc_cl758_dependence_2026-11-17.json` (it cites bf422976). The run is not void: I1 (EFF = SUM at
ρ = 0), I2 (twice identical) and I4 (MEAN ⊆ EFF ⊆ SUM on every trial) all hold. There were 18 cases: seeds
7, 11 and 9001 (unseen), q in {0.3, 0.8}, ρ in {0, 0.5, 0.9}, 300 worlds each.

**Rule R758d, applied: R-SUM RECOMMENDED.**
- R-SUM's under = 0 on all 18 cases: it never missed a regime the exact rule examined.
- Its FWER equals the oracle's on every case (b = c = 0).
- Its cost, the count ratio against the exact rule (median): 1.000 at ρ = 0, 1.004 at ρ = 0.5, 1.013 at
  ρ = 0.9 (at most 1.029). It overcounts by about 1-3% where members share both regime and return.

**R-MEAN, as found:**
- It undercounts on EVERY case: 0.5-0.8% of the exact looks where members' regimes differ (q = 0.3), and
  4.5-7.5% where they agree (q = 0.8).
- Its FWER excess against the oracle stays within 2 SE_paired here (at most 3 extra claimed worlds in 300).
  So its undercount is real, and too small to show as harm at these sizes.
- **A prediction of mine, wrong and kept as such:** step 3 said R-MEAN's undercount would "grow with ρ". It
  SHRINKS: at q = 0.8 the median is 0.074 at ρ = 0, 0.066 at 0.5 and 0.050 at 0.9. As ρ goes to 1 the exact
  rule approaches R-MEAN (D_eff approaches m*), so R-MEAN is nearest exact in the pure-time-effect case.
  That is Petersen's Fama-MacBeth point, which step 2 quoted. The bound itself, MEAN ⊆ EFF ⊆ SUM, held on
  every trial (I4).

**MODE (the plant), caught:** it fails against the oracle at q = 0.3 on every seed and every ρ (76-117 extra
claimed worlds in 300; it misses about half of the exact looks).

**The reader, for CL-766:** with the cluster-robust per-date reader, the oracle's FWER is at most 0.067 on all
18 cases, under the 0.0752 bar. The naive pooled t-test of the earlier runs read 0.077. This supports
CL-766's diagnosis: the excess was the reader treating member-days as independent. That is a reading across
two worlds, not a controlled comparison, stated.

**The answer to step 3's restated question, and the recommendation for Hussain:**
- **Store** the pooled form (member-bars per state x M).
- **Count looks by R-SUM**, which never undercounts. Its reason comes from the bound and the sources (step 2),
  and this pre-registered run confirmed it under within-date dependence.
- Its cost is a 0-3% overcount, the conservative direction.
- **R-EFF** stays the exact refinement, owing ρ.
- **R-MEAN** is not recommended: it undercounts, if mildly.
- **No consumer reads the rule today** (step 1's search), so the choice moves no decision until a
  regime-by-regime reader exists.

## RATIFIED and BUILT (2026-11-17)

**Ruling.** Hussain, "yes" (amos-assistant; ledger note 09c2797a under addendum 1284): store the pooled form
(member-bars per state x M members), count looks by R-SUM, and reject R-MEAN.

**The limits he was given, carried here:**
1. The four steps were each committed within about 3 minutes of one another, and the break test was not
   blind to the earlier runs.
2. The no-undercount guarantee assumes members are not anti-correlated on a date.
3. No production reader applies the rule today.

**Limit 2, measured, since it was cheap.** `scripts/measure_cl758_basket_labels.py --min-bars 1200`, on the
live caches, read-only, gives the same-date correlation of the members' daily returns over every member pair
of the proxy baskets:

| class | member pairs | median | negative pairs | minimum |
|---|---|---|---|---|
| crypto | 14,706 | +0.419 | 126 (0.9%) | -0.076 |
| equity | 78,606 | +0.153 | 6,603 (8.4%) | -0.266 |

- Kish's design effect uses the basket's AVERAGE intraclass correlation, and it is clearly positive in both
  classes. So D_eff >= 1 and R-SUM does not undercount, at basket level, on these data.
- Individual negative pairs do not break the bound.
- The limit stays stated for a future bucket whose members hedge one another.

**The build:**
- `adaptive_apex/research/trial_registry.py`:
  - `join_pooled_regime_label`: each member is joined by `join_regime_label`, so every refusal holds, and
    the result is summed into member-bars. At least 2 members, one labeller.
  - `_LABEL_RE` / `parse_regime_label`: accept ` x M members`, check that the counts sum to bars x M, and
    refuse M < 2.
  - `regime_label_members`.
  - `regimes_examined`: unchanged in code, because it already compares the stored counts (member-bars)
    with the minimum, which IS R-SUM. It gains a dated docstring note.
- `adaptive_apex/research/premium_stage.py`: keeps each observed symbol's labels on its dated bars; a
  `BUCKET-SCREEN-` look is registered with the pooled label of its development window, and a `HOLD-BASKET-`
  nomination with the pooled label of its held window. A window that cannot be joined is left blank, the
  blank-not-stop convention, read by F06's gate. The stated limit is struck in the module docstring.
- **Single-instrument labels are byte-identical** (a twin test).

**Proof:**
- Plants: `tests/test_cl758_pooled_label.py`, with 5 plants RED on HEAD (the pooled join; its parse and
  members; R-SUM in `regimes_examined`; a missing member bar refused; a bucket screen registered with the
  pooled label) and 2 twins GREEN on both (a single-instrument label unchanged; a mis-summed pooled label
  refused). 7 of 7 after.
- `scripts/mc_f06_trial_slots.py --run-on 2026-11-17`: GREEN, 16 checks, labels on 70 of 70.
- **Found by the focused set and fixed in the same build:** `observe`'s contract asks only `d in labels`,
  and three test modules pass a SET of dates. The label capture now takes a mapping only, and leaves a
  set-fed member blank (22 tests had read red; all pass). The gate ran before this fix; the fix touches only
  callers that pass a set, and the loop passes a mapping.
- Focused (`tools/suite_time.py focused --run`, test-select-4, 39 files): **642 collected, 642 passed.**
- `tests/test_cl738_hold_f06_slots.py`: one docstring re-pointed by function identity (the basket test,
  whose members are unobserved); 9 collected before and after.
