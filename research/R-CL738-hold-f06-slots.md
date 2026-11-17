# R-CL738 — every hold trial carries F06's two slots (F06-TRIAL-REGISTRY-BLANK-SLOTS, CL-738)

Session A8, worktree wt-A8, 2026-11-17. Base 079e688c. Direction RULED by Hussain: option (a) as the
follow-up to CL-612's (b), "one deflation bookkeeping for every judged row, so the by-name exclusion can be
removed" (ledger note e0f96f52 under addendum 1256), extended to `regime_label` the same day (ledger, the
dated note "CL-612 RULED, extended to regime_label"). This note does not re-open that ruling. It records how
the follow-up was built and what was measured.

## Route (R4)

The claim: **hold-route judged rows carry no F06 `cluster_id` or `clustering_method`, and hold
registrations no `regime_label`.** The file and the quote: `adaptive_apex/research/hold_route.py` never
mentions clustering, and `adaptive_apex/research/premium_stage.py` (the writer) registered the screen with no
`regime_label=` and wrote the judged row with `"effective_trials": g2_n, "g2_scope": ...` and no F06 key.

1. Our own cached data: the live stores (section Measured) confirm it on every hold row.
2. The failing thing's docstring: `premium_stage`'s docstring names F29, F09 and F10's records and no F06.
   `trial_registry`'s F06 section says the spec puts both joins at registration and resolution of EVERY trial.
3. Provenance and scope: F06 (addendum of 2026-10-09) built the timing route's writers only; the hold route
   (F15, CL-74) landed on 2026-10-26, after it, and was never brought under it.
4. Consumers: `scripts/mc_f06_trial_slots.py` (the gate), `health/stage_probers.py` (counts labelled rows),
   `reporting/scorecard_writer.py` (prints both). `pool_deflation.read_pool` reads `cluster_id` on SWEEP
   VARIANTS only (`if t.trial_type is TrialType.SWEEP_VARIANT: ... _k_of(t.cluster_id)`), and counts hold
   screens by id. So no decision reads either slot on a hold trial.
5. The store: section Measured.
6. The ledger: CL-612 RULED (b) then (a) as CL-738; the regime-label extension ruled the same day.
Answered at step 3, confirmed at 5. R4 clause (a): two owners (F06's every-trial rule, the hold route)
disagreed; the ruling settled which governs.

## Differential

(a) **The hold writer never joins F06's slots** (a writer gap): supported. HEAD's `observe` and
`_judge_nominated` pass no label and no cluster; `register_nomination` takes `regime_label=None` by default
and the stage never passes one.
(b) **The slots cannot be honestly filled for a hold** (a data gap: no labels reach the stage, or a
zero-parameter hold has no partition to record): refuted. The loop hands `observe` the instrument's FILTERED
labels (`labels=cell_ctx.labels`), and the stage already filters `dated` by `d in labels`, so every window
bar is labelled by construction. And F06's clusterer reports a one-member set as the nominal count with its
reason (measured: `NOMINAL`, `clusters=(('HOLD-X-1d',),)`), which `assign_cluster_ids` writes as
`NOMINAL:<scope>:1/1`: the partition exists and is recordable.
(c) **The gate is wrong to ask hold rows for the keys**: settled by ruling, not by this note (S10).
The evidence that separates (a) from (b): (b) fails on both of its premises when run.

## Gap

What is missing: F06's label at each hold registration and F06's measured cluster at each hold resolution
and on each hold judged row. What the system does today in its absence: the registry cannot say which
regimes a hold looked at; a hold row's deflation cannot be checked against a cluster it claims; and the F06
gate excludes hold rows by name (CL-612 (b)), so a hold registration or row that lost its slots for any
other reason would not be seen.

## Classification

Not in the delegation interval. No money, order, universe or compliance path; no §51/§46.3 amendment; no
append-only rewrite (the 204 old hold rows stay as written); no external send. **No new number in a decision
path:** the row's `effective_trials` is unchanged and `pool_deflation` reads no hold cluster (Route, step 4;
the twin `test_the_pool_count_does_not_move_when_holds_carry_a_cluster`). The cluster's `K` (1) is
F06's own clusterer's output, not a number chosen here. Built under the existing ruling.

## Pre-mortem

