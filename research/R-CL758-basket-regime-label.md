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