Assume it failed in a month. Why?
1. The loop's `labels` for some instrument are not `(state, "FILTERED")` tuples, the join raises, and the
   slot is silently blank. Guard: the blank is left to F06's gate, which now counts hold registrations and
   reads a blank RED (the exclusion is gone). The loop's own convention is the same blank-not-stop.
2. A reader treats `NOMINAL:HOLD-…:1/1` as "one independent trial, so deflate by 1". Guard: the row's
   `effective_trials` is the programme's pool count and the judge floors at 2; the id records the partition,
   not the count, exactly as a timing row's does.
3. A basket or bucket screen appears in the gate's world and reads RED for a blank label. Stated as a limit
   (below) and logged as its own row.
4. A future change moves hold nominations to `TrialType.HELD_OUT_BATCH`; the gate's `_is_hold_nomination`
   would then double-read nothing but miss nothing either (the type branch already covers it).

## Graded sources

Carried from `research/R-F06-trial-registry-slots.md`'s table, whose quotes were read in the sources' own
text by F06's research (2026-10-09); **not re-read this session**. They govern F06's mechanism, which this
build extends unchanged to one more writer.

| Grade | Source | What it decides here |
|---|---|---|
| A | Bailey & López de Prado (2014), "The Deflated Sharpe Ratio", *J. Portfolio Management* | The deflation consumes a count of independent trials; the cluster id is what lets that count be checked per trial, for a hold as for a timing rule |
| A | López de Prado & Lewis (2019), *Quantitative Finance* 19(9) | V[SR_k] is built from MEMBERSHIP; a hold's membership (one) is recorded, not inferred |
| A | Harvey & Liu (2015), "Backtesting", *J. Portfolio Management* | A judgment-based count is a labelled prior; `NOMINAL` labels the fallback as what it is |
| A | White (2000), *Econometrica* 68(5) — **arguing the other way** | Resampling tests need no effective N. Weakens the id's role in a DECISION, not as a record; and the hold route runs no SPA (`kc4_spa: "not run"`), so for holds the count-based markdown is the only one |
| A | Hamilton (1989), *Econometrica* 57(2) | Only filtered labels describe what was knowable; the join refuses any other mark |
| A | WHO Trial Registration Data Set v1.3.1 / ICMJE | A trial row records the conditions its sample covered: the window's composition |

## Reconciliation

Code (what runs): the timing route writes both slots; the hold route wrote neither. Vault (what was ruled):
CL-738's row and the ledger note e0f96f52 ask for one bookkeeping. Research (what is known): F06's sources
make the record per TRIAL, with no exemption by route. **Where they disagreed, and why:** the code lagged the
rule because of ordering, an unbuilt intent: F06 landed 2026-10-09 and the hold route 2026-10-26, and F15's
build never read F06's every-trial requirement. Not a stale document and not an overturned assumption.
CL-738's row also says the two markdowns "have not been shown equally strict"; that is measured below.

## Measured

Measured on this tree's live stores, read-only, 2026-11-17 ~10:55Z (`data/trials/kc4_pool.jsonl`,
`data/loop_state/bg_passes.jsonl`, `bg_failures.jsonl` of the live tree):

- 915 hold registrations, **0 labelled**: 711 `HOLD-SCREEN-`, 204 nominations. 2 `BUCKET-SCREEN-` looks,
  0 labelled.
- 204 hold judged rows (34 passes, 170 failures, route `hold-premium`, all `run_on` 2026-10-29), **0 with
  either key**, and none carrying `batch_id` or `g2_pool`: every one predates F09's record and F17's pool
  reading (their `effective_trials` 643-706 is the old running screen count).

**The two markdowns, compared on the same row.** No live hold row carries the pool reading, so the live
store cannot host the comparison. It is made instead on the stage's own path (three judged holds,
`test_the_timing_formula_on_one_member_gives_the_hold_rows_count`): at each nomination's own moment, the
timing judge's formula on the hold's one-member partition — `eff_n = max(K, 2)`, then
`max(eff_n, pool + eff_n - max(K, 2))` — equals the count the hold row was deflated by, exactly, on all
three. Algebraically, with K = 1 both reduce to `max(2, P)` wherever the hold screens counted are inside
the pool reading P, which they are by construction (`read_pool` counts every `HOLD-SCREEN-` dated on or
before the judgement). **So the two bookkeepings are equally strict for a hold, and the cluster key changes
no score.**

## Simulation

`scripts/mc_f06_trial_slots.py --run-on 2026-11-17` (fixed seeds [7, 11]), the F06 gate, whose E twin drives
the REAL loop against HEAD's on a planted world: **GREEN: 16 checks, 8 plant checks ran, seeds [7, 11]**.
The E twin's line: *"labels on 70/70 registered trials; clusters on 24/24 resolved judge trials (hold
nominations among them 2); scopes consistent True; 4 judged row(s) consistent True"*, with no unintended
differences on 34 ledgers. Before CL-738 the same line read labels on 52 of 52 with 18 hold registrations
excluded by name, and 2 judged rows with 2 hold rows excluded. Every plant (P1-P6) was caught.
Focused set (`tools/suite_time.py focused --run`, test-select-4, with the loop census because
`premium_stage.py` is in a standing loop's reach): focused: 139 collected, 139 passed.

Plants and twins (`tests/test_cl738_hold_f06_slots.py`), run on HEAD's two files and then on the change:
6 plants RED on HEAD (screen and nomination labels; judged-row keys equal to the resolution; an unkeyed hold
row RED and named; an unlabelled hold registration counted; a basket's keys; a non-nominating screen's
label), 3 twins GREEN on both (pool count unmoved; timing count equal; a non-nominating screen writes no
judged row). All 9 pass on the change. Scenarios the research covered and this world does not: a basket and
a bucket screen (no labels, below).

## Break test (seven items)

- Reused holdout: none read. The labels are joined from dates alone before any return is scored; the
  cluster is formed on the development window, as F06's is.
- Hindsight labels: refused structurally by `join_regime_label` (FILTERED-only).
- Small N per cell: the cell has one member; the clusterer says so (`NOMINAL`, its reason) rather than
  inventing a partition. The count floor stays 2.
- Uncounted trials: none added or removed (`pool_deflation` unmoved, twin).
- Cost differences: none; no cost is read or charged differently.
- A settled ruling it re-opens: none. It executes the ruled follow-up; the exclusions are removed because
  that ruling said they would be.
- An existing module it duplicates: none. It calls `join_regime_label`, `cluster_trials`, `cluster_method`
  and `assign_cluster_ids`; no new labeller or clusterer.

## Triangulation

**Agreement:** the code (HEAD writes no slot on any hold trial), the store (0 of 915 registrations labelled,
0 of 204 rows keyed) and the ruling agree on the gap. The research and the measurement agree that the cluster
records membership without moving the count: the two bookkeepings coincide exactly for a one-member
partition. They DISAGREE in one place, kept: CL-738's row reads the hold deflation as "not shown equally
strict"; on the stage's path it is exactly as strict, but that is shown on a planted world, since no live
hold row has yet been judged under the pool reading.

## A LIMIT, stated, and logged as its own row

A BASKET nomination (`HOLD-BASKET-…`) and a `BUCKET-SCREEN-` look have no one instrument's labels; this build
gives the basket F06's cluster and no label, and the bucket screen nothing. Labelling a basket would need a
labeller run on a synthetic equal-weight series, calibrated on single names: a design choice, not this
row's. With CL-612's exclusion removed, the F06 gate would read either RED if its world ever produced one
(it does not today: no bucket reaches `MIN_BUCKET_MEMBERS` there).

## Build (R3)

`adaptive_apex/research/premium_stage.py`: `_window_label` (F06's join over a window's dates, blank rather
than stop), `_hold_cluster` (F06's partition over the one candidate, scoped to the nomination's trial id);
the screen registered with its development window's label; each single-name nomination with its held
window's; the nomination resolved with its cluster id; the judged row carrying `clustering_method` and
`cluster_id`. `scripts/mc_f06_trial_slots.py`: both by-name exclusions removed, hold nominations read as the
hold route's judged batches (`_is_hold_nomination`) beside the timing batches, and the count of hold
nominations read printed in the gate's line. **What it does that the check does not require:** the screens,
which no gate reads for a cluster, carry their dev-window label; the bucket route's single-name nominations
carry their member's own label; and the row's count is shown equal under both formulas.
